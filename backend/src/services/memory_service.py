from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import UserMemory


VALID_CATEGORIES = {
    "preference",
    "project",
    "goal",
    "personal_fact",
    "instruction",
}


async def save_memory(
    db: AsyncSession,
    user_id: UUID,
    category: str,
    key: str,
    value: str,
) -> UserMemory:
    """
    Save a new memory or update an existing memory.
    """

    category = category.strip().lower()
    key = key.strip()
    value = value.strip()

    if category not in VALID_CATEGORIES:
        raise ValueError(f"Invalid memory category: {category}")

    if not key or not value:
        raise ValueError("Memory key and value cannot be empty.")

    result = await db.execute(
        select(UserMemory).where(
            UserMemory.user_id == user_id,
            UserMemory.category == category,
            UserMemory.key == key,
        )
    )

    memory = result.scalar_one_or_none()

    if memory:
        memory.value = value
    else:
        memory = UserMemory(
            user_id=user_id,
            category=category,
            key=key,
            value=value,
        )
        db.add(memory)

    await db.flush()

    return memory


async def retrieve_memories(
    db: AsyncSession,
    user_id: UUID,
    limit: int = 20,
) -> list[UserMemory]:
    """
    Retrieve the latest memories belonging to a user.
    """

    result = await db.execute(
        select(UserMemory)
        .where(UserMemory.user_id == user_id)
        .order_by(UserMemory.updated_at.desc())
        .limit(limit)
    )

    return list(result.scalars().all())


async def delete_memory(
    db: AsyncSession,
    user_id: UUID,
    memory_id: UUID,
) -> bool:
    """
    Delete a specific memory belonging to a user.
    """

    result = await db.execute(
        select(UserMemory).where(
            UserMemory.id == memory_id,
            UserMemory.user_id == user_id,
        )
    )

    memory = result.scalar_one_or_none()

    if memory is None:
        return False

    await db.delete(memory)
    await db.flush()

    return True
