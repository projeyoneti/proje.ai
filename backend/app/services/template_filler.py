"""
Şablon doldurma servisi — DOCX ve PDF.
"""

import io
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.template import Template
from app.models.document import Document
from app.models.extracted_field import ExtractedField


class TemplateFiller:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def fill(self, template_id: str, project_id: str) -> bytes:
        """Şablonu proje verileriyle doldur."""
        template = await self.db.get(Template, uuid.UUID(template_id))
        if not template:
            raise ValueError(f"Şablon bulunamadı: {template_id}")

        # Proje verilerini topla
        data = await self._collect_project_data(project_id)

        if template.file_type == "docx":
            return await self._fill_docx(template, data)
        elif template.file_type == "pdf":
            return await self._fill_pdf(template, data)
        else:
            raise ValueError(f"Desteklenmeyen şablon tipi: {template.file_type}")

    async def _collect_project_data(self, project_id: str) -> dict:
        """Proje verilerini placeholder'lar için topla."""
        pid = uuid.UUID(project_id)

        # Tüm onaylı alanları çek
        result = await self.db.execute(
            select(ExtractedField).join(Document).where(
                Document.project_id == pid,
                ExtractedField.is_approved == True,
            )
        )
        fields = result.scalars().all()

        # Toplam tutar hesapla
        total = 0.0
        beneficiaries = []
        for f in fields:
            if f.field_name == "tutar" and f.final_value:
                try:
                    total += float(str(f.final_value).replace(",", ".").replace(" ", ""))
                except ValueError:
                    pass
            if f.field_name == "ad" and f.final_value:
                beneficiaries.append(f.final_value)

        return {
            "{{TOPLAM_TUTAR}}": f"{total:,.2f}",
            "{{BELGE_SAYISI}}": str(len(set(f.document_id for f in fields))),
            "{{YARARLANICI_SAYISI}}": str(len(set(beneficiaries))),
            "{{TARIH}}": __import__("datetime").datetime.now().strftime("%d.%m.%Y"),
        }

    async def _fill_docx(self, template: Template, data: dict) -> bytes:
        """DOCX şablonunu doldur."""
        try:
            from docx import Document as DocxDocument
            from app.services.storage import StorageService

            storage = StorageService()
            template_bytes = await storage.download_file(template.file_path)

            doc = DocxDocument(io.BytesIO(template_bytes))

            # Her paragrafta placeholder'ları değiştir
            for paragraph in doc.paragraphs:
                for key, value in data.items():
                    if key in paragraph.text:
                        for run in paragraph.runs:
                            run.text = run.text.replace(key, value)

            # Tablolarda da değiştir
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for key, value in data.items():
                            if key in cell.text:
                                for paragraph in cell.paragraphs:
                                    for run in paragraph.runs:
                                        run.text = run.text.replace(key, value)

            buffer = io.BytesIO()
            doc.save(buffer)
            buffer.seek(0)
            return buffer.read()
        except ImportError:
            raise ValueError("python-docx kütüphanesi yüklü değil")

    async def _fill_pdf(self, template: Template, data: dict) -> bytes:
        """PDF form doldurma (basit metin yerleştirme)."""
        # Basit PDF oluşturma — gerçek projede PyPDF2 ile form fields doldurulur
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        c.setFont("Helvetica", 12)

        y = 750
        for key, value in data.items():
            label = key.replace("{{", "").replace("}}", "").replace("_", " ")
            c.drawString(72, y, f"{label}: {value}")
            y -= 25

        c.save()
        buffer.seek(0)
        return buffer.read()
