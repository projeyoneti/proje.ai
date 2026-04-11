"""Analytics ve Dashboard API."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.project import Project
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.audit_log import AuditLog

router = APIRouter()


@router.get("/dashboard")
async def get_dashboard(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Kullanıcı dashboard özeti."""
    # Proje sayısı
    proj_count = await db.execute(
        select(func.count(Project.id)).where(Project.owner_id == user.id)
    )

    # Toplam belge sayısı
    doc_count = await db.execute(
        select(func.count(Document.id))
        .join(Project)
        .where(Project.owner_id == user.id)
    )

    # Duruma göre belgeler
    status_counts = await db.execute(
        select(Document.status, func.count(Document.id))
        .join(Project)
        .where(Project.owner_id == user.id)
        .group_by(Document.status)
    )
    by_status = {row[0]: row[1] for row in status_counts.all()}

    # Son aktiviteler (audit log)
    audit_result = await db.execute(
        select(AuditLog)
        .where(AuditLog.user_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
    )
    recent_activity = [
        {
            "action": a.action,
            "entity_type": a.entity_type,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in audit_result.scalars().all()
    ]

    # İşlem bekleyen belgeler
    pending = await db.execute(
        select(func.count(Document.id))
        .join(Project)
        .where(
            Project.owner_id == user.id,
            Document.status.in_(["processing", "uploaded"]),
        )
    )

    return {
        "total_projects": proj_count.scalar() or 0,
        "total_documents": doc_count.scalar() or 0,
        "documents_by_status": by_status,
        "pending_documents": pending.scalar() or 0,
        "error_count": by_status.get("error", 0),
        "recent_activity": recent_activity,
    }


@router.get("/ai-usage")
async def get_ai_usage(
    days: int = Query(30, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI kullanım istatistikleri."""
    # Audit log'dan field update sayıları
    field_updates = await db.execute(
        select(func.count(AuditLog.id))
        .where(
            AuditLog.user_id == user.id,
            AuditLog.action == "field_updated",
        )
    )

    # Belge tiplerine göre dağılım
    doc_types = await db.execute(
        select(Document.document_type, func.count(Document.id))
        .join(Project)
        .where(Project.owner_id == user.id)
        .group_by(Document.document_type)
    )

    # Onay oranı
    total_docs = await db.execute(
        select(func.count(Document.id))
        .join(Project)
        .where(Project.owner_id == user.id)
    )
    approved_docs = await db.execute(
        select(func.count(Document.id))
        .join(Project)
        .where(Project.owner_id == user.id, Document.status == "approved")
    )

    t = total_docs.scalar() or 0
    a = approved_docs.scalar() or 0

    return {
        "total_field_updates": field_updates.scalar() or 0,
        "documents_by_type": {row[0]: row[1] for row in doc_types.all() if row[0]},
        "approval_rate": round(a / t * 100, 1) if t > 0 else 0,
        "total_documents": t,
        "approved_documents": a,
    }


@router.get("/search")
async def search(
    q: str = Query(..., min_length=1, max_length=200),
    scope: str = Query("all", regex="^(all|projects|documents|fields)$"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Proje, belge ve alanlarda arama."""
    results: dict = {"projects": [], "documents": [], "fields": []}

    if scope in ("all", "projects"):
        proj_result = await db.execute(
            select(Project)
            .where(
                Project.owner_id == user.id,
                Project.name.ilike(f"%{q}%"),
            )
            .limit(20)
        )
        results["projects"] = [
            {"id": str(p.id), "name": p.name, "type": "project"}
            for p in proj_result.scalars().all()
        ]

    if scope in ("all", "documents"):
        doc_result = await db.execute(
            select(Document)
            .join(Project)
            .where(
                Project.owner_id == user.id,
                Document.file_name.ilike(f"%{q}%"),
            )
            .limit(20)
        )
        results["documents"] = [
            {"id": str(d.id), "name": d.file_name, "status": d.status, "type": "document"}
            for d in doc_result.scalars().all()
        ]

    if scope in ("all", "fields"):
        field_result = await db.execute(
            select(ExtractedField, Document.file_name)
            .join(Document)
            .join(Project)
            .where(
                Project.owner_id == user.id,
                ExtractedField.field_name.ilike(f"%{q}%"),
            )
            .limit(20)
        )
        results["fields"] = [
            {"field_name": f[0].field_name, "value": f[0].raw_value, "document": f[1], "type": "field"}
            for f in field_result.all()
        ]

    return results
