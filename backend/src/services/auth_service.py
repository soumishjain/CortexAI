from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import User
from src.db.session import get_db

async def get_or_create_google_user(
        db: AsyncSession,
        google_info: dict,
) -> User:
    google_sub = google_info.get("sub")
    email = google_info.get("email")
    verified = google_info.get("email_verified")

    if not google_sub or not email or verified is not True:
        raise ValueError("Google did not provide a verified identity.")

    result = await db.execute(
        select(User).where(User.google_sub == google_sub)
    )

    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            google_sub=google_sub,
            email=email,
            name=google_info.get("name") or email,
            picture=google_info.get("picture"),
        )
        db.add(user)
    else:
        user.email = email
        user.name = google_info.get("name") or user.name
        user.picture = google_info.get("picture")

    await db.commit()
    await db.refresh(user)

    return user


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    raw_user_id = request.session.get("user_id")

    if not raw_user_id:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    try:
        user_id = UUID(raw_user_id)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid session.",
        )

    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found.",
        )

    return user

