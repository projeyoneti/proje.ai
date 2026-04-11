"""
Ortak yetkilendirme yardımcıları.
Proje sahiplik ve üyelik doğrulaması için kullanılır.
"""

import uuid
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.document import Document
from app.models.project_member import ProjectMember, ProjectRole


async def require_project_ownership(
    db: AsyncSession,
    project_id: str | uuid.UUID,
    user_id: uuid.UUID,
    min_role: ProjectRole = ProjectRole.VIEWER,
) -> Project:
    """Proje varsa ve kullanıcı sahibi veya üyesi ise döndür."""
    if isinstance(project_id, str):
        project_id = uuid.UUID(project_id)

    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == user_id,
        )
    )
    project = result.scalar_one_or_none()
    if project:
        return project

    # Üye kontrolü
    member_result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )
    member = member_result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=403, detail="Bu projeye erişim yetkiniz yok")

    # Role hierarchy: admin > editor > viewer
    role_order = {ProjectRole.VIEWER: 0, ProjectRole.EDITOR: 1, ProjectRole.ADMIN: 2}
    if role_order.get(member.role, -1) < role_order.get(min_role, 0):
        raise HTTPException(status_code=403, detail="Bu işlem için yeterli yetkiniz yok")

    # Project objesini tekrar çek
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    return proj_result.scalar_one()


async def require_document_ownership(
    db: AsyncSession,
    document_id: str | uuid.UUID,
    user_id: uuid.UUID,
) -> Document:
    """Belgeyi getir, ait olduğu projeye erişimi yoksa 403 fırlat."""
    if isinstance(document_id, str):
        document_id = uuid.UUID(document_id)

    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")

    # Proje erişim kontrolü (sahip veya üye)
    await require_project_ownership(db, doc.project_id, user_id)
    return doc
