"""
AI Provider ayarları API.
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from cryptography.fernet import Fernet
import base64

from app.database import get_db
from app.api.auth import get_current_user
from app.config import get_settings
from app.models.user import User
from app.models.user_settings import UserSettings

router = APIRouter()
settings = get_settings()


def _get_fernet():
    """AES şifreleme için Fernet nesnesi."""
    key = base64.urlsafe_b64encode(settings.ENCRYPTION_KEY.encode()[:32].ljust(32, b'\0'))
    return Fernet(key)


def decrypt_api_key(encrypted_key: str) -> str:
    """Şifreli API key'i çöz."""
    fernet = _get_fernet()
    return fernet.decrypt(encrypted_key.encode()).decode()


@router.get("/ai-providers")
async def list_providers():
    """Kullanılabilir AI provider listesi."""
    return {
        "providers": [
            {
                "id": "claude",
                "name": "Anthropic Claude",
                "models": ["claude-sonnet-4-20250514"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "openai",
                "name": "OpenAI",
                "models": ["gpt-4o", "gpt-4o-mini"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "gemini",
                "name": "Google Gemini",
                "models": ["gemini-2.5-pro", "gemini-2.5-flash"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "qwen",
                "name": "Alibaba Qwen",
                "models": ["qwen-vl-max"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "mock",
                "name": "Mock AI (Test)",
                "models": ["mock-1.0"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "ollama",
                "name": "Ollama (Lokal)",
                "models": ["llava", "mistral"],
                "supports_vision": True,
                "supports_tools": False,
            },
        ]
    }


@router.get("/ai-provider")
async def get_current_provider(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Kullanıcının mevcut provider tercihini getir."""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == user.id)
    )
    user_settings = result.scalar_one_or_none()

    return {
        "provider": user_settings.ai_provider if user_settings else "claude",
        "model": user_settings.ai_model if user_settings else None,
        "has_api_key": bool(user_settings and user_settings.encrypted_api_key),
    }


@router.put("/ai-provider")
async def set_provider(
    body: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Kullanıcının AI provider tercihini kaydet."""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == user.id)
    )
    user_settings = result.scalar_one_or_none()

    if not user_settings:
        user_settings = UserSettings(user_id=user.id)
        db.add(user_settings)

    user_settings.ai_provider = body.get("provider", "claude")
    user_settings.ai_model = body.get("model")

    # API key şifreli sakla
    api_key = body.get("api_key")
    if api_key:
        fernet = _get_fernet()
        user_settings.encrypted_api_key = fernet.encrypt(api_key.encode()).decode()

    await db.commit()
    return {"status": "ok", "provider": user_settings.ai_provider}
