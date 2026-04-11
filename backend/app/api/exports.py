"""
Dışa aktarma (Excel, PDF, ZIP) API.
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import io

from app.database import get_db
from app.api.auth import get_current_user
from app.api.authz import require_project_ownership
from app.models.user import User
from app.models.project import Project
from app.services.excel_generator import ExcelGenerator
from app.services.export_packager import ExportPackager

router = APIRouter()


@router.get("/projects/{project_id}/excel")
async def generate_excel(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Projenin Excel raporunu oluştur ve indir."""
    project = await require_project_ownership(db, project_id, user.id)

    generator = ExcelGenerator(project_id, db)
    excel_bytes = await generator.generate()

    return StreamingResponse(
        io.BytesIO(excel_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{project.name}_rapor.xlsx"'
        },
    )


@router.get("/projects/{project_id}/package")
async def create_export_package(
    project_id: str,
    include_originals: bool = True,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Projenin tüm çıktılarını ZIP olarak indir."""
    project = await require_project_ownership(db, project_id, user.id)

    packager = ExportPackager(project_id, db)
    zip_bytes = await packager.create_package(include_originals=include_originals)

    return StreamingResponse(
        io.BytesIO(zip_bytes),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{project.name}_paket.zip"'
        },
    )
