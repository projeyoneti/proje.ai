"""
Celery extraction task testleri.
"""

import uuid
import pytest


@pytest.mark.asyncio
async def test_process_document_task_imports():
    """Task modülü import edilebilir olmalı."""
    from app.workers.extraction_task import process_document_task, _process
    assert process_document_task is not None
    assert _process is not None


@pytest.mark.asyncio
async def test_extraction_task_uses_user_provider_settings():
    """
    extraction_task.py artık project owner'ın UserSettings'ini okuyor.
    Kodda bu satırların varlığını doğrula.
    """
    import inspect
    from app.workers.extraction_task import _process
    source = inspect.getsource(_process)
    assert "UserSettings" in source
    assert "owner_id" in source
    assert "decrypt_api_key" in source
