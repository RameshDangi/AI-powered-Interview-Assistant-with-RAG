from uuid import uuid4

from qdrant_client import AsyncQdrantClient, models

from app.core.config import get_settings

settings = get_settings()
qdrant = AsyncQdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)


async def ensure_collection() -> None:
    collections = await qdrant.get_collections()
    names = {collection.name for collection in collections.collections}
    if settings.qdrant_collection not in names:
        await qdrant.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=models.VectorParams(size=settings.embedding_dimension, distance=models.Distance.COSINE),
        )


async def upsert_chunks(chunks: list[str], vectors: list[list[float]], document_id: str, filename: str) -> list[str]:
    ids = [str(uuid4()) for _ in chunks]
    points = [
        models.PointStruct(
            id=vector_id,
            vector=vector,
            payload={"document_id": document_id, "filename": filename, "chunk_index": index, "text": chunk},
        )
        for index, (vector_id, vector, chunk) in enumerate(zip(ids, vectors, chunks, strict=True))
    ]
    await qdrant.upsert(collection_name=settings.qdrant_collection, points=points, wait=True)
    return ids


async def search_chunks(vector: list[float], limit: int) -> list[dict[str, str]]:
    result = await qdrant.query_points(
        collection_name=settings.qdrant_collection,
        query=vector,
        limit=limit,
        with_payload=True,
    )
    matches: list[dict[str, str]] = []
    for point in result.points:
        payload = point.payload or {}
        matches.append({
            "text": str(payload.get("text", "")),
            "filename": str(payload.get("filename", "unknown")),
            "document_id": str(payload.get("document_id", "")),
            "score": str(point.score),
        })
    return matches
