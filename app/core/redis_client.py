"""Redis client for caching and leaderboards."""
import redis.asyncio as redis

from app.config import settings

_redis: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    """Get Redis client. Raises if not initialized."""
    if _redis is None:
        raise RuntimeError("Redis not initialized")
    return _redis


async def init_redis():
    """Initialize Redis connection."""
    global _redis
    _redis = redis.from_url(settings.redis_url, decode_responses=True)


async def close_redis():
    """Close Redis connection."""
    global _redis
    if _redis:
        await _redis.close()
        _redis = None
