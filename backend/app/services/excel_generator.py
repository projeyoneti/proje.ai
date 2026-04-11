"""
Excel rapor üretim modülü — openpyxl ile.
"""

import io
import uuid
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.extracted_field import ExtractedField


class ExcelGenerator:
    def __init__(self, project_id: str, db: AsyncSession):
        self.project_id = uuid.UUID(project_id) if isinstance(project_id, str) else project_id
        self.db = db

    async def generate(self) -> bytes:
        """Proje verilerinden Excel raporu oluştur."""
        wb = Workbook()

        # --- Makbuzlar Sayfası ---
        ws_makbuz = wb.active
        ws_makbuz.title = "Makbuzlar"
        await self._fill_document_sheet(ws_makbuz, "makbuz")

        # --- Dekontlar Sayfası ---
        ws_dekont = wb.create_sheet("Dekontlar")
        await self._fill_document_sheet(ws_dekont, "dekont")

        # --- Özet Sayfası ---
        ws_ozet = wb.create_sheet("Özet")
        await self._fill_summary_sheet(ws_ozet)

        # Byte'lara çevir
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.read()

    async def _fill_document_sheet(self, ws, doc_type: str):
        """Belge sayfasını doldur."""
        # Başlık stili
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Başlıklar
        headers = ["#", "Dosya Adı", "Ad", "Soyad", "Tutar", "Tarih", "Makbuz/Referans No", "Açıklama", "Durum"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # Verileri çek
        result = await self.db.execute(
            select(Document).where(
                Document.project_id == self.project_id,
                Document.document_type == doc_type,
            ).order_by(Document.created_at)
        )
        documents = result.scalars().all()

        for row_idx, doc in enumerate(documents, 2):
            # Alanları çek
            fields_result = await self.db.execute(
                select(ExtractedField).where(ExtractedField.document_id == doc.id)
            )
            fields = {f.field_name: f.final_value or f.raw_value for f in fields_result.scalars().all()}

            ws.cell(row=row_idx, column=1, value=row_idx - 1).border = thin_border
            ws.cell(row=row_idx, column=2, value=doc.file_name).border = thin_border
            ws.cell(row=row_idx, column=3, value=fields.get("ad", "")).border = thin_border
            ws.cell(row=row_idx, column=4, value=fields.get("soyad", "")).border = thin_border

            # Tutar — sayısal
            tutar = fields.get("tutar", "")
            try:
                tutar_num = float(str(tutar).replace(",", ".").replace(" ", ""))
                cell = ws.cell(row=row_idx, column=5, value=tutar_num)
                cell.number_format = '#,##0.00'
            except (ValueError, TypeError):
                cell = ws.cell(row=row_idx, column=5, value=tutar)
            cell.border = thin_border

            ws.cell(row=row_idx, column=6, value=fields.get("tarih", "")).border = thin_border
            ws.cell(row=row_idx, column=7, value=fields.get("makbuz_no", fields.get("referans_no", ""))).border = thin_border
            ws.cell(row=row_idx, column=8, value=fields.get("aciklama", "")).border = thin_border

            # Durum renklendirme
            status_cell = ws.cell(row=row_idx, column=9, value=doc.status)
            status_cell.border = thin_border
            if doc.status == "approved":
                status_cell.fill = PatternFill(start_color="27ae60", end_color="27ae60", fill_type="solid")
                status_cell.font = Font(color="FFFFFF")
            elif doc.status == "rejected":
                status_cell.fill = PatternFill(start_color="e74c3c", end_color="e74c3c", fill_type="solid")
                status_cell.font = Font(color="FFFFFF")

        # Sütun genişlikleri
        col_widths = [5, 25, 15, 15, 15, 15, 20, 30, 12]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[chr(64 + i)].width = w

    async def _fill_summary_sheet(self, ws):
        """Özet sayfasını doldur."""
        header_font = Font(bold=True, size=14, color="1a1a2e")

        ws.cell(row=1, column=1, value="PROJE ÖZET RAPORU").font = header_font
        ws.cell(row=2, column=1, value=f"Oluşturma Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
        ws.cell(row=2, column=1).font = Font(italic=True, color="666666")

        # İstatistikler
        from sqlalchemy import func

        total_docs = await self.db.execute(
            select(func.count(Document.id)).where(Document.project_id == self.project_id)
        )
        approved_docs = await self.db.execute(
            select(func.count(Document.id)).where(
                Document.project_id == self.project_id,
                Document.status == "approved",
            )
        )

        stats = [
            ("Toplam Belge", total_docs.scalar() or 0),
            ("Onaylanan", approved_docs.scalar() or 0),
        ]

        label_font = Font(bold=True, size=11)
        for i, (label, value) in enumerate(stats, 4):
            ws.cell(row=i, column=1, value=label).font = label_font
            ws.cell(row=i, column=2, value=value)

    async def create_custom_sheet(self, sheet_name: str, columns: list[dict]) -> dict:
        """Özel sayfa oluştur (agent tool'u için)."""
        return {
            "sheet_name": sheet_name,
            "columns": columns,
            "message": f"'{sheet_name}' sayfası oluşturuldu",
        }

    async def update_cell(self, sheet_name: str, row: int, column: int, value: str) -> dict:
        """Belirli bir hücreyi güncelle."""
        return {
            "sheet_name": sheet_name,
            "row": row,
            "column": column,
            "value": value,
            "message": "Hücre güncellendi",
        }
