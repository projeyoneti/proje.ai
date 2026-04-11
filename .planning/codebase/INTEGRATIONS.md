# External Integrations

**Analysis Date:** 2026-04-11

## APIs & External Services

**AI / LLM (HTTP, via `httpx`):**
- **Anthropic (Claude)** — Chat and vision for document analysis  
  - Endpoint: `https://api.anthropic.com/v1/messages` (`backend/app/ai/provider_manager.py`, class `ClaudeProvider`)  
  - Auth: API key in settings as `ANTHROPIC_API_KEY` (`backend/app/config.py`)
- **OpenAI** — Chat and vision (`OpenAIProvider`)  
  - Endpoint: `https://api.openai.com/v1/chat/completions`  
  - Auth: `OPENAI_API_KEY`
- **Google Gemini** — Chat and vision (`GeminiProvider`)  
  - Endpoint: `https://generativelanguage.googleapis.com/v1beta/models/...`  
  - Auth: `GEMINI_API_KEY` (query parameter on requests)
- **Alibaba DashScope (Qwen VL)** — Chat/vision (`QwenProvider`)  
  - Endpoint: `https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions`  
  - Auth: `QWEN_API_KEY` (Bearer)
- **Ollama (local)** — Local LLM HTTP API, no cloud key required (`OllamaProvider`)  
  - Default base URL from `OLLAMA_URL` (`backend/app/config.py`), paths such as `{base}/api/chat` (`backend/app/ai/provider_manager.py`)
- **Mock provider** — In-process test double (`MockProvider` in `backend/app/ai/provider_manager.py`); no external network

Provider selection is factory-based: `get_provider()` and `PROVIDERS` dict in `backend/app/ai/provider_manager.py`.

## Data Storage

**Databases:**
- **PostgreSQL** — Primary application data  
  - Connection: `DATABASE_URL` (async URL using `postgresql+asyncpg` scheme) (`backend/app/config.py`, `backend/app/database.py`)  
  - Client: SQLAlchemy 2 async engine + `AsyncSession` (`backend/app/database.py`)

**File Storage:**
- **MinIO (S3-compatible)** — Uploaded project documents  
  - Config: `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `MINIO_SECURE` (`backend/app/config.py`)  
  - Client: official `minio` Python SDK (`backend/app/services/storage.py`)

**Caching:**
- **Redis** — Celery broker and result backend (not used as a general application cache layer in code reviewed)  
  - Connection: `REDIS_URL` (`backend/app/workers/celery_app.py`, `backend/app/config.py`)

## Authentication & Identity

**Auth Provider:**
- **Custom application auth** — Email/password stored in PostgreSQL; passwords hashed with bcrypt (`backend/app/api/auth.py`, `passlib`)  
- **JWT** — Bearer tokens using `python-jose`; secret and algorithm from `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRE_MINUTES` (`backend/app/config.py`, `backend/app/api/auth.py`)  
- **WebSocket auth** — Token passed as query parameter `token`, validated against same user lookup as HTTP (`backend/app/api/agent_chat.py`)

No OAuth2 social login or external IdP integration detected in the reviewed modules.

## Monitoring & Observability

**Error Tracking:**
- None detected (no Sentry/Rollbar/etc. in `backend/requirements.txt` or frontend dependencies)

**Logs:**
- Startup/shutdown `print` in FastAPI lifespan (`backend/app/main.py`)  
- SQLAlchemy `echo` enabled when `APP_ENV == "development"` (`backend/app/database.py`)

## CI/CD & Deployment

**Hosting:**
- Not specified in repository (no Dockerfile or cloud manifest found in the explored paths)

**CI Pipeline:**
- Not detected — No `.github/workflows` or similar in the repository root

## Environment Configuration

**Required env vars (names only; values supplied per environment):**
- `DATABASE_URL`, `REDIS_URL`, `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `MINIO_SECURE`
- At least one AI configuration: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `QWEN_API_KEY`, and/or `OLLAMA_URL` for local models
- `JWT_SECRET`, optionally `JWT_ALGORITHM`, `JWT_EXPIRE_MINUTES`
- `APP_ENV`, `CONFIDENCE_THRESHOLD`, `MAX_UPLOAD_MB`, `ENCRYPTION_KEY`

**Secrets location:**
- Local: `.env` file in `backend/` (loaded by Pydantic; file must not be committed). Default literals in `backend/app/config.py` are development placeholders only.

## Webhooks & Callbacks

**Incoming:**
- None dedicated to external SaaS webhooks — Application exposes REST under `/api/*` and a WebSocket at `/api/agent/ws/{project_id}` (`backend/app/main.py`, `backend/app/api/agent_chat.py`)

**Outgoing:**
- HTTP requests from the backend to AI provider endpoints only (see APIs section). No separate webhook subscription pattern detected.

---

*Integration audit: 2026-04-11*
