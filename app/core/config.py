from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = 1536
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "knowledge_chunks"
    redis_url: str = "redis://localhost:6379/0"
    redis_ttl_seconds: int = 86400
    database_url: str = "sqlite:///./app.db"
    max_upload_mb: int = 15
    chunk_size: int = 1000
    chunk_overlap: int = 150
    top_k: int = 5


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
