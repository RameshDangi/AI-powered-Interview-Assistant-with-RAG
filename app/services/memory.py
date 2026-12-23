import json
from typing import Any

from redis.asyncio import Redis

from app.core.config import get_settings

settings = get_settings()
redis_client = Redis.from_url(settings.redis_url, decode_responses=True)


async def get_history(chat_id: str) -> list[dict[str, str]]:
    raw_messages = await redis_client.lrange(f"chat:{chat_id}", 0, -1)
    return [json.loads(raw) for raw in raw_messages]


async def append_messages(chat_id: str, messages: list[dict[str, str]]) -> None:
    key = f"chat:{chat_id}"
    if messages:
        await redis_client.rpush(key, *(json.dumps(message) for message in messages))
        await redis_client.ltrim(key, -20, -1)
        await redis_client.expire(key, settings.redis_ttl_seconds)
