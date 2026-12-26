from uuid import uuid4

import pytest
from langchain_core.messages import SystemMessage
from sqlalchemy import select

from src.db.models import UserProfile
from src.services import chat_service
from src.services.user_memory_service import (
    extract_user_name,
    remember_or_load_user_name,
)


def test_extract_user_name_from_explicit_introduction():
    assert extract_user_name("My name is Ada Lovelace.") == "Ada Lovelace"
    assert (
        extract_user_name("You can call me Grace Hopper, and I code.")
        == "Grace Hopper"
    )
    assert extract_user_name("I am a software engineer.") is None


@pytest.mark.anyio
async def test_user_name_is_available_in_a_different_conversation(
    db_session, monkeypatch
):
    client_id = uuid4()
    seen_contexts = []

    async def fake_build_context(**kwargs):
        return []

    class FakeGraph:
        async def ainvoke(self, state):
            seen_contexts.append(state["context"])
            return {"answer": "Test reply", "sources": []}

    monkeypatch.setattr(chat_service, "build_context", fake_build_context)
    monkeypatch.setattr(chat_service, "agent_graph", FakeGraph())

    first_reply = await chat_service.generate_reply(
        message="My name is Ada Lovelace.",
        conversation_id=None,
        db=db_session,
        client_id=client_id,
    )
    second_reply = await chat_service.generate_reply(
        message="What is my name?",
        conversation_id=None,
        db=db_session,
        client_id=client_id,
    )

    assert first_reply["conversation_id"] != second_reply["conversation_id"]
    assert any(
        isinstance(item, SystemMessage)
        and "The user's name is Ada Lovelace" in item.content
        for item in seen_contexts[1]
    )

    result = await db_session.execute(
        select(UserProfile).where(UserProfile.id == client_id)
    )
    profile = result.scalar_one()
    assert profile.name == "Ada Lovelace"


@pytest.mark.anyio
async def test_user_name_memory_is_skipped_without_client_id(db_session):
    assert await remember_or_load_user_name(
        db=db_session,
        client_id=None,
        message="My name is Ada Lovelace.",
    ) is None
