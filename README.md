# Interview RAG Backend

A modular FastAPI backend implementing document ingestion and conversational RAG with interview booking.

## Stack
- FastAPI + Pydantic v2
- OpenAI embeddings and chat completions
- Qdrant vector database
- Redis conversation memory
- SQLAlchemy + SQLite (swap `DATABASE_URL` for PostgreSQL in production)
- PyPDF for PDF extraction

## Features
1. `POST /api/v1/documents/ingest`: accepts PDF/TXT, supports `fixed_size` and `recursive` chunking, creates embeddings, stores vectors in Qdrant, and stores document/chunk metadata in SQL.
2. `POST /api/v1/chat`: retrieves relevant chunks with Qdrant, builds a custom prompt (no RetrievalQAChain), uses Redis for multi-turn history, and can collect and persist interview bookings through an LLM tool call.

## Run locally

1. Install Python 3.11+.
2. Create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy `.env.example` to `.env` and set `OPENAI_API_KEY`.
5. Start Qdrant and Redis:

```bash
docker compose up -d
```

6. Start the API:

```bash
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## Example requests

### Ingest a document

```bash
curl -X POST http://127.0.0.1:8000/api/v1/documents/ingest \
  -F "file=@company-handbook.pdf" \
  -F "chunking_strategy=recursive"
```

`chunking_strategy` can be `fixed_size` or `recursive`.

### Chat / ask a question

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"candidate-001","message":"What does the document say about the interview process?"}'
```

Use the same `chat_id` for subsequent messages to continue the conversation. To book an interview, tell the assistant that you want to book one and provide your name, email, date, and time. The assistant asks for missing fields before saving.

## Design notes

- Qdrant stores vectors and payloads; SQL stores durable document, chunk, and booking metadata.
- Redis stores recent conversation messages with a configurable TTL.
- The LLM is allowed to invoke `create_interview_booking` only when all required booking details are present. Pydantic validates the arguments and SQL enforces unique booking email/date/time combinations.
- The RAG pipeline is implemented explicitly: embed query → vector search → construct grounded prompt → call chat model.
- Upload size and allowed extensions are checked. For production, add authentication, rate limiting, malware scanning, object storage, migrations (Alembic), observability, and stricter booking conflict rules.

## Environment variables
See `.env.example`. The defaults are suitable for local development only.
