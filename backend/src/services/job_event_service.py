import json

from datetime import datetime, timezone

from src.core.redis_client import redis_client


EVENT_TTL = 86400
MAX_EVENTS = 5000


def job_stream_key(job_id: str):
    return f"jobs:{job_id}:events"


async def publish_job_event(
    job_id: str,
    event: str,
    data: dict
):

    key = job_stream_key(job_id)

    payload = {
        **data,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }

    async with redis_client.pipeline(
        transaction=True
    ) as pipe:

        pipe.xadd(
            key,
            {
                "event": event,
                "data": json.dumps(
                    payload,
                    default=str,
                    ensure_ascii=False
                )
            },
            maxlen=MAX_EVENTS,
            approximate=True
        )

        pipe.expire(key, EVENT_TTL)

        await pipe.execute()


async def read_job_events(
    job_id: str,
    last_id: str = "0-0"
):

    return await redis_client.xread(
        {
            job_stream_key(job_id): last_id
        },
        count=100,
        block=5000
    )