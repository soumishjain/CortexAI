import pytest
from uuid import uuid4

from src.services.memory_service import (
    save_memory,
    retrieve_memories,
)


@pytest.mark.asyncio
async def test_save_and_retrieve_memory(db_session):
    user_id = uuid4()

    await save_memory(
        db=db_session,
        user_id=user_id,
        category="project",
        key="CortexAI tech stack",
        value="FastAPI and PostgreSQL",
    )

    await db_session.commit()

    memories = await retrieve_memories(
        db=db_session,
        user_id=user_id,
    )

    assert len(memories) == 1
    assert memories[0].category == "project"
    assert memories[0].value == "FastAPI and PostgreSQL"