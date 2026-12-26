import time

from src.core.celery_app import celery_app
from src.core.events import active_job_id, emit_event
import selectors
import sys
from src.services.workflow_service import resume_workflow
from datetime import datetime, timedelta, timezone

@celery_app.task(name="cortexai.demo_task")
def demo_task(seconds: int):

    for i in range(seconds):
        time.sleep(1)

        print(f"Processing step {i + 1}/{seconds}")

    return {
        "status": "completed",
        "message": "Background task completed",
        "duration": seconds
    }



import asyncio
import logging
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from sqlalchemy import update

from src.db.models import BackgroundJob
from src.db.session import AsyncSessionLocal, engine

from src.agents.checkpoint import checkpoint_lifespan
from src.agents.workflow import build_workflow_graph

from src.services.chat_service import generate_reply


logger = logging.getLogger(__name__)


async def execute_ai_job(job_id: str):

    job_uuid = UUID(job_id)

    async with AsyncSessionLocal() as db:

        # Atomically claim the queued job.
        result = await db.execute(
            update(BackgroundJob)
            .where(
                BackgroundJob.id == job_uuid,
                BackgroundJob.status == "queued"
            )
            .values(status="running")
        )

        if result.rowcount != 1:
            await db.rollback()
            return {"status": "skipped"}

        await db.commit()

        job = await db.get(
            BackgroundJob,
            job_uuid
        )

        try:
            async with checkpoint_lifespan() as checkpointer:

                graph = build_workflow_graph(
                    checkpointer
                )

                response = await generate_reply(
                    message=job.message,
                    conversation_id=job.conversation_id,
                    document_id=job.document_id,
                    user_id=job.user_id,
                    db=db,
                    workflow_graph=graph
                )

            job.conversation_id = UUID(
                str(response["conversation_id"])
            )

            if response.get("workflow_id"):
                job.workflow_id = UUID(
                    str(response["workflow_id"])
                )

            job.status = response.get(
                "status",
                "completed"
            )

            job.result = jsonable_encoder(response)
            job.error = None

            await db.commit()

            return {
                "job_id": job_id,
                "status": job.status
            }

        except Exception:

            logger.exception(
                "Background job failed: %s",
                job_id
            )

            await db.rollback()

            await db.execute(
                update(BackgroundJob)
                .where(BackgroundJob.id == job_uuid)
                .values(
                    status="failed",
                    error="Background execution failed."
                )
            )

            await db.commit()

            raise


async def resume_ai_job(
    job_id: str,
    approved: bool | None = None
):
    job_uuid = UUID(job_id)

    async with AsyncSessionLocal() as db:

        # Atomically claim the job for resumption.
        result = await db.execute(
            update(BackgroundJob)
            .where(
                BackgroundJob.id == job_uuid,
                BackgroundJob.status == "resume_queued"
            )
            .values(status="running")
        )

        if result.rowcount != 1:
            await db.rollback()
            return {"status": "skipped"}

        await db.commit()

        job = await db.get(BackgroundJob, job_uuid)

        try:
            if not job.workflow_id or not job.conversation_id:
                raise ValueError(
                    "Job is missing workflow or conversation ID."
                )

            async with checkpoint_lifespan() as checkpointer:

                graph = build_workflow_graph(checkpointer)

                response = await resume_workflow(
                    graph=graph,
                    db=db,
                    user_id=job.user_id,
                    conversation_id=job.conversation_id,
                    workflow_id=job.workflow_id,
                    approved=approved
                )

            job.status = response.get("status", "completed")
            job.result = jsonable_encoder(response)
            job.error = None

            await db.commit()

            return {
                "job_id": job_id,
                "status": job.status
            }

        except Exception:

            logger.exception(
                "Background job resume failed: %s",
                job_id
            )

            await db.rollback()

            await db.execute(
                update(BackgroundJob)
                .where(BackgroundJob.id == job_uuid)
                .values(
                    status="failed",
                    error="Background job resumption failed."
                )
            )

            await db.commit()
            raise

# Reuse one event loop in the sequential worker.
_worker_loop = None


@celery_app.task(
    name="cortexai.execute_ai_job",
    ignore_result=True
)
def execute_ai_job_task(job_id: str):

    global _worker_loop

    if _worker_loop is None:
        if sys.platform == "win32":
            _worker_loop = asyncio.SelectorEventLoop(selectors.SelectSelector())
        else:
            _worker_loop = asyncio.new_event_loop()

        asyncio.set_event_loop(_worker_loop)

    return _worker_loop.run_until_complete(
        run_with_job_events(
            job_id,
            lambda: execute_ai_job(job_id)
        )
    )

from src.services.workflow_service import resume_workflow


@celery_app.task(
    name="cortexai.resume_ai_job",
    ignore_result=True
)
def resume_ai_job_task(
    job_id: str,
    approved: bool | None = None
):
    global _worker_loop

    if _worker_loop is None:
        if sys.platform == "win32":
            _worker_loop = asyncio.SelectorEventLoop(
                selectors.SelectSelector()
            )
        else:
            _worker_loop = asyncio.new_event_loop()

        asyncio.set_event_loop(_worker_loop)

    return _worker_loop.run_until_complete(
        run_with_job_events(
            job_id,
            lambda: resume_ai_job(job_id, approved)
        )
    )


async def run_with_job_events(
    job_id: str,
    operation
):

    token = active_job_id.set(job_id)

    try:
        await emit_event(
            "job_started",
            job_id=job_id
        )

        result = await operation()

        await emit_event(
            "job_finished",
            **result
        )

        return result

    except Exception:

        await emit_event(
            "job_failed",
            job_id=job_id,
            message="Background execution failed."
        )

        raise

    finally:
        active_job_id.reset(token)


@celery_app.task(name="cortexai.recover_stuck_jobs")
def recover_stuck_jobs():
    return _worker_loop.run_until_complete(
        _recover_stuck_jobs()
    )


async def _recover_stuck_jobs():
    async with AsyncSessionLocal() as db:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=15)

        result = await db.execute(
            update(BackgroundJob)
            .where(
                BackgroundJob.status == "running",
                BackgroundJob.updated_at < cutoff
            )
            .values(
                status="interrupted",
                error="Worker interrupted during execution."
            )
        )

        await db.commit()

        return {
            "recovered_jobs": result.rowcount
        }