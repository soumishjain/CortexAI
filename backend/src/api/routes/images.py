
import asyncio
import logging
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.vision import answer_image_question
from src.db.models import Conversation, ImageAsset, User
from src.services.auth_service import get_current_user
from src.db.session import get_db
from src.services.message_service import add_message

router = APIRouter(prefix="/images", tags=["Images"])

logger = logging.getLogger(__name__)

IMAGE_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "data" / "images"
)

MAX_IMAGE_SIZE = 10 * 1024 * 1024

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


@router.post("/ask")
async def ask_about_image(
    question: str = Form(..., min_length=1, max_length=5000),
    conversation_id: UUID | None = Form(default=None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    mime_type = file.content_type

    if mime_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Only JPEG, PNG, and WebP images are supported.",
        )

    image_bytes = await file.read(MAX_IMAGE_SIZE + 1)

    try:
        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="The uploaded image is empty.",
            )

        if len(image_bytes) > MAX_IMAGE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image size must not exceed 10 MB.",
            )

        question = question.strip()

        if not question:
            raise HTTPException(
                status_code=422,
                detail="Question cannot be empty.",
            )

        if conversation_id is None:
            conversation = Conversation(
                user_id=current_user.id,
                title=question[:50] or "Image conversation",
            )
            db.add(conversation)
            await db.flush()
        else:
            result = await db.execute(
                select(Conversation)
                .where(
                    Conversation.id == conversation_id,
                    Conversation.user_id == current_user.id,
                )
                .with_for_update()
            )
            conversation = result.scalar_one_or_none()

            if conversation is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found.",
                )

        IMAGE_DIRECTORY.mkdir(parents=True, exist_ok=True)

        image_id = uuid4()
        filename = f"{image_id}{ALLOWED_IMAGE_TYPES[mime_type]}"
        image_path = IMAGE_DIRECTORY / filename

        image_path.write_bytes(image_bytes)

        asset = ImageAsset(
            id=image_id,
            conversation_id=conversation.id,
            filename=Path(file.filename or "image").name,
            storage_path=str(image_path),
            mime_type=mime_type,
            file_size=len(image_bytes),
        )

        db.add(asset)

        await add_message(
            db=db,
            conversation_id=conversation.id,
            role="user",
            content=(
                f"[Image uploaded: {asset.filename}]\n"
                f"Question: {question}"
            ),
        )

        await db.commit()

        try:
            answer = await answer_image_question(
                image_bytes=image_bytes,
                mime_type=mime_type,
                question=question,
            )
        except Exception:
            logger.exception("Image analysis failed")
            raise HTTPException(
                status_code=502,
                detail="Failed to analyze the image.",
            )

        await add_message(
            db=db,
            conversation_id=conversation.id,
            role="assistant",
            content=answer,
        )

        await db.commit()

        return {
            "conversation_id": str(conversation.id),
            "image_id": str(asset.id),
            "filename": asset.filename,
            "question": question,
            "answer": answer,
        }

    except HTTPException:
        await db.rollback()
        raise

    except Exception as exc:
        await db.rollback()
        logger.exception("Image request failed")

        raise HTTPException(
            status_code=500,
            detail="Failed to process the image request.",
        ) from exc

    finally:
        await file.close()