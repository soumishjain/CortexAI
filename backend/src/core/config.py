
import os
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)


class Settings:
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    CONTEXT_TOKEN_BUDGET: int = int(
    os.getenv("CONTEXT_TOKEN_BUDGET", "12000")
    )

    CONTEXT_SAFETY_MARGIN: int = int(
        os.getenv("CONTEXT_SAFETY_MARGIN", "1000")
    )

    MAX_OUTPUT_TOKENS: int = int(
        os.getenv("MAX_OUTPUT_TOKENS", "2048")
    )

    GITHUB_MCP_TOKEN: str = os.getenv(
        "GITHUB_MCP_TOKEN", ""
    )

    REDIS_URL = os.getenv(
        "REDIS_URL", "redis://localhost:6379/0"
    )

    CELERY_BROKER_URL = os.getenv(
        "CELERY_BROKER_URL", "redis://localhost:6379/1"
    )

    CELERY_RESULT_BACKEND = os.getenv(
        "CELERY_RESULT_BACKEND", "redis://localhost:6379/2" 
    )


    GITHUB_MCP_ENABLED: bool = (
        os.getenv("GITHUB_MCP_ENABLED", "false").lower()
        == "true"
    )

    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI = os.getenv(
        "GOOGLE_REDIRECT_URI",
        "http://localhost:8000/auth/google/callback",
    )
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    SESSION_SECRET = os.getenv("SESSION_SECRET", "")


settings = Settings()