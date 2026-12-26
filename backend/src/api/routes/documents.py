
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4
from uuid import UUID
from sqlalchemy import select
from src.db.models import User
from src.services.auth_service import get_current_user

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.rag.ingestion import ingest_pdf
from src.db.models import Document
from src.db.session import get_db
from src.agents.rag.vector_store import delete_document_vectors

router = APIRouter(prefix="/documents", tags=["Documents"])

MAX_FILE_SIZE = 20 * 1024 * 1024

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported.",
        )

    temp_path = None
    document = None

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty.",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="PDF exceeds the 20 MB size limit.",
            )

        with NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        # Create a stable document ID before indexing.
        document = Document(
            id=uuid4(),
            user_id=current_user.id,
            filename=Path(file.filename).name,
            status="uploaded",
            chunks_indexed=0,
        )

        db.add(document)
        await db.commit()
        await db.refresh(document)

        result = await ingest_pdf(
            file_path=temp_path,
            db=db,
            document_id=document.id,
        )

        return result

    except HTTPException:
        raise

    except (ValueError, FileNotFoundError) as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        await db.rollback()
        print(f"Document ingestion error: {type(exc).__name__}")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process the PDF.",
        ) from exc

    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()

        await file.close()


@router.get("/")
async def list_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document)
        .where(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
    )

    documents = result.scalars().all()

    return {
        "total": len(documents),
        "documents": [
            {
                "id": str(document.id),
                "filename": document.filename,
                "status": document.status,
                "chunks_indexed": document.chunks_indexed,
                "created_at": document.created_at,
            }
            for document in documents
        ],
    }

@router.get("/{document_id}")
async def get_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )

    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return {
        "id": str(document.id),
        "filename": document.filename,
        "status": document.status,
        "chunks_indexed": document.chunks_indexed,
        "created_at": document.created_at,
    }

@router.delete("/{document_id}")
async def delete_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:
        # Remove indexed chunks from Chroma.
        delete_document_vectors(document_id)

        # Remove document record from PostgreSQL.
        await db.delete(document)
        await db.commit()

        return {
            "message": "Document deleted successfully.",
            "document_id": str(document_id),
        }

    except Exception as exc:
        await db.rollback()
        print(f"Document deletion error: {type(exc).__name__}")

        raise HTTPException(
            status_code=500,
            detail="Failed to delete document.",
        ) from exc

