"""
MinIO / S3 uyumlu dosya depolama servisi.
"""

import io
import uuid
from datetime import datetime
from minio import Minio
from app.config import get_settings

settings = get_settings()


class StorageService:
    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket()

    def _ensure_bucket(self):
        """Bucket yoksa oluştur."""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except Exception:
            pass  # Docker başlamadan çağrılırsa hata vermesin

    async def upload_file(
        self,
        content: bytes,
        filename: str,
        project_id: str,
    ) -> str:
        """Dosyayı storage'a yükle, path döndür."""
        # Benzersiz dosya yolu
        ext = filename.rsplit(".", 1)[-1] if "." in filename else "bin"
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        object_name = f"{project_id}/{unique_name}"

        self.client.put_object(
            self.bucket,
            object_name,
            io.BytesIO(content),
            length=len(content),
            content_type=self._guess_content_type(ext),
        )

        return object_name

    async def download_file(self, object_name: str) -> bytes:
        """Dosyayı storage'dan indir."""
        response = self.client.get_object(self.bucket, object_name)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    async def delete_file(self, object_name: str):
        """Dosyayı storage'dan sil."""
        self.client.remove_object(self.bucket, object_name)

    def _guess_content_type(self, ext: str) -> str:
        """Dosya uzantısına göre content type tahmin et."""
        types = {
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
            "gif": "image/gif",
            "pdf": "application/pdf",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }
        return types.get(ext.lower(), "application/octet-stream")
