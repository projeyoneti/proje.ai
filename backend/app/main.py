"""
FastAPI ana uygulama — Proje Raporlama Sistemi.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama başlatma/kapatma."""
    # Startup
    print("--- Proje Raporlama Sistemi baslatiliyor ---")
    yield
    # Shutdown
    print("--- Sistem kapatiliyor ---")


app = FastAPI(
    title="Belge İşleme & Raporlama Sistemi",
    description="AI destekli makbuz/dekont analizi, Excel raporlama ve form doldurma.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Route'ları bağla
from app.api import auth, projects, documents, agent_chat, templates, exports, settings as settings_api

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projeler"])
app.include_router(documents.router, prefix="/api/documents", tags=["Belgeler"])
app.include_router(agent_chat.router, prefix="/api/agent", tags=["AI Agent"])
app.include_router(templates.router, prefix="/api/templates", tags=["Şablonlar"])
app.include_router(exports.router, prefix="/api/exports", tags=["Dışa Aktarma"])
app.include_router(settings_api.router, prefix="/api/settings", tags=["Ayarlar"])


@app.get("/api/health")
async def health_check():
    """Sistem sağlık kontrolü."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "environment": settings.APP_ENV,
    }
