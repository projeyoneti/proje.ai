"""
Celery uygulama konfigürasyonu.
"""

from celery import Celery
from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "project_reporter",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Istanbul",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# Task modüllerini otomatik keşfet
celery_app.autodiscover_tasks(["app.workers"])
