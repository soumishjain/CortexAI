from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.services.memory_service import (
    retrieve_memories,
    delete_memory,
)

router = APIRouter(prefix="/memories", tags=["Memory"])


@router.get("/{user_id}")
async def get_memories(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    memories = await retrieve_memories(
        db=db,
        user_id=user_id,
        limit=100,
    )

    return {
        "memories": [
            {
                "id": str(memory.id),
                "category": memory.category,
                "key": memory.key,
                "value": memory.value,
                "updated_at": memory.updated_at,
            }
            for memory in memories
        ]
    }


@router.delete("/{user_id}/{memory_id}")
async def remove_memory(
    user_id: UUID,
    memory_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_memory(
        db=db,
        user_id=user_id,
        memory_id=memory_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Memory not found.",
        )

    await db.commit()

    return {"message": "Memory deleted successfully."}