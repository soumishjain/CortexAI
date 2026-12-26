from fastapi import APIRouter
from src.api.routes.health import router as health_router
from src.api.routes.chat import router as chat_router
from src.api.routes.documents import router as document_router
from src.api.routes.images import router as images_router
from src.api.routes.memories import router as memory_router
from src.api.routes.conversations import router as conversations_router
from src.api.routes.auth import router as auth_router
from src.api.routes.workflows import router as workflow_router
from src.api.routes.jobs import router as jobs_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(chat_router)
api_router.include_router(document_router)
api_router.include_router(images_router)
api_router.include_router(memory_router)
api_router.include_router(conversations_router)
api_router.include_router(auth_router)
api_router.include_router(workflow_router)
api_router.include_router(jobs_router)