"""
Ortak yetkilendirme yardımcıları.
Proje sahiplik doğrulaması ve güvenlik kontrolleri için kullanılır.
"""

import uuid
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.document import Document


async def require_project_ownership(
    db: AsyncSession,
    project_id: str | uuid.UUID,
    user_id: uuid.UUID,
) -> Project:
    """Proje varsa ve kullanıcı sahibi ise döndür, yoksa 403/404 fırlat."""
    if isinstance(project_id, str):
        project_id = uuid.UUID(project_id)

    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == user_id,
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=403, detail="Bu projeye erişim yetkiniz yok")
    return project


async def require_document_ownership(
    db: AsyncSession,
    document_id: str | uuid.UUID,
    user_id: uuid.UUID,
) -> Document:
    """Belgeyi getir, ait olduğu projenin sahibi kullanıcı değilse 403 fırlat."""
    if isinstance(document_id, str):
        document_id = uuid.UUID(document_id)

    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")

    result = await db.execute(
        select(Project).where(
            Project.id == doc.project_id,
            Project.owner_id == user_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Bu belgeye erişim yetkiniz yok")
    return doc
