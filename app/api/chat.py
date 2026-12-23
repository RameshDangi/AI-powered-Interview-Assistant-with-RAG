from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.services.rag import answer_chat

router = APIRouter(prefix="", tags=["Conversation"])


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    try:
        answer, sources, booking = await answer_chat(db, payload.chat_id, payload.message)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="The conversational service is temporarily unavailable.") from exc
    return ChatResponse(chat_id=payload.chat_id, answer=answer, sources=sources, booking=booking)
