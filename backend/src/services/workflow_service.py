from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select, text
from langgraph.types import Command

from src.db.session import engine
from src.core.events import emit_event
from src.db.models import Conversation, Document
from src.services.message_service import add_message


def workflow_config(user_id, conversation_id, workflow_id):
    return {
        "configurable": {
            "thread_id": (
                f"{user_id}:{conversation_id}:{workflow_id}"
            )
        },
        "recursion_limit": 50,
    }


def serialize_workflow(snapshot, workflow_id):
    state = snapshot.values

    interrupts = [
        item.value
        for task in snapshot.tasks
        for item in task.interrupts
    ]

    status = (
        "awaiting_approval"
        if interrupts
        else "interrupted"
        if snapshot.next
        else state.get("status", "completed")
    )

    return {
        "workflow_id": str(workflow_id),
        "conversation_id": state["conversation_id"],
        "status": status,
        "plan": state.get("plan", {}),
        "reply": state.get("answer", ""),
        "sources": state.get("sources", []),
    }


async def start_workflow(
    graph,
    query,
    context,
    user_id,
    conversation_id,
    document_id=None,
):
    workflow_id = uuid4()
    await emit_event(
        "workflow_started",
        workflow_id=str(workflow_id),
        conversation_id=str(conversation_id),
    )

    config = workflow_config(
        user_id,
        conversation_id,
        workflow_id,
    )

    await graph.ainvoke(
        {
            "query": query,
            "context": context,
            "user_id": str(user_id),
            "conversation_id": str(conversation_id),
            "document_id": (
                str(document_id) if document_id else None
            ),
            "require_approval": True,
        },
        config=config,
        durability="sync",
    )

    snapshot = await graph.aget_state(config)

    result = serialize_workflow(snapshot, workflow_id)

    if result["status"] == "awaiting_approval":

        await emit_event(
            "approval_required",
            workflow_id=str(workflow_id),
            conversation_id=str(conversation_id),
            plan=result["plan"],
        )

    return result


async def get_owned_workflow(
    graph,
    db,
    user_id,
    conversation_id,
    workflow_id,
):
    conversation = await db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )

    if conversation is None:
        raise HTTPException(404, "Conversation not found.")

    config = workflow_config(
        user_id,
        conversation_id,
        workflow_id,
    )

    snapshot = await graph.aget_state(config)

    if not snapshot.values:
        raise HTTPException(404, "Workflow not found.")

    state = snapshot.values

    if (
        state.get("user_id") != str(user_id)
        or state.get("conversation_id")
        != str(conversation_id)
    ):
        raise HTTPException(404, "Workflow not found.")

    return config, snapshot


async def resume_workflow(
    graph,
    db,
    user_id,
    conversation_id,
    workflow_id,
    approved=None,
):
    # Prevent concurrent resume requests across workers.
    lock_key = str(workflow_id)

    async with engine.connect() as connection:

        acquired = await connection.scalar(
            text(
                "SELECT pg_try_advisory_lock("
                "hashtextextended(:key, 0))"
            ),
            {"key": lock_key},
        )

        await connection.commit()

        if not acquired:
            raise HTTPException(
                409, "Workflow is already running."
            )

        try:
            config, snapshot = await get_owned_workflow(
                graph,
                db,
                user_id,
                conversation_id,
                workflow_id,
            )

            if not snapshot.next:
                return serialize_workflow(
                    snapshot, workflow_id
                )

            document_id = snapshot.values.get(
                "document_id"
            )

            if document_id:
                document = await db.scalar(
                    select(Document).where(
                        Document.id == UUID(document_id),
                        Document.user_id == user_id,
                        Document.status == "indexed",
                    )
                )

                if document is None:
                    raise HTTPException(
                        409,
                        "Attached document is unavailable.",
                    )

            await db.commit()

            pending_approval = any(
                task.interrupts
                for task in snapshot.tasks
            )

            if pending_approval:
                if approved is None:
                    raise HTTPException(
                        400, "Approval decision required."
                    )

                graph_input = Command(
                    resume={"approved": approved}
                )
            else:
                graph_input = None

            await emit_event(
                "workflow_resumed",
                workflow_id=str(workflow_id),
                conversation_id=str(conversation_id),
                approved=approved,
            )

            await graph.ainvoke(
                graph_input,
                config=config,
                durability="sync",
            )

            snapshot = await graph.aget_state(config)

            result = serialize_workflow(
                snapshot, workflow_id
            )

            if not snapshot.next and result["reply"]:
                await add_message(
                    db=db,
                    conversation_id=conversation_id,
                    role="assistant",
                    content=result["reply"],
                )

                await db.commit()

            return result

        finally:
            await connection.execute(
                text(
                    "SELECT pg_advisory_unlock("
                    "hashtextextended(:key, 0))"
                ),
                {"key": lock_key},
            )
            await connection.commit()