import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import UserProfile

_NAME_PATTERN = re.compile(
    r"\b(?:my name is|call me|you can call me)\s+"
    r"([A-Za-z][A-Za-z'’-]*(?:\s+[A-Za-z][A-Za-z'’-]*){0,2})",
    re.IGNORECASE,
)
_NAME_TRAILING_WORDS = {
    "and",
    "as",
    "because",
    "but",
    "for",
    "from",
    "i",
    "so",
    "that",
    "to",
    "who",
}


def extract_user_name(message: str) -> str | None:
    match = _NAME_PATTERN.search(message)
    if match is None:
        return None

    words = match.group(1).split()
    while words and words[-1].lower() in _NAME_TRAILING_WORDS:
        words.pop()

    if not words:
        return None

    return " ".join(words).strip(" ,.!?;:")


async def remember_or_load_user_name(
    db: AsyncSession,
    client_id: UUID | None,
    message: str,
) -> str | None:
    if client_id is None:
        return None

    name = extract_user_name(message)
    if name:
        statement = (
            insert(UserProfile)
            .values(id=client_id, name=name)
            .on_conflict_do_update(
                index_elements=[UserProfile.id],
                set_={"name": name},
            )
        )
        await db.execute(statement)
        await db.commit()
        return name

    result = await db.execute(
        select(UserProfile.name).where(UserProfile.id == client_id)
    )
    return result.scalar_one_or_none()
