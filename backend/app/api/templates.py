"""
Form şablonları API.
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.template import Template
from app.services.storage import StorageService

router = APIRouter()


@router.get("")
async def list_templates(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Şablon listesi — kullanıcının kendi şablonları + global şablonlar."""
    result = await db.execute(
        select(Template).where(
            (Template.created_by == user.id) | (Template.created_by.is_(None))
        ).order_by(Template.created_at.desc())
    )
    templates = result.scalars().all()

    return {
        "templates": [
            {
                "id": str(t.id),
                "name": t.name,
                "description": t.description,
                "file_type": t.file_type,
                "placeholders": t.placeholders,
                "created_at": t.created_at.isoformat(),
            }
            for t in templates
        ]
    }


@router.post("", status_code=201)
async def upload_template(
    name: str,
    description: str = "",
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Yeni şablon yükle."""
    content = await file.read()
    storage = StorageService()
    storage_path = await storage.upload_file(
        content=content,
        filename=file.filename,
        project_id="templates",
    )

    # Dosya tipini belirle
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "unknown"

    template = Template(
        name=name,
        description=description,
        file_path=storage_path,
        file_type=ext,
        created_by=user.id,
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    return {
        "id": str(template.id),
        "name": template.name,
        "file_type": template.file_type,
    }


@router.delete("/{template_id}")
async def delete_template(
    template_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Şablonu sil — sadece sahibi silebilir."""
    template = await db.get(Template, uuid.UUID(template_id))
    if not template:
        raise HTTPException(status_code=404, detail="Şablon bulunamadı")
    if template.created_by != user.id:
        raise HTTPException(status_code=403, detail="Bu şablonu silme yetkiniz yok")

    await db.delete(template)
    await db.commit()
    return {"status": "deleted"}
