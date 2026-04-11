"""
FastAPI ana uygulama — Proje Raporlama Sistemi.
"""

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings
from app.logging_config import setup_logging, get_logger

settings = get_settings()

# Logging kurulumu
setup_logging(env=settings.APP_ENV)
logger = get_logger("app.main")

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama başlatma/kapatma."""
    logger.info("proje_raporlama_baslatiliyor", env=settings.APP_ENV)
    yield
    logger.info("sistem_kapatiliyor")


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


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Her request'e unique ID ekle — loglarda takip için."""
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Her request'i logla."""
    req_logger = get_logger("middleware")
    req_logger.info(
        "request_started",
        method=request.method,
        path=request.url.path,
        request_id=getattr(request.state, "request_id", None),
    )
    response = await call_next(request)
    req_logger.info(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        request_id=getattr(request.state, "request_id", None),
    )
    return response


# Route'ları bağla
from app.api import auth, projects, documents, agent_chat, templates, exports, settings as settings_api
from app.api import notifications, project_members, analytics, pdf_export

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projeler"])
app.include_router(documents.router, prefix="/api/documents", tags=["Belgeler"])
app.include_router(agent_chat.router, prefix="/api/agent", tags=["AI Agent"])
app.include_router(templates.router, prefix="/api/templates", tags=["Şablonlar"])
app.include_router(exports.router, prefix="/api/exports", tags=["Dışa Aktarma"])
app.include_router(settings_api.router, prefix="/api/settings", tags=["Ayarlar"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Bildirimler"])
app.include_router(project_members.router, prefix="/api/members", tags=["Proje Üyeleri"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analitik"])
app.include_router(pdf_export.router, prefix="/api/export", tags=["PDF/CSV Export"])


@app.get("/api/health")
async def health_check():
    """Sistem sağlık kontrolü."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "environment": settings.APP_ENV,
    }
