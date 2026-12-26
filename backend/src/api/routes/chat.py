
from uuid import UUID
import logging

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ContextBudgetExceeded
from src.db.session import get_db
from src.db.models import User
from src.services.chat_service import generate_reply
from src.services.auth_service import get_current_user
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)
from src.services.stream_service import stream_operation
from src.db.session import AsyncSessionLocal

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    conversation_id: UUID | None = None
    document_id: UUID | None = None
    image_id: UUID | None = None


class ChatResponse(BaseModel):
    conversation_id: UUID
    reply: str = ""

    sources: list[dict[str, str | int | None]] = Field(
        default_factory=list
    )

    workflow_id: UUID | None = None
    status: str = "completed"
    plan: dict | None = None

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return await generate_reply(
            message=request.message,
            conversation_id=request.conversation_id,
            db=db,
            document_id=request.document_id,
            image_id=request.image_id,
            user_id=current_user.id,
            workflow_graph=http_request.app.state.workflow_graph,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except ContextBudgetExceeded as exc:
        raise HTTPException(
            status_code=413,
            detail=str(exc),
        ) from exc

    except HTTPException:
        raise

    except Exception:
        await db.rollback()
        logger.exception("Chat endpoint failed")

        raise HTTPException(
            status_code=502,
            detail="Chat request failed. Check backend logs.",
        )

@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    http_request: Request,
    current_user: User = Depends(get_current_user),
):

    user_id = current_user.id
    graph = http_request.app.state.workflow_graph

    async def operation():

        async with AsyncSessionLocal() as db:

            return await generate_reply(
                message=request.message,
                conversation_id=request.conversation_id,
                db=db,
                document_id=request.document_id,
                image_id=request.image_id,
                user_id=user_id,
                workflow_graph=graph,
            )

    return stream_operation(operation)