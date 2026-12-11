from app.services.embeddings import generate_embeddings
from app.services.vector_store import store_embeddings
from app.services.pdf_processor import process_pdf
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from pathlib import Path
from uuid import uuid4

from app.database import get_db
from app.models import Document, User
from app.auth import get_current_user

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "teacher":
        raise HTTPException(
            status_code=403,
            detail="Only teachers can upload PDFs"
        )

    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must be below 10 MB"
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    safe_filename = f"{uuid4().hex}.pdf"
    file_path = UPLOAD_DIR / safe_filename

    try:
        file_path.write_bytes(content)

        document = Document(
            filename=Path(file.filename).name,
            file_path=str(file_path),
            uploaded_by=current_user.id
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return {
            "message": "PDF uploaded successfully",
            "document_id": document.id,
            "filename": document.filename
        }

    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="PDF upload failed"
        )

    finally:
        await file.close()


@router.get("/my-documents")
def get_my_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    documents = db.query(Document).filter(
        Document.uploaded_by == current_user.id
    ).all()

    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "created_at": doc.created_at
        }
        for doc in documents
    ]


@router.post("/{document_id}/process")
def process_uploaded_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "teacher":
        raise HTTPException(
            status_code=403,
            detail="Only teachers can process documents"
        )

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploaded_by == current_user.id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        # Step 1: Extract and process PDF
        result = process_pdf(document.file_path)

        chunks = result["chunks"]

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No text chunks found"
            )

        # Step 2: Generate Gemini embeddings
        embeddings = generate_embeddings(chunks)

        # Step 3: Store vectors in Pinecone
        storage_result = store_embeddings(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document.id
        )

        return {
            "message": "PDF processed and stored successfully",
            "document_id": document.id,
            "filename": document.filename,
            "total_characters": result["total_characters"],
            "total_chunks": result["total_chunks"],
            "stored_vectors": storage_result["stored_count"],
            "preview_chunks": chunks[:2]
        }

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="PDF file not found"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print("PDF processing error:", str(error))

        raise HTTPException(
            status_code=500,
            detail="PDF processing or vector storage failed"
        )


@router.get("/shared")
def get_shared_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can access shared documents"
        )

    documents = (
        db.query(Document)
        .join(User, Document.uploaded_by == User.id)
        .filter(User.role == "teacher")
        .order_by(Document.created_at.desc())
        .all()
    )

    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "created_at": doc.created_at
        }
        for doc in documents
    ]

