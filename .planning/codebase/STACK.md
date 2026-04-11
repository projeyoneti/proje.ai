# Technology Stack

**Analysis Date:** 2026-04-11

## Languages

**Primary:**
- Python — Backend API, workers, document/AI pipeline (`backend/app/`, `backend/scripts/`)
- TypeScript — Frontend SPA (`frontend/src/`)

**Secondary:**
- SQL — Migrations and schema via Alembic (`backend/alembic/`)

## Runtime

**Environment:**
- Node.js — Required for Vite dev server and frontend build (exact version not pinned in repo)
- CPython — Backend (version not pinned; no `.python-version` or `pyproject.toml`; use a version compatible with pinned packages, typically 3.10+)

**Package Manager:**
- **Frontend:** npm — Lockfile present: `frontend/package-lock.json`
- **Backend:** pip — `backend/requirements.txt` with pinned versions; no Poetry/uv lockfile

## Frameworks

**Core:**
- FastAPI `0.115.0` — HTTP API and WebSockets (`backend/app/main.py`, `backend/app/api/`)
- React `^19.2.4` — UI (`frontend/package.json`)
- React Router `^7.14.0` — Client routing
- SQLAlchemy `2.0.35` with asyncio — ORM (`backend/app/database.py`, models)
- Alembic `1.13.0` — DB migrations (`backend/alembic/`, `backend/alembic.ini`)
- Celery `5.4.0` — Background tasks (`backend/app/workers/`)

**Testing:**
- Not detected — No Vitest/Jest in `frontend/package.json`; no pytest in `backend/requirements.txt`; no `*.test.*` / `*.spec.*` files found

**Build/Dev:**
- Vite `^8.0.4` — Dev server and production bundle (`frontend/vite.config.ts`)
- `@vitejs/plugin-react` — React Fast Refresh
- TypeScript `~6.0.2` — Frontend type-checking (`frontend/tsconfig*.json`)
- uvicorn `[standard]` `0.30.0` — ASGI server for FastAPI (declared in `backend/requirements.txt`)

## Key Dependencies

**Critical:**
- `asyncpg` `0.30.0` — Async PostgreSQL driver used with SQLAlchemy URL scheme `postgresql+asyncpg://` (`backend/app/database.py`)
- `httpx` `0.27.0` — Outbound HTTP to AI provider APIs (`backend/app/ai/provider_manager.py`)
- `pydantic` / `pydantic-settings` — Settings and request/response models (`backend/app/config.py`)
- `axios` `^1.15.0` — Frontend HTTP client (`frontend/src/api/client.ts`)
- `@tanstack/react-query` `^5.97.0` — Server state on the frontend

**Infrastructure:**
- `redis` `5.2.0` — Celery broker and result backend (`backend/app/workers/celery_app.py`)
- `minio` `7.2.0` — S3-compatible object storage client (`backend/app/services/storage.py`)
- `python-jose[cryptography]` — JWT encoding/decoding (`backend/app/api/auth.py`)
- `passlib[bcrypt]` — Password hashing (`backend/app/api/auth.py`)
- `websockets` `13.0` — Dependency stack for real-time features alongside FastAPI WebSockets (`backend/app/api/agent_chat.py`)

**Document & media processing (backend):**
- `pypdf`, `pdfplumber`, `reportlab` — PDF read/write
- `openpyxl` — Excel
- `python-docx` — Word
- `opencv-python-headless`, `Pillow` — Image handling
- `cryptography` — Crypto primitives as needed by dependencies and app crypto

## Configuration

**Environment:**
- Backend loads from optional `.env` via Pydantic `BaseSettings` (`backend/app/config.py`, `class Config: env_file = ".env"`). Do not commit secrets; variable **names** include `DATABASE_URL`, `REDIS_URL`, `MINIO_*`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `QWEN_API_KEY`, `OLLAMA_URL`, `JWT_SECRET`, `APP_ENV`, `CONFIDENCE_THRESHOLD`, `MAX_UPLOAD_MB`, `ENCRYPTION_KEY`.
- Alembic URL is also set in `backend/alembic.ini` (keep in sync with deployment `DATABASE_URL`).

**Build:**
- Frontend: `frontend/vite.config.ts` — dev port `5173`, proxy `/api` → `http://localhost:8000`, WebSocket proxy for `/api/agent/ws`
- Frontend: `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`
- Frontend lint: `frontend/eslint.config.js` (flat config, TypeScript ESLint, React Hooks, React Refresh)
- Compose stack for local infra: `docker-compose.yml` — PostgreSQL 16, Redis 7, MinIO (services `db`, `redis`, `minio`)

## Platform Requirements

**Development:**
- Node.js + npm for `frontend/` (`npm run dev`, `npm run build`)
- Python 3.x with pip for `backend/` (install from `backend/requirements.txt`)
- Optional: Docker Compose for Postgres, Redis, and MinIO per `docker-compose.yml`
- For AI features: API keys or a running Ollama instance per settings in `backend/app/config.py`

**Production:**
- ASGI process (uvicorn or compatible) serving `backend/app/main.py` FastAPI app
- PostgreSQL reachable via `DATABASE_URL`
- Redis for Celery
- MinIO or S3-compatible endpoint matching `MINIO_*` settings
- Static hosting or CDN for Vite `frontend` build output (`npm run build` → `frontend/dist/`)

---

*Stack analysis: 2026-04-11*
