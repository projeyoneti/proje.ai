"""
Dışa aktarma paketleme servisi — ZIP.
"""

import io
import uuid
import zipfile
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.document import Document
from app.services.excel_generator import ExcelGenerator
from app.services.storage import StorageService


class ExportPackager:
    def __init__(self, project_id: str, db: AsyncSession):
        self.project_id = uuid.UUID(project_id) if isinstance(project_id, str) else project_id
        self.db = db

    async def create_package(self, include_originals: bool = True) -> bytes:
        """Projenin tüm çıktılarını ZIP olarak paketle."""
        buffer = io.BytesIO()

        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. Excel raporu
            try:
                generator = ExcelGenerator(str(self.project_id), self.db)
                excel_bytes = await generator.generate()
                zf.writestr("rapor.xlsx", excel_bytes)
            except Exception as e:
                zf.writestr("rapor_hata.txt", f"Excel oluşturulamadı: {str(e)}")

            # 2. Orijinal belgeler
            if include_originals:
                result = await self.db.execute(
                    select(Document).where(Document.project_id == self.project_id)
                )
                documents = result.scalars().all()
                storage = StorageService()

                for doc in documents:
                    try:
                        file_bytes = await storage.download_file(doc.file_path)
                        zf.writestr(f"belgeler/{doc.file_name}", file_bytes)
                    except Exception:
                        pass  # Dosya bulunamazsa atla

            # 3. Bilgi dosyası
            project = await self.db.get(Project, self.project_id)
            info = f"""Proje Rapor Paketi
==================
Proje: {project.name if project else 'Bilinmiyor'}
Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')}
"""
            zf.writestr("bilgi.txt", info)

        buffer.seek(0)
        return buffer.read()
