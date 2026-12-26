from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.db.models import User
from src.services.auth_service import get_current_user

from src.services.workflow_service import (
    get_owned_workflow,
    serialize_workflow,
    resume_workflow,
)
from src.services.stream_service import stream_operation
from src.db.session import AsyncSessionLocal


router = APIRouter(
    prefix="/workflows",
    tags=["Workflows"],
)


class ResumeRequest(BaseModel):
    approved: bool | None = None


@router.get("/{conversation_id}/{workflow_id}")
async def get_workflow(
    conversation_id: UUID,
    workflow_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    graph = request.app.state.workflow_graph

    _, snapshot = await get_owned_workflow(
        graph,
        db,
        current_user.id,
        conversation_id,
        workflow_id,
    )

    return serialize_workflow(snapshot, workflow_id)


@router.post("/{conversation_id}/{workflow_id}/resume")
async def resume(
    conversation_id: UUID,
    workflow_id: UUID,
    payload: ResumeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await resume_workflow(
        graph=request.app.state.workflow_graph,
        db=db,
        user_id=current_user.id,
        conversation_id=conversation_id,
        workflow_id=workflow_id,
        approved=payload.approved,
    )


@router.post(
    "/{conversation_id}/{workflow_id}/resume/stream"
)
async def resume_stream(
    conversation_id: UUID,
    workflow_id: UUID,
    payload: ResumeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
):

    user_id = current_user.id
    graph = request.app.state.workflow_graph

    async def operation():

        async with AsyncSessionLocal() as db:

            return await resume_workflow(
                graph=graph,
                db=db,
                user_id=user_id,
                conversation_id=conversation_id,
                workflow_id=workflow_id,
                approved=payload.approved,
            )

    return stream_operation(operation)