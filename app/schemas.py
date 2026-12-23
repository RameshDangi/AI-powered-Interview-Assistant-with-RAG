from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


ChunkingStrategy = Literal["fixed_size", "recursive"]


class IngestionResponse(BaseModel):
    document_id: str
    filename: str
    chunking_strategy: ChunkingStrategy
    chunks_created: int
    status: str = "indexed"


class ChatRequest(BaseModel):
    chat_id: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=8000)


class BookingResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    interview_date: date
    interview_time: time

    model_config = ConfigDict(from_attributes=True)


class ChatResponse(BaseModel):
    chat_id: str
    answer: str
    sources: list[dict[str, str]] = Field(default_factory=list)
    booking: BookingResponse | None = None
