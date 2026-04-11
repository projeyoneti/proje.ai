"""Proje paylaşım ve üye yönetimi API."""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.database import get_db
from app.api.auth import get_current_user
from app.api.authz import require_project_ownership
from app.models.user import User
from app.models.project_member import ProjectMember, ProjectRole
from app.models.project import Project
from app.api.notifications import create_notification
from app.models.notification import NotificationType

router = APIRouter()


class AddMemberRequest(BaseModel):
    email: str
    role: str = "viewer"


class MemberResponse(BaseModel):
    id: str
    user_id: str
    email: str
    full_name: str
    role: str


@router.get("/{project_id}/members", response_model=list[MemberResponse])
async def list_members(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Proje üyelerini listele — sadece proje sahibi ve üyeler görebilir."""
    await require_project_ownership(db, project_id, user.id)

    result = await db.execute(
        select(ProjectMember, User)
        .join(User, ProjectMember.user_id == User.id)
        .where(ProjectMember.project_id == uuid.UUID(project_id))
    )
    rows = result.all()

    return [
        MemberResponse(
            id=str(m.id),
            user_id=str(m.user_id),
            email=u.email,
            full_name=u.full_name,
            role=m.role.value,
        )
        for m, u in rows
    ]


@router.post("/{project_id}/members", status_code=201)
async def add_member(
    project_id: str,
    body: AddMemberRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Projeye üye ekle — sadece admin ekleyebilir."""
    await require_project_ownership(db, project_id, user.id)

    # Kullanıcıyı bul
    user_result = await db.execute(select(User).where(User.email == body.email))
    target_user = user_result.scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı")

    # Rol doğrulaması
    try:
        role = ProjectRole(body.role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Geçersiz rol: {body.role}")

    # Zaten üye mi?
    existing = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == uuid.UUID(project_id),
            ProjectMember.user_id == target_user.id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Kullanıcı zaten projede")

    member = ProjectMember(
        project_id=uuid.UUID(project_id),
        user_id=target_user.id,
        role=role,
    )
    db.add(member)
    await db.commit()

    # Bildirim gönder
    await create_notification(
        db, target_user.id, NotificationType.PROJECT_SHARED,
        title="Projeye eklendiniz",
        message=f"{user.full_name} sizi bir projeye {role.value} olarak ekledi.",
        related_entity_id=project_id,
    )

    return {"status": "ok", "member_id": str(member.id)}


@router.put("/{project_id}/members/{member_user_id}/role")
async def update_member_role(
    project_id: str,
    member_user_id: str,
    body: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Üye rolünü güncelle — sadece admin."""
    await require_project_ownership(db, project_id, user.id)

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == uuid.UUID(project_id),
            ProjectMember.user_id == uuid.UUID(member_user_id),
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Üye bulunamadı")

    try:
        member.role = ProjectRole(body["role"])
    except (KeyError, ValueError):
        raise HTTPException(status_code=400, detail="Geçersiz rol")

    await db.commit()
    return {"status": "ok", "role": member.role.value}


@router.delete("/{project_id}/members/{member_user_id}")
async def remove_member(
    project_id: str,
    member_user_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Üyeyi projeden çıkar — sadece admin."""
    await require_project_ownership(db, project_id, user.id)

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == uuid.UUID(project_id),
            ProjectMember.user_id == uuid.UUID(member_user_id),
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Üye bulunamadı")

    await db.delete(member)
    await db.commit()
    return {"status": "ok"}
