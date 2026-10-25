from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_google_genai import ChatGoogleGenerativeAI
import re
from src.core.config import settings
from src.services.context_manager import build_context
from src.services.message_service import add_message
from src.agents.graph import agent_graph
from src.agents.vision import answer_about_stored_image
from src.db.models import Conversation, ImageAsset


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

    # Direct references to an image or its contents
    image_terms = (
        "image", "picture", "photo", "screenshot",
        "uploaded", "shown above", "in the image",
        "in this picture", "in the screenshot",
    )

    if any(term in text for term in image_terms):
        return True

    # Short follow-ups such as "Now optimize it"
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
    document_id: UUID | None = None,
    image_id: UUID | None = None,
) -> dict:
    try:
        # 1. Validate image requests
        if image_id is not None and conversation_id is None:
            raise ValueError("An image requires an existing conversation.")

        # 2. Get or create conversation
        if conversation_id is not None:
            result = await db.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id
                )
            )
            conversation = result.scalar_one_or_none()

            if conversation is None:
                raise ValueError("Conversation not found.")
        else:
            conversation = Conversation(
                title=message[:50] or "New conversation"
            )
            db.add(conversation)
            await db.flush()

        # 3. Save the user's message
        user_message = await add_message(
            db=db,
            conversation_id=conversation.id,
            role="user",
            content=message,
        )
        await db.commit()

        # 4. Find images belonging to this conversation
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
                            "There are multiple images in this conversation. "
                            "Please specify which image you mean, or provide "
                            "the relevant image_id."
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

        # 5. Build conversation context
        context = await build_context(
            llm=llm,
            conversation=conversation,
            db=db,
            current_message_id=user_message.id,
        )

        # 6. Handle image questions and follow-ups
        if selected_image_id is not None:
            # Convert previous conversation messages into text so the
            # vision model can understand follow-up references.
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
                "Answer the current question about the selected image. "
                "Use the conversation history to resolve references such "
                "as 'it', 'this', or 'that'. Do not merely repeat previous "
                "answers. If the question asks for a modification or "
                "optimization, provide the requested result."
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

        # 7. Existing normal chat, web research and document flow
        result = await agent_graph.ainvoke({
            "query": message,
            "context": context,
            "document_id": str(document_id) if document_id else None,
            "route": "direct",
            "reason": "",
            "answer": "",
            "sources": [],
        })

        reply = result.get("answer", "")
        sources = result.get("sources", [])

        if not reply or not reply.strip():
            raise RuntimeError("The agent returned an empty response.")

        await add_message(
            db=db,
            conversation_id=conversation.id,
            role="assistant",
            content=reply,
        )
        await db.commit()

        return {
            "conversation_id": conversation.id,
            "reply": reply,
            "sources": sources,
        }

    except ValueError:
        await db.rollback()
        raise

    except Exception:
        await db.rollback()
        raise