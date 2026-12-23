from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.core.database import Base, engine
from app.services.vector_store import ensure_collection


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    await ensure_collection()
    yield


app = FastAPI(
    title="RAG Backend",
    description="Document ingestion and conversational RAG with interview booking.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(documents_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
