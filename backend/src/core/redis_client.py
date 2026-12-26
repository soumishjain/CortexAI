from redis.asyncio import Redis
from src.core.config import settings


redis_client = Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5,
    health_check_interval=30
)


async def check_redis_connection():
    return await redis_client.ping()


async def close_redis_connection():
    await redis_client.aclose()