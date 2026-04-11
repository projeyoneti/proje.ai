"""PDF ve CSV export API."""

import io
import csv
import uuid
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from app.database import get_db
from app.api.auth import get_current_user
from app.api.authz import require_project_ownership
from app.models.user import User
from app.models.document import Document
from app.models.extracted_field import ExtractedField

router = APIRouter()


@router.get("/projects/{project_id}/csv")
async def export_csv(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Proje belge verilerini CSV olarak indir."""
    await require_project_ownership(db, project_id, user.id)

    docs_result = await db.execute(
        select(Document).where(Document.project_id == uuid.UUID(project_id))
    )
    docs = docs_result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Belge", "Tip", "Durum", "Alan", "Değer", "Güven"])

    for doc in docs:
        fields_result = await db.execute(
            select(ExtractedField).where(ExtractedField.document_id == doc.id)
        )
        fields = fields_result.scalars().all()
        if not fields:
            writer.writerow([doc.file_name, doc.document_type, doc.status, "", "", ""])
        else:
            for f in fields:
                writer.writerow([
                    doc.file_name, doc.document_type, doc.status,
                    f.field_name, f.final_value or f.raw_value, f.confidence,
                ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="proje_{project_id[:8]}.csv"'},
    )


@router.get("/projects/{project_id}/pdf-report")
async def export_pdf_report(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Proje için PDF rapor oluştur."""
    await require_project_ownership(db, project_id, user.id)

    docs_result = await db.execute(
        select(Document).where(Document.project_id == uuid.UUID(project_id))
    )
    docs = docs_result.scalars().all()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"Proje Raporu", styles["Title"]))
    story.append(Spacer(1, 12 * mm))

    # Summary table
    status_counts = {}
    for d in docs:
        status_counts[d.status] = status_counts.get(d.status, 0) + 1

    summary_data = [["Toplam Belge", str(len(docs))]]
    for status, count in status_counts.items():
        summary_data.append([status, str(count)])

    summary_table = Table(summary_data)
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 12 * mm))

    # Document detail
    story.append(Paragraph("Belge Detaylari", styles["Heading2"]))
    story.append(Spacer(1, 6 * mm))

    for doc in docs:
        story.append(Paragraph(f"<b>{doc.file_name}</b> ({doc.document_type}) — {doc.status}", styles["Normal"]))
        fields_result = await db.execute(
            select(ExtractedField).where(ExtractedField.document_id == doc.id)
        )
        fields = fields_result.scalars().all()
        if fields:
            field_data = [["Alan", "Değer", "Güven"]]
            for f in fields:
                field_data.append([
                    f.field_name,
                    str(f.final_value or f.raw_value or "")[:50],
                    f"{f.confidence:.0%}",
                ])
            ft = Table(field_data)
            ft.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]))
            story.append(ft)
        story.append(Spacer(1, 6 * mm))

    doc.build(story)
    buffer.seek(0)

    return StreamingResponse(
        io.BytesIO(buffer.getvalue()),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rapor_{project_id[:8]}.pdf"'},
    )
