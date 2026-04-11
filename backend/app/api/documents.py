"""
Belge yükleme ve yönetim API.
"""

import uuid
import hashlib
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.auth import get_current_user
from app.api.authz import require_document_ownership, require_project_ownership
from app.models.user import User
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.project import Project
from app.services.storage import StorageService

router = APIRouter()


@router.post("/projects/{project_id}/upload")
async def upload_documents(
    project_id: str,
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Belge yükle → Storage'a kaydet → async işleme başlat."""
    # Proje kontrolü
    result = await db.execute(
        select(Project).where(
            Project.id == uuid.UUID(project_id),
            Project.owner_id == user.id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Proje bulunamadı")

    storage = StorageService()
    results = []

    for file in files:
        content = await file.read()

        # Duplicate check
        file_hash = hashlib.sha256(content).hexdigest()
        existing = await db.execute(
            select(Document).where(
                Document.file_hash == file_hash,
                Document.project_id == uuid.UUID(project_id),
            )
        )
        if existing.scalar_one_or_none():
            results.append({
                "file": file.filename,
                "status": "duplicate",
                "message": "Bu dosya zaten yüklü",
            })
            continue

        # Storage'a yükle
        storage_path = await storage.upload_file(
            content=content,
            filename=file.filename,
            project_id=project_id,
        )

        # DB'ye kaydet
        doc = Document(
            project_id=uuid.UUID(project_id),
            file_path=storage_path,
            file_name=file.filename,
            file_type=file.content_type or "",
            file_hash=file_hash,
            file_size=len(content),
            status="uploaded",
            uploaded_by=user.id,
        )
        db.add(doc)
        await db.commit()
        await db.refresh(doc)

        results.append({
            "file": file.filename,
            "status": "uploaded",
            "document_id": str(doc.id),
        })

    return {"uploaded": results}


@router.get("/projects/{project_id}/documents")
async def list_documents(
    project_id: str,
    status: Optional[str] = None,
    document_type: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Projedeki belgeleri listele."""
    await require_project_ownership(db, project_id, user.id)
    query = select(Document).where(Document.project_id == uuid.UUID(project_id))

    if status and status != "all":
        query = query.where(Document.status == status)
    if document_type and document_type != "all":
        query = query.where(Document.document_type == document_type)

    query = query.order_by(Document.created_at.desc())
    result = await db.execute(query)
    docs = result.scalars().all()

    return {
        "documents": [
            {
                "id": str(d.id),
                "file_name": d.file_name,
                "file_type": d.file_type,
                "file_size": d.file_size,
                "document_type": d.document_type,
                "status": d.status,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ]
    }


@router.get("/{document_id}")
async def get_document(
    document_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Belge detayı ve çıkarılan alanlar."""
    doc = await require_document_ownership(db, document_id, user.id)

    # Çıkarılan alanlar
    fields_result = await db.execute(
        select(ExtractedField).where(ExtractedField.document_id == doc.id)
    )
    fields = fields_result.scalars().all()

    return {
        "id": str(doc.id),
        "file_name": doc.file_name,
        "file_type": doc.file_type,
        "document_type": doc.document_type,
        "status": doc.status,
        "fields": [
            {
                "id": str(f.id),
                "field_name": f.field_name,
                "raw_value": f.raw_value,
                "corrected_value": f.corrected_value,
                "final_value": f.final_value,
                "confidence": f.confidence,
                "needs_review": f.needs_review,
                "is_approved": f.is_approved,
            }
            for f in fields
        ],
    }


@router.put("/fields/{field_id}")
async def update_field(
    field_id: str,
    body: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Çıkarılan bir alanı düzelt."""
    field = await db.get(ExtractedField, uuid.UUID(field_id))
    if not field:
        raise HTTPException(status_code=404, detail="Alan bulunamadı")

    # Sahiplik kontrolü: belgenin projesi kullanıcıya ait mi?
    doc_result = await db.execute(
        select(Document).join(Project).where(
            Document.id == field.document_id,
            Project.owner_id == user.id,
        )
    )
    if not doc_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Bu alana erişim yetkiniz yok")

    if "corrected_value" in body:
        field.corrected_value = body["corrected_value"]
        field.final_value = body["corrected_value"]
    if "is_approved" in body:
        field.is_approved = body["is_approved"]
        field.approved_by = user.id

    await db.commit()
    return {"status": "ok", "id": str(field.id)}


@router.get("/{document_id}/preview")
async def preview_document(
    document_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Belge önizleme — orijinal dosyayı döndür."""
    doc = await require_document_ownership(db, document_id, user.id)

    storage = StorageService()
    try:
        data = await storage.download_file(doc.file_path)
        media_type = doc.file_type or "application/octet-stream"
        return StreamingResponse(
            iter([data]),
            media_type=media_type,
            headers={"Content-Disposition": f'inline; filename="{doc.file_name}"'},
        )
    except Exception:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")


@router.post("/{document_id}/process")
async def process_document(
    document_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Belgeyi AI ile tekrar işle."""
    doc = await require_document_ownership(db, document_id, user.id)

    doc.status = "processing"
    await db.commit()

    # Burada Celery task tetiklenir (async)
    # process_document_task.delay(str(doc.id))

    return {"status": "processing", "document_id": str(doc.id)}
