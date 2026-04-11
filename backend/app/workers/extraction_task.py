"""
Async belge işleme Celery task'ı.
"""

import asyncio
import uuid
from app.workers.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3)
def process_document_task(self, document_id: str):
    """
    Belgeyi AI ile işle:
    1. Storage'dan dosyayı indir
    2. Vision AI'a gönder
    3. Çıkarılan alanları DB'ye kaydet
    4. Belge durumunu güncelle
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_process(document_id))
        return result
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


async def _process(document_id: str):
    """Async belge işleme."""
    from app.database import AsyncSessionLocal
    from app.models.document import Document
    from app.models.extracted_field import ExtractedField
    from app.models.user_settings import UserSettings
    from app.services.storage import StorageService
    from app.services.extraction import vision_extractor
    from app.ai.provider_manager import get_provider
    from app.config import get_settings
    from sqlalchemy import select

    settings = get_settings()

    async with AsyncSessionLocal() as db:
        # Belgeyi çek
        doc = await db.get(Document, uuid.UUID(document_id))
        if not doc:
            return {"error": "Belge bulunamadı"}

        doc.status = "processing"
        await db.commit()

        try:
            # Dosyayı indir
            storage = StorageService()
            file_content = await storage.download_file(doc.file_path)

            # Provider config (varsayılan kullan)
            config = {
                "claude_api_key": settings.ANTHROPIC_API_KEY,
                "openai_api_key": settings.OPENAI_API_KEY,
                "gemini_api_key": settings.GEMINI_API_KEY,
            }

            # İlk mevcut provider'ı kullan
            provider_name = "claude"
            if settings.OPENAI_API_KEY and not settings.ANTHROPIC_API_KEY:
                provider_name = "openai"
            elif settings.GEMINI_API_KEY and not settings.ANTHROPIC_API_KEY:
                provider_name = "gemini"

            provider = get_provider(provider_name, config)

            # Belge tipini tahmin et
            doc_type = doc.document_type
            if doc_type == "unknown":
                # Basit tahmin — ileride AI ile sınıflandırma yapılabilir
                doc_type = "makbuz"
                doc.document_type = doc_type

            # Vision AI ile çıkarım
            fields = await vision_extractor.extract(
                file_path=doc.file_path,
                file_content=file_content,
                document_type=doc_type,
                provider=provider,
            )

            # Mevcut alanları sil (tekrar işleme)
            from sqlalchemy import delete
            await db.execute(
                delete(ExtractedField).where(ExtractedField.document_id == doc.id)
            )

            # Yeni alanları kaydet
            confidence_threshold = settings.CONFIDENCE_THRESHOLD
            for field in fields:
                ef = ExtractedField(
                    document_id=doc.id,
                    field_name=field.get("field_name", "unknown"),
                    raw_value=field.get("value"),
                    final_value=field.get("value"),
                    confidence=field.get("confidence", 0.0),
                    needs_review=field.get("confidence", 0.0) < confidence_threshold,
                )
                db.add(ef)

            doc.status = "extracted"
            await db.commit()

            return {
                "document_id": document_id,
                "fields_extracted": len(fields),
                "status": "extracted",
            }

        except Exception as e:
            doc.status = "uploaded"  # Hata durumunda geri al
            doc.error_message = str(e)
            await db.commit()
            raise
