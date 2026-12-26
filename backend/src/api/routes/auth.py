
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from authlib.integrations.starlette_client import OAuth

from src.core.config import settings
from src.db.session import get_db
from src.services.auth_service import (
    get_current_user,
    get_or_create_google_user,
)
from src.db.models import User

import logging

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

oauth = OAuth()

oauth.register(
    name="google",
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url=(
        "https://accounts.google.com/.well-known/"
        "openid-configuration"
    ),
    client_kwargs={
        "scope": "openid email profile",
        "code_challenge_method": "S256",
    },
)


@router.get("/google/login")
async def google_login(request: Request):
    request.session.clear()

    return await oauth.google.authorize_redirect(
        request,
        settings.GOOGLE_REDIRECT_URI,
        code_challenge_method="S256",
    )


@router.get("/google/callback")
async def google_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    try:
        token = await oauth.google.authorize_access_token(
            request
        )

        # Authlib validates the OpenID Connect ID token
        # using the discovery metadata and stored nonce.
        google_info = token.get("userinfo")

        if not google_info:
            raise ValueError("Missing verified Google identity.")

        user = await get_or_create_google_user(
            db=db,
            google_info=dict(google_info),
        )

    except Exception:
        await db.rollback()
        request.session.clear()
        logger.exception("Google authentication failed.")
        raise HTTPException(
            status_code=400,
            detail="Google authentication failed.",
        )

    # Remove temporary OAuth state and create login session.
    request.session.clear()
    request.session["user_id"] = str(user.id)

    return RedirectResponse(
        url=settings.FRONTEND_URL,
        status_code=303,
    )


@router.get("/me")
async def get_me(
    user: User = Depends(get_current_user),
):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "picture": user.picture,
    }


@router.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out successfully."}
