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
    from app.models.project import Project
    from app.models.user_settings import UserSettings
    from app.services.storage import StorageService
    from app.services.extraction import vision_extractor
    from app.ai.provider_manager import get_provider
    from app.config import get_settings
    from app.api.settings import decrypt_api_key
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

            # Proje sahibinin ayarlarını al
            project_result = await db.execute(
                select(Project).where(Project.id == doc.project_id)
            )
            project = project_result.scalar_one_or_none()
            if not project:
                raise ValueError(f"Proje bulunamadı: {doc.project_id}")

            user_settings_result = await db.execute(
                select(UserSettings).where(UserSettings.user_id == project.owner_id)
            )
            user_settings = user_settings_result.scalar_one_or_none()

            provider_name = user_settings.ai_provider if user_settings else "claude"

            config = {
                "claude_api_key": settings.ANTHROPIC_API_KEY,
                "openai_api_key": settings.OPENAI_API_KEY,
                "gemini_api_key": settings.GEMINI_API_KEY,
                "qwen_api_key": settings.QWEN_API_KEY,
                "ollama_url": settings.OLLAMA_URL,
            }

            # Kullanıcının kendi API key'i varsa decrypt edip ekle
            if user_settings and user_settings.encrypted_api_key:
                try:
                    user_api_key = decrypt_api_key(user_settings.encrypted_api_key)
                    key_name = f"{provider_name}_api_key"
                    if key_name in config:
                        config[key_name] = user_api_key
                except Exception:
                    pass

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
