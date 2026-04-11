"""
AI Agent Chat API — WebSocket + HTTP fallback.
"""

import json
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt

from app.database import get_db, AsyncSessionLocal
from app.api.auth import get_current_user
from app.api.authz import require_project_ownership
from app.api.settings import decrypt_api_key
from app.config import get_settings
from app.models.user import User
from app.models.user_settings import UserSettings
from app.ai.agent import AgentRouter
from sqlalchemy import select

router = APIRouter()
settings = get_settings()

# Aktif agent oturumları
active_agents: dict[str, AgentRouter] = {}


async def _get_user_from_token(token: str, db: AsyncSession) -> User | None:
    """WebSocket token doğrulama."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            return None
        result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
        return result.scalar_one_or_none()
    except JWTError:
        return None


async def _get_provider_config(user_id: uuid.UUID, db: AsyncSession) -> tuple[str, dict]:
    """Kullanıcının provider tercihini ve config'ini al. Kullanıcı API key'i varsa decrypt edip ekler."""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == user_id)
    )
    user_settings = result.scalar_one_or_none()

    provider_name = user_settings.ai_provider if user_settings else "claude"

    config = {
        "claude_api_key": settings.ANTHROPIC_API_KEY,
        "openai_api_key": settings.OPENAI_API_KEY,
        "gemini_api_key": settings.GEMINI_API_KEY,
        "qwen_api_key": settings.QWEN_API_KEY,
        "ollama_url": settings.OLLAMA_URL,
    }

    # Kullanıcının kendi API key'i varsa decrypt edip provider config'ine ekle
    if user_settings and user_settings.encrypted_api_key:
        try:
            user_api_key = decrypt_api_key(user_settings.encrypted_api_key)
            key_name = f"{provider_name}_api_key"
            if key_name in config:
                config[key_name] = user_api_key
        except Exception:
            # Decrypt hatası → server env key'ine fallback
            pass

    return provider_name, config


@router.websocket("/ws/{project_id}")
async def agent_websocket(
    websocket: WebSocket,
    project_id: str,
):
    """
    Kullanıcı ile AI agent arasında gerçek zamanlı WebSocket iletişimi.
    """
    await websocket.accept()

    # Token'ı query parametresinden al
    token = websocket.query_params.get("token", "")

    async with AsyncSessionLocal() as db:
        user = await _get_user_from_token(token, db)
        if not user:
            await websocket.send_json({"type": "error", "message": "Yetkilendirme hatası"})
            await websocket.close()
            return

        # Proje sahiplik doğrulaması
        try:
            await require_project_ownership(db, project_id, user.id)
        except HTTPException:
            await websocket.send_json({"type": "error", "message": "Bu projeye erişim yetkiniz yok"})
            await websocket.close()
            return

        provider_name, config = await _get_provider_config(user.id, db)

        # Agent oluştur
        agent = AgentRouter(provider_name, config, db)
        session_key = f"{user.id}:{project_id}"
        active_agents[session_key] = agent

        try:
            while True:
                data = await websocket.receive_json()
                user_message = data.get("message", "")

                if not user_message.strip():
                    continue

                # "Düşünüyorum..." gönder
                await websocket.send_json({
                    "type": "thinking",
                    "message": "İşleniyor...",
                })

                try:
                    # Agent'a gönder
                    result = await agent.process_message(
                        user_message=user_message,
                        project_id=project_id,
                        user_id=str(user.id),
                    )
                    await websocket.send_json(result)
                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Hata oluştu: {str(e)}",
                    })

        except WebSocketDisconnect:
            if session_key in active_agents:
                del active_agents[session_key]


@router.post("/{project_id}/message")
async def agent_message(
    project_id: str,
    body: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """HTTP alternatifi — WebSocket kullanamayan istemciler için."""
    await require_project_ownership(db, project_id, user.id)
    provider_name, config = await _get_provider_config(user.id, db)

    agent = AgentRouter(provider_name, config, db)
    result = await agent.process_message(
        user_message=body.get("message", ""),
        project_id=project_id,
        user_id=str(user.id),
    )
    return result
