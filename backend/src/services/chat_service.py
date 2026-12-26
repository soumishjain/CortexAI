from uuid import UUID
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from langchain_core.messages import SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.core.config import settings
from src.services.context_manager import build_context
from src.services.message_service import add_message
from src.services.user_memory_service import remember_or_load_user_name
from src.agents.graph import agent_graph
from src.agents.vision import answer_about_stored_image
from src.db.models import Conversation, ImageAsset, Document
from src.services.workflow_service import start_workflow
from src.core.events import emit_event

from src.services.memory_service import (
    save_memory,
    retrieve_memories,
)

from src.services.memory_extractor import extract_memories


llm = ChatGoogleGenerativeAI(
    model=settings.GEMINI_MODEL,
    google_api_key=settings.GOOGLE_API_KEY,
    temperature=0,
    max_output_tokens=settings.MAX_OUTPUT_TOKENS,
)


def extract_text(content) -> str:
    """Normalize the model response into plain text."""
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        return "\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        ).strip()

    return str(content).strip()


def looks_like_image_follow_up(message: str) -> bool:
    text = message.lower().strip()

    image_terms = (
        "image",
        "picture",
        "photo",
        "screenshot",
        "uploaded",
        "shown above",
        "in the image",
        "in this picture",
        "in the screenshot",
    )

    if any(term in text for term in image_terms):
        return True

    has_reference = bool(
        re.search(r"\b(it|this|that|these|those|above)\b", text)
    )

    has_action = bool(
        re.search(
            r"\b(explain|describe|analy[sz]e|fix|debug|"
            r"optimi[sz]e|improve|read|extract|summari[sz]e|"
            r"rewrite|convert|solve|change|continue|"
            r"elaborate|expand|mean|failing)\b",
            text,
        )
    )

    return has_reference and has_action


