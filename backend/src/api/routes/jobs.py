import asyncio
import logging

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import User, Conversation, Document
from src.db.session import get_db

from src.services.auth_service import get_current_user
from sqlalchemy import update
from src.db.models import BackgroundJob
from src.workers.tasks import resume_ai_job_task
from src.services.job_service import (
    create_job,
    get_owned_job,
    get_user_jobs,
    serialize_job
)

from fastapi import Request
from sse_starlette.sse import EventSourceResponse

from src.services.job_event_service import (
    read_job_events
)

from src.workers.tasks import execute_ai_job_task


router = APIRouter(
    prefix="/jobs",
    tags=["Background Jobs"]
)

logger = logging.getLogger(__name__)


class JobRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=5000
    )

    conversation_id: UUID | None = None
    document_id: UUID | None = None


@router.post("", status_code=202)
async def submit_job(
    payload: JobRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if payload.conversation_id:

        conversation = await db.scalar(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == current_user.id
            )
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

    if payload.document_id:

        document = await db.scalar(
            select(Document).where(
                Document.id == payload.document_id,
                Document.user_id == current_user.id,
                Document.status == "indexed"
            )
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Indexed document not found."
            )

    job = await create_job(
        db=db,
        user_id=current_user.id,
        message=payload.message,
        conversation_id=payload.conversation_id,
        document_id=payload.document_id
    )

    try:
        await asyncio.to_thread(
            execute_ai_job_task.apply_async,
            args=[str(job.id)],
            task_id=str(job.id),
            retry=False
        )

    except Exception:

        logger.exception(
            "Failed to publish job %s",
            job.id
        )

        # Publication outcome can be ambiguous.
        # Do not automatically resubmit the job.
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Job submission could not be confirmed.",
                "job_id": str(job.id)
            }
        )

    return serialize_job(job)


@router.get("")
async def list_jobs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_user_jobs(
        db,
        current_user.id
    )


@router.get("/{job_id}")
async def get_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    job = await get_owned_job(
        db,
        job_id,
        current_user.id
    )

    return serialize_job(job)

class JobResumeRequest(BaseModel):
    approved: bool | None = None


@router.post("/{job_id}/resume", status_code=202)
async def resume_job(
    job_id: UUID,
    payload: JobResumeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    job = await get_owned_job(
        db,
        job_id,
        current_user.id
    )

    previous_status = job.status

    if previous_status not in {
        "awaiting_approval",
        "interrupted"
    }:
        raise HTTPException(
            status_code=409,
            detail="Job cannot be resumed."
        )

    if not job.workflow_id or not job.conversation_id:
        raise HTTPException(
            status_code=409,
            detail="Workflow checkpoint unavailable."
        )

    if (
        previous_status == "awaiting_approval"
        and payload.approved is None
    ):
        raise HTTPException(
            status_code=400,
            detail="Approval decision required."
        )

    claimed = await db.execute(
        update(BackgroundJob)
        .where(
            BackgroundJob.id == job_id,
            BackgroundJob.user_id == current_user.id,
            BackgroundJob.status == previous_status
        )
        .values(status="resume_queued")
    )

    if claimed.rowcount != 1:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Job state has changed."
        )

    await db.commit()

    try:
        await asyncio.to_thread(
            resume_ai_job_task.apply_async,
            args=[
                str(job_id),
                payload.approved
            ],
            retry=False
        )

    except Exception:
        logger.exception("Resume publication failed")

        raise HTTPException(
            status_code=503,
            detail="Resume submission could not be confirmed."
        )

    await db.refresh(job)

    return serialize_job(job)

@router.get("/{job_id}/events")
async def stream_job_events(
    job_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    await get_owned_job(
        db,
        job_id,
        current_user.id
    )

    # Release DB transaction before long-lived stream.
    await db.rollback()

    last_event_id = request.headers.get(
        "Last-Event-ID",
        "0-0"
    )

    async def event_generator():

        cursor = last_event_id

        while True:

            if await request.is_disconnected():
                break

            streams = await read_job_events(
                job_id=str(job_id),
                last_id=cursor
            )

            for _, entries in streams:

                for event_id, fields in entries:

                    cursor = event_id

                    yield {
                        "id": event_id,
                        "event": fields["event"],
                        "data": fields["data"]
                    }

    return EventSourceResponse(
        event_generator(),
        ping=15,
        send_timeout=30,
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )