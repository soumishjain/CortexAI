from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.db.models import Conversation, Message, User
from src.services.auth_service import get_current_user


router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


class RenameConversationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)


# Reusable ownership validation
async def get_owned_conversation(
    conversation_id: UUID,
    user_id: UUID,
    db: AsyncSession,
):
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )

    conversation = result.scalar_one_or_none()

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    return conversation


@router.get("")
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(
            Conversation.updated_at.desc(),
            Conversation.id.desc(),
        )
    )

    conversations = result.scalars().all()

    return [
        {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at,
        }
        for conversation in conversations
    ]


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = await get_owned_conversation(
        conversation_id,
        current_user.id,
        db,
    )

    messages_result = await db.execute(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.role.in_(["user", "assistant"]),
        )
        .order_by(Message.sequence.asc())
    )

    messages = messages_result.scalars().all()

    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": [
            {
                "id": message.id,
                "role": message.role,
                "content": message.content,
                "sequence": message.sequence,
                "created_at": message.created_at,
            }
            for message in messages
        ],
    }


@router.patch("/{conversation_id}")
async def rename_conversation(
    conversation_id: UUID,
    request: RenameConversationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = await get_owned_conversation(
        conversation_id,
        current_user.id,
        db,
    )

    title = request.title.strip()

    if not title:
        raise HTTPException(
            status_code=422,
            detail="Title cannot be empty.",
        )

    conversation.title = title

    await db.commit()
    await db.refresh(conversation)

    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
    }


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = await get_owned_conversation(
        conversation_id,
        current_user.id,
        db,
    )

    await db.delete(conversation)
    await db.commit()

    return {
        "message": "Conversation deleted successfully."
    }