async def generate_reply(
    message: str,
    conversation_id: UUID | None,
    db: AsyncSession,
    user_id: UUID,
    document_id: UUID | None = None,
    image_id: UUID | None = None,
    workflow_graph=None,
) -> dict:
    try:
                # Validate document ownership.
        if document_id is not None:
            document_result = await db.execute(
                select(Document).where(
                    Document.id == document_id,
                    Document.user_id == user_id,
                )
            )

            document = document_result.scalar_one_or_none()

            if document is None:
                raise ValueError("Document not found.")

            if document.status != "indexed":
                raise ValueError(
                    "Document is not ready for querying."
                )
        
        # 1. Validate image requests.
        if image_id is not None and conversation_id is None:
            raise ValueError(
                "An image requires an existing conversation."
            )

        # 2. Get an existing conversation or create a new one.
        if conversation_id is not None:
            result = await db.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id,
                )
            )

            conversation = result.scalar_one_or_none()

            if conversation is None:
                raise ValueError("Conversation not found.")

        else:
            conversation = Conversation(
                title=message[:50] or "New conversation",
                user_id=user_id,
            )

            db.add(conversation)
            await db.flush()

        # 3. Save the current user's message.
        user_message = await add_message(
            db=db,
            conversation_id=conversation.id,
            role="user",
            content=message,
        )
        await db.commit()
        await emit_event(
            "conversation_ready",
            conversation_id=str(conversation.id),
        )

        await emit_event(
            "memory_loading",
            message="Loading conversation memory.",
        )

        
        # 4. Load or update persistent user memory.
        user_name = await remember_or_load_user_name(
            db=db,
            client_id=user_id,
            message=message,
        )

        # Extract and save long-term memories.
        extracted_memories = await extract_memories(
            llm=llm,
            message=message,
        )

        for memory in extracted_memories:
            await save_memory(
                db=db,
                user_id=user_id,
                category=memory["category"],
                key=memory["key"],
                value=memory["value"],
            )

        if extracted_memories:
            await db.commit()

        # Retrieve saved memories.
        saved_memories = await retrieve_memories(
            db=db,
            user_id=user_id,
            limit=20,
        )


        # 5. Find images belonging to this conversation.
        selected_image_id = image_id

        if selected_image_id is None and conversation_id is not None:
            image_result = await db.execute(
                select(ImageAsset)
                .where(
                    ImageAsset.conversation_id == conversation.id
                )
                .order_by(ImageAsset.created_at.desc())
            )

            images = list(image_result.scalars().all())

            if images and looks_like_image_follow_up(message):
                if len(images) == 1:
                    selected_image_id = images[0].id

                else:
                    text = message.lower()

                    explicitly_latest = any(
                        phrase in text
                        for phrase in (
                            "latest image",
                            "last image",
                            "most recent image",
                            "latest screenshot",
                            "last screenshot",
                            "latest picture",
                        )
                    )

                    if explicitly_latest:
                        selected_image_id = images[0].id

                    else:
                        clarification = (
                            "There are multiple images in this "
                            "conversation. Please specify which "
                            "image you mean, or provide the "
                            "relevant image_id."
                        )

                        await add_message(
                            db=db,
                            conversation_id=conversation.id,
                            role="assistant",
                            content=clarification,
                        )
                        await db.commit()

                        return {
                            "conversation_id": conversation.id,
                            "reply": clarification,
                            "sources": [],
                        }

        # 6. Build context from the current conversation.
        await emit_event(
            "context_building",
            message="Preparing conversation context.",
        )
        context = await build_context(
            llm=llm,
            conversation=conversation,
            db=db,
            current_message_id=user_message.id,
        )

        # 7. Inject persistent memory into the model context.
        # This must happen AFTER build_context and BEFORE ainvoke.
        if user_name:
            context.insert(
                1,
                SystemMessage(
                    content=(
                        "Persistent user memory:\n"
                        f"The user's name is {user_name}.\n"
                        "This information was retrieved from "
                        "stored user memory. Use it when relevant "
                        "and do not ask the user for it again."
                    )
                ),
            )

        if saved_memories:
            memory_text = "\n".join(
                f"- [{memory.category}] {memory.key}: {memory.value}"
                for memory in saved_memories
            )

            context.insert(
                1,
                SystemMessage(
                    content=(
                        "Relevant persistent user memories:\n"
                        f"{memory_text}\n"
                        "Use these facts when relevant. "
                        "Do not assume facts beyond what is stored."
                    )
                ),
            )

        # 8. Handle image questions and follow-ups.
        if selected_image_id is not None:
            await emit_event(
                "image_processing",
                message="Analyzing the selected image.",
            )
            history_lines = []

            for item in context:
                item_type = getattr(item, "type", "")

                if item_type == "system":
                    continue

                content = getattr(item, "content", "")

                if isinstance(content, str) and content.strip():
                    history_lines.append(
                        f"{item_type}: {content}"
                    )

            history_text = "\n".join(history_lines)

            contextual_question = (
                f"Conversation history:\n{history_text}\n\n"
                f"Current user question:\n{message}\n\n"
                "Answer the current question about the selected "
                "image. Use the conversation history to resolve "
                "references such as 'it', 'this', or 'that'. "
                "Do not merely repeat previous answers. If the "
                "question asks for a modification or optimization, "
                "provide the requested result."
            )

            answer = await answer_about_stored_image(
                image_id=selected_image_id,
                conversation_id=conversation.id,
                question=contextual_question,
                db=db,
            )

            await add_message(
                db=db,
                conversation_id=conversation.id,
                role="assistant",
                content=answer,
            )
            await db.commit()

            return {
                "conversation_id": conversation.id,
                "reply": answer,
                "sources": [],
            }

        # 9. Run persistent workflow.
        result = await start_workflow(
            graph=workflow_graph,
            query=message,
            context=context,
            user_id=user_id,
            conversation_id=conversation.id,
            document_id=document_id,
        )

        print("\n========== WORKFLOW DEBUG ==========")
        print("Workflow ID:", result["workflow_id"])
        print("Status:", result["status"])
        print("Plan:", result["plan"])
        print("====================================\n")

        if result["status"] in {
            "awaiting_approval",
            "interrupted",
        }:
            return result

        reply = result["reply"]

        if not reply.strip():
            raise RuntimeError("Empty workflow response.")

        await add_message(
            db=db,
            conversation_id=conversation.id,
            role="assistant",
            content=reply,
        )

        await db.commit()

        return result

    except ValueError:
        await db.rollback()
        raise

    except Exception:
        await db.rollback()
        raise
