import json
from datetime import date, time
from typing import Any

from openai import AsyncOpenAI
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import InterviewBooking
from app.schemas import BookingResponse
from app.services.booking import create_booking
from app.services.llm import client, create_embeddings
from app.services.memory import append_messages, get_history
from app.services.vector_store import search_chunks

settings = get_settings()

BOOKING_TOOL = {
    "type": "function",
    "function": {
        "name": "create_interview_booking",
        "description": "Save an interview booking only when the user has explicitly requested booking and supplied all four fields.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Candidate's full name"},
                "email": {"type": "string", "description": "Candidate's email address"},
                "interview_date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                "interview_time": {"type": "string", "description": "Time in 24-hour HH:MM format"},
            },
            "required": ["name", "email", "interview_date", "interview_time"],
            "additionalProperties": False,
        },
    },
}

SYSTEM_PROMPT = """You are a helpful company assistant. Answer questions using the supplied document context when relevant. If the answer is not in the context, say that the documents do not provide enough information; do not invent company policies. You may use general conversational knowledge but clearly distinguish it from document facts.

You can help the user book an interview. Only call create_interview_booking when the user has clearly asked to book/schedule an interview and all four details are available: full name, email, date (YYYY-MM-DD), and time (24-hour HH:MM). If any field is missing or ambiguous, ask a concise follow-up and do not call the tool. Never invent booking details. After a successful tool result, confirm the saved booking. If the tool reports an error, explain it and ask for corrected details."""


async def answer_chat(db: Session, chat_id: str, user_message: str) -> tuple[str, list[dict[str, str]], BookingResponse | None]:
    query_vector = (await create_embeddings([user_message]))[0]
    matches = await search_chunks(query_vector, settings.top_k)
    context = "\n\n".join(
        f"[Source: {item['filename']} | score: {item['score']}]\n{item['text']}" for item in matches
    ) or "No matching document passages were found."

    history = await get_history(chat_id)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": f"{SYSTEM_PROMPT}\n\nRetrieved document context:\n{context}"},
        *history,
        {"role": "user", "content": user_message},
    ]

    response = await client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=messages,
        tools=[BOOKING_TOOL],
        tool_choice="auto",
        temperature=0.2,
    )
    assistant_message = response.choices[0].message
    booking_response: BookingResponse | None = None

    if assistant_message.tool_calls:
        tool_messages: list[dict[str, str]] = []
        for tool_call in assistant_message.tool_calls:
            if tool_call.function.name != "create_interview_booking":
                continue
            try:
                args = json.loads(tool_call.function.arguments)
                booking = create_booking(
                    db,
                    name=args["name"],
                    email=args["email"],
                    interview_date=date.fromisoformat(args["interview_date"]),
                    interview_time=time.fromisoformat(args["interview_time"]),
                )
                booking_response = BookingResponse.model_validate(booking)
                tool_result = {"status": "success", "booking_id": booking.id}
            except (KeyError, TypeError, ValueError) as exc:
                tool_result = {"status": "error", "message": str(exc)}
            tool_messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": json.dumps(tool_result)})

        follow_up_messages = [*messages, assistant_message.model_dump(exclude_none=True), *tool_messages]
        final_response = await client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=follow_up_messages,
            temperature=0.2,
        )
        answer = final_response.choices[0].message.content or "I could not generate a response."
    else:
        answer = assistant_message.content or "I could not generate a response."

    await append_messages(chat_id, [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": answer},
    ])
    sources = [
        {"filename": item["filename"], "document_id": item["document_id"], "score": item["score"]}
        for item in matches
    ]
    return answer, sources, booking_response
