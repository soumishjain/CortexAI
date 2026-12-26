from fastapi import FastAPI, HTTPException
from src.core.config import settings
from src.api.router import api_router
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from src.core.config import settings
from contextlib import asynccontextmanager

from src.agents.checkpoint import checkpoint_lifespan
from src.agents.workflow import build_workflow_graph

if not settings.GOOGLE_API_KEY:
    raise ValueError("Google API key is not set. Please set the GOOGLE_API_KEY environment variable.")

if not settings.GEMINI_MODEL:
    raise ValueError("Gemini model is not set. Please set the GEMINI_MODEL environment variable.")

if not settings.SESSION_SECRET:
    raise RuntimeError("SESSION_SECRET is missing.")

@asynccontextmanager
async def lifespan(app: FastAPI):

    async with checkpoint_lifespan() as checkpointer:

        app.state.workflow_graph = build_workflow_graph(
            checkpointer
        )

        print("Persistent workflow graph initialized.")

        yield


app = FastAPI(
    title="CortexAI API",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET,
    session_cookie="cortexai_session",
    max_age=60 * 60 * 24 * 7,
    same_site="lax",
    https_only=False,  # Local HTTP development only
)

app.include_router(api_router)