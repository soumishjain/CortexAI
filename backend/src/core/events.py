import asyncio
import logging

from contextvars import ContextVar
from datetime import datetime, timezone


logger = logging.getLogger(__name__)


event_queue: ContextVar[
    asyncio.Queue | None
] = ContextVar(
    "event_queue",
    default=None
)


active_job_id: ContextVar[
    str | None
] = ContextVar(
    "active_job_id",
    default=None
)


async def emit_event(event: str, **data):

    payload = {
        **data,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }

    queue = event_queue.get()

    if queue is not None:

        await queue.put({
            "event": event,
            "data": payload
        })

    job_id = active_job_id.get()

    if job_id is not None:

        from src.services.job_event_service import (
            publish_job_event
        )

        try:
            await publish_job_event(
                job_id=job_id,
                event=event,
                data=payload
            )

        except Exception:
            logger.warning(
                "Failed to publish job event",
                exc_info=True
            )