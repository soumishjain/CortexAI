
from io import BytesIO
import base64

from PIL import Image, UnidentifiedImageError
from langchain_core.messages import HumanMessage, SystemMessage

from src.agents.router import answer_llm
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import ImageAsset


MAX_IMAGE_SIZE = 10 * 1024 * 1024

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}


async def answer_image_question(
    image_bytes: bytes,
    mime_type: str,
    question: str,
) -> str:
    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise ValueError("Image size must not exceed 10 MB.")

    if mime_type not in ALLOWED_IMAGE_TYPES:
        raise ValueError(
            "Only JPEG, PNG, and WebP images are supported."
        )

    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.verify()

        with Image.open(BytesIO(image_bytes)) as image:
            image_format = image.format

    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The uploaded file is not a valid image.") from exc

    expected_formats = {
        "image/jpeg": "JPEG",
        "image/png": "PNG",
        "image/webp": "WEBP",
    }

    if image_format != expected_formats[mime_type]:
        raise ValueError(
            "The image content does not match its declared MIME type."
        )

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    messages = [
        SystemMessage(
            content=(
                "You are CortexAI, a multimodal AI assistant. "
                "Analyze the supplied image carefully and answer the "
                "user's question accurately. If the image does not "
                "contain enough information, say so. Do not invent "
                "details that cannot be determined from the image."
            )
        ),
        HumanMessage(
            content=[
                {
                    "type": "text",
                    "text": question,
                },
                {
                    "type": "image",
                    "base64": base64.b64encode(image_bytes).decode("utf-8"),
                    "mime_type": mime_type,
                },
            ]
        ),
    ]

    response = await answer_llm.ainvoke(messages)
    content = response.content

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        return "\n".join(
            item["text"]
            for item in content
            if isinstance(item, dict)
            and item.get("type") == "text"
        ).strip()

    return str(content).strip()

async def load_stored_image(
    image_id: UUID,
    conversation_id: UUID,
    db: AsyncSession,
) -> tuple[bytes, str]:
    result = await db.execute(
        select(ImageAsset).where(
            ImageAsset.id == image_id,
            ImageAsset.conversation_id == conversation_id,
        )
    )

    asset = result.scalar_one_or_none()

    if asset is None:
        raise ValueError(
            "Image not found in the specified conversation."
        )

    image_path = Path(asset.storage_path)

    if not image_path.is_file():
        raise FileNotFoundError(
            "Stored image file is missing."
        )

    image_bytes = image_path.read_bytes()

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise ValueError(
            "Stored image exceeds the allowed size."
        )

    return image_bytes, asset.mime_type


async def answer_about_stored_image(
    image_id: UUID,
    conversation_id: UUID,
    question: str,
    db: AsyncSession,
) -> str:
    image_bytes, mime_type = await load_stored_image(
        image_id=image_id,
        conversation_id=conversation_id,
        db=db,
    )

    return await answer_image_question(
        image_bytes=image_bytes,
        mime_type=mime_type,
        question=question,
    )