
import hashlib
import uuid

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import Document, Job
from backend.settings import UPLOAD_DIR, MAX_FILE_SIZE


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

# Desteklenen dosya türleri ve gerçek imza bilgileri
ALLOWED_TYPES = {
    ".pdf": (b"%PDF-", "application/pdf"),
    ".png": (b"\x89PNG\r\n\x1a\n", "image/png"),
    ".jpg": (b"\xff\xd8\xff", "image/jpeg"),
    ".jpeg": (b"\xff\xd8\xff", "image/jpeg"),
}


@router.post("/")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Dosya adı bulunamadı."
        )

    original_name = Path(file.filename).name
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Yalnızca PDF, PNG ve JPG dosyaları desteklenmektedir."
        )

    expected_signature, mime_type = ALLOWED_TYPES[extension]

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    file_size = 0
    sha256 = hashlib.sha256()
    first_chunk = b""

    try:
        with file_path.open("wb") as destination:

            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                if not first_chunk:
                    first_chunk = chunk[:16]

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Dosya boyutu 20 MB sınırını aşıyor."
                    )

                sha256.update(chunk)
                destination.write(chunk)

        if not first_chunk.startswith(expected_signature):
            raise HTTPException(
                status_code=400,
                detail="Dosyanın içeriği uzantısıyla uyuşmuyor."
            )

        document = Document(
            filename=original_name,
            stored_filename=stored_filename,
            file_path=str(file_path),
            mime_type=mime_type,
            file_size=file_size,
            sha256=sha256.hexdigest(),
            status="queued",
            signature_status="pending"
        )

        db.add(document)
        db.flush()

        job = Job(
            document_id=document.id,
            status="queued",
            stage="waiting"
        )

        db.add(job)
        db.commit()
        db.refresh(document)

        return {
            "message": "Belge başarıyla yüklendi.",
            "document_id": document.id,
            "filename": document.filename,
            "status": document.status,
            "file_size": document.file_size,
            "sha256": document.sha256,
            "job_status": job.status
        }

    except HTTPException:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise

    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Belge kaydedilirken bir hata oluştu."
        )

    finally:
        await file.close()


@router.get("/")
def list_documents(db: Session = Depends(get_db)):
    documents = (
        db.query(Document)
        .order_by(Document.created_at.desc())
        .all()
    )

    return [
        {
            "id": document.id,
            "filename": document.filename,
            "mime_type": document.mime_type,
            "file_size": document.file_size,
            "status": document.status,
            "signature_status": document.signature_status,
            "created_at": document.created_at,
        }
        for document in documents
    ]


@router.get("/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    document = (
        db.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Belge bulunamadı."
        )

    return {
        "id": document.id,
        "filename": document.filename,
        "mime_type": document.mime_type,
        "file_size": document.file_size,
        "sha256": document.sha256,
        "status": document.status,
        "signature_status": document.signature_status,
        "created_at": document.created_at,
        "jobs": [
            {
                "id": job.id,
                "status": job.status,
                "stage": job.stage,
                "error_message": job.error_message,
                "created_at": job.created_at
            }
            for job in document.jobs
        ]
    }

@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    document = (
        db.query(Document)
        .filter(Document.id == document_id)
        .first()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Belge bulunamadı."
        )

    file_path = Path(document.file_path)

    try:
        db.delete(document)
        db.commit()

        # Yalnızca uploads klasöründeki dosyayı sil.
        if file_path.resolve().parent == UPLOAD_DIR.resolve():
            file_path.unlink(missing_ok=True)

        return {
            "message": "Belge başarıyla silindi.",
            "document_id": document_id
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Belge silinirken bir hata oluştu."
        )
