from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import BackgroundJob


def serialize_job(job: BackgroundJob):
    return {
        "id": str(job.id),
        "conversation_id": (
            str(job.conversation_id)
            if job.conversation_id else None
        ),
        "workflow_id": (
            str(job.workflow_id)
            if job.workflow_id else None
        ),
        "message": job.message,
        "status": job.status,
        "result": job.result,
        "error": job.error,
        "created_at": job.created_at,
        "updated_at": job.updated_at
    }


async def create_job(
    db: AsyncSession,
    user_id: UUID,
    message: str,
    conversation_id: UUID | None = None,
    document_id: UUID | None = None
):
    job = BackgroundJob(
        user_id=user_id,
        message=message,
        conversation_id=conversation_id,
        document_id=document_id,
        status="queued"
    )

    db.add(job)

    await db.commit()
    await db.refresh(job)

    return job


async def get_owned_job(
    db: AsyncSession,
    job_id: UUID,
    user_id: UUID
):
    job = await db.scalar(
        select(BackgroundJob).where(
            BackgroundJob.id == job_id,
            BackgroundJob.user_id == user_id
        )
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )

    return job


async def get_user_jobs(
    db: AsyncSession,
    user_id: UUID
):
    result = await db.scalars(
        select(BackgroundJob)
        .where(BackgroundJob.user_id == user_id)
        .order_by(BackgroundJob.created_at.desc())
        .limit(50)
    )

    return [
        serialize_job(job)
        for job in result.all()
    ]