from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Document, DocumentChunk
from app.schemas import ChunkingStrategy, IngestionResponse
from app.services.chunking import split_text
from app.services.llm import create_embeddings
from app.services.vector_store import upsert_chunks

router = APIRouter(prefix="/documents", tags=["Documents"])
settings = get_settings()
ALLOWED_EXTENSIONS = {".pdf", ".txt"}


def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        return content.decode("utf-8-sig")
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError("Only PDF and TXT files are supported.")


@router.post("/ingest", response_model=IngestionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_document(
    file: UploadFile = File(...),
    chunking_strategy: ChunkingStrategy = Form(...),
    db: Session = Depends(get_db),
) -> IngestionResponse:
    filename = file.filename or "uploaded-file"
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload a .pdf or .txt file.")

    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        text = extract_text(filename, content)
        chunks = split_text(text, chunking_strategy)
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not chunks:
        raise HTTPException(status_code=422, detail="No extractable text found in the uploaded file.")

    document = Document(
        filename=filename,
        content_type=file.content_type or "application/octet-stream",
        chunking_strategy=chunking_strategy,
        chunk_count=len(chunks),
    )
    db.add(document)
    db.flush()

    try:
        vectors = await create_embeddings(chunks)
        vector_ids = await upsert_chunks(chunks, vectors, document.id, filename)
        db.add_all([
            DocumentChunk(document_id=document.id, vector_id=vector_id, chunk_index=index, text=chunk)
            for index, (vector_id, chunk) in enumerate(zip(vector_ids, chunks, strict=True))
        ])
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail="Document indexing failed. Please retry.") from exc

    return IngestionResponse(
        document_id=document.id,
        filename=filename,
        chunking_strategy=chunking_strategy,
        chunks_created=len(chunks),
    )
