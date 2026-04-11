# Architecture

**Analysis Date:** 2026-04-11

## Pattern Overview

**Overall:** Monorepo with a **FastAPI** JSON/WebSocket backend and a **React (Vite) SPA** frontend. The backend follows a **layered** style: HTTP routers → domain/services → SQLAlchemy models → PostgreSQL, with **async** I/O for the API and **Celery** workers for long-running document processing. AI capabilities use a **pluggable provider** layer plus an **agent router** that invokes registered tools.

**Key Characteristics:**
- **API-first backend** with versioned REST prefixes under `/api/*` and a health check at `/api/health` (`backend/app/main.py`).
- **JWT bearer authentication** for HTTP; WebSocket auth uses the same JWT passed as a query parameter (`backend/app/api/auth.py`, `backend/app/api/agent_chat.py`).
- **Background jobs** decouple upload from vision extraction via Redis-backed Celery (`backend/app/workers/celery_app.py`, `backend/app/workers/extraction_task.py`).
- **Object storage** for uploaded files (MinIO S3-compatible client in `backend/app/services/storage.py`), with metadata and extracted fields in PostgreSQL.

## Layers

**Presentation (HTTP/WebSocket):**
- Purpose: Expose REST and WebSocket endpoints, validate inputs with Pydantic models inline in route modules, resolve `Depends(get_db)` and `Depends(get_current_user)`.
- Location: `backend/app/api/`
- Contains: `APIRouter` modules — `auth.py`, `projects.py`, `documents.py`, `agent_chat.py`, `templates.py`, `exports.py`, `settings.py`.
- Depends on: `app.database`, `app.models.*`, `app.services.*`, `app.ai.*` (for agent routes).
- Used by: Uvicorn serving `app` from `backend/app/main.py`.

**Application services:**
- Purpose: Encapsulate storage, extraction, Excel generation, template filling, export packaging.
- Location: `backend/app/services/`
- Contains: `StorageService`, `extraction.py` (vision pipeline), `excel_generator.py`, `template_filler.py`, `export_packager.py`.
- Depends on: `app.config`, MinIO/HTTP clients, AI providers via `app.ai.provider_manager`.
- Used by: API routes and Celery tasks (`backend/app/workers/extraction_task.py`).

**Domain / persistence:**
- Purpose: SQLAlchemy 2.0 declarative models and relationships; shared `Base` and async session factory.
- Location: `backend/app/models/` and `backend/app/database.py`
- Contains: `User`, `Project`, `Document`, `ExtractedField`, `UserSettings`, `AuditLog`, `AgentConversation`, `CustomTable`, `Template` (imports wired in `backend/app/models/__init__.py` for Alembic).
- Depends on: `Base` from `backend/app/database.py`.
- Used by: All API modules and workers that need DB access.

**AI subsystem:**
- Purpose: Abstract LLM/vision providers; agent loop with tool definitions and execution.
- Location: `backend/app/ai/`
- Contains: `provider_manager.py` (factory for providers), `agent.py` (`AgentRouter`), `tools.py` (tool schemas for the model), `tool_executor.py` (maps tool names to async functions).
- Depends on: `app.models.*`, `app.services.*` (e.g. Excel/export from tools).
- Used by: `backend/app/api/agent_chat.py` (WebSocket); worker may use `get_provider` for vision (`backend/app/workers/extraction_task.py`).

**Background workers:**
- Purpose: Run CPU/IO-heavy or slow AI work outside the request lifecycle; retry on failure.
- Location: `backend/app/workers/`
- Contains: `celery_app.py`, `extraction_task.py`.
- Depends on: Redis (broker/backend), `AsyncSessionLocal`, services and AI code.
- Used by: Triggered from API (e.g. after document upload in `backend/app/api/documents.py`).

**Frontend:**
- Purpose: SPA routing, authenticated layout, TanStack Query data fetching, Axios API client with JWT.
- Location: `frontend/src/`
- Contains: `main.tsx` (QueryClient + Router), `App.tsx` (routes + `PrivateRoute`), `api/client.ts`, `api/hooks.ts`, `pages/*`, `components/*`.
- Depends on: Vite dev server proxy to backend (`frontend/vite.config.ts`).

## Data Flow

**Document upload and extraction:**

1. Client POSTs multipart files to `/api/documents/projects/{project_id}/upload` (`backend/app/api/documents.py`).
2. Handler checks project ownership, deduplicates by hash, uploads bytes via `StorageService.upload_file`, persists `Document` rows, updates status.
3. A Celery task (e.g. `process_document_task`) is queued; the worker opens `AsyncSessionLocal`, loads the file from storage, selects an AI provider via `get_provider`, runs `vision_extractor.extract`, writes `ExtractedField` rows and document status.

**Authenticated REST:**

1. Client obtains JWT from `/api/auth/login` (`backend/app/api/auth.py`).
2. Subsequent requests send `Authorization: Bearer <token>`; `get_current_user` decodes JWT and loads `User` from DB.
3. Routers perform `select()` / CRUD on owned resources (e.g. projects scoped by `owner_id`).

**AI agent (WebSocket):**

1. Client opens WebSocket to `/api/agent/ws/{project_id}` with `token` query param (`backend/app/api/agent_chat.py`).
2. Server validates JWT, loads user settings for default provider, constructs `AgentRouter` with `AsyncSession`.
3. User messages go to `AgentRouter.process_message`, which calls the provider with `AGENT_TOOLS` from `backend/app/ai/tools.py`.
4. On tool calls, `execute_tool` in `backend/app/ai/tool_executor.py` dispatches to named async handlers (Excel, export, field updates, etc.); optional `AuditLog` rows are written.

**State Management:**
- **Server:** Request-scoped `AsyncSession` via `get_db`; Celery uses its own async session per task. Agent sessions cached in module-level `active_agents` in `backend/app/api/agent_chat.py`.
- **Client:** React Query caches server state (`frontend/src/main.tsx`, `frontend/src/api/hooks.ts`); auth token and user snapshot in `localStorage` (`frontend/src/api/client.ts`, `frontend/src/App.tsx`).

## Key Abstractions

**FastAPI application and router mounting:**
- Purpose: Single `FastAPI` instance with CORS and included routers under fixed prefixes.
- Examples: `backend/app/main.py`
- Pattern: `app.include_router(..., prefix="/api/...")` — new HTTP areas add a module under `app/api/` and one `include_router` line.

**Database session dependency:**
- Purpose: Async SQLAlchemy sessions for handlers.
- Examples: `get_db` in `backend/app/database.py`
- Pattern: `async def endpoint(..., db: AsyncSession = Depends(get_db))`.

**Storage abstraction:**
- Purpose: Upload/download object keys for documents.
- Examples: `backend/app/services/storage.py`
- Pattern: Class `StorageService` with async-style methods wrapping synchronous MinIO client calls.

**AI provider abstraction:**
- Purpose: Swap Claude/OpenAI/Gemini/Ollama via one factory.
- Examples: `backend/app/ai/provider_manager.py`, used in `backend/app/ai/agent.py` and `backend/app/workers/extraction_task.py`
- Pattern: `get_provider(name, config_dict)` returns an object implementing `chat` / vision APIs consumed by the agent and extraction pipeline.

**Agent tool dispatch:**
- Purpose: Map model-chosen tool names to application operations.
- Examples: `execute_tool` and `executors` dict in `backend/app/ai/tool_executor.py`
- Pattern: Add a new key and `_exec_*` coroutine, register the same name in `backend/app/ai/tools.py`.

## Entry Points

**Backend ASGI app:**
- Location: `backend/app/main.py`
- Triggers: `uvicorn app.main:app` (typical dev; not committed as a script here).
- Responsibilities: Lifespan hooks, CORS, router registration, `/api/health`.

**Celery worker:**
- Location: `backend/app/workers/celery_app.py`
- Triggers: `celery -A app.workers.celery_app worker` (from `backend/` with `PYTHONPATH` or package layout as documented by the project).
- Responsibilities: Consume Redis queue, run `app.workers` tasks.

**Frontend bootstrap:**
- Location: `frontend/src/main.tsx`
- Triggers: Vite `index.html` entry.
- Responsibilities: `QueryClientProvider`, `BrowserRouter`, render `App`.

**Alembic migrations:**
- Location: `backend/alembic/env.py`, revisions under `backend/alembic/versions/`
- Triggers: `alembic upgrade head` from `backend/`.
- Responsibilities: Apply schema changes against async SQLAlchemy metadata from `app.database.Base`.

## Error Handling

**Strategy:** HTTP errors via `HTTPException` and FastAPI validation; agent path returns structured `{ "type": "error", "message": ... }` JSON; tool execution wraps failures in `{ "success": False, "error": ... }` (`backend/app/ai/tool_executor.py`).

**Patterns:**
- Auth failures: 401 from `get_current_user` and JWT decode paths (`backend/app/api/auth.py`, `backend/app/api/agent_chat.py`).
- WebSocket unauthorized: JSON error then close (`backend/app/api/agent_chat.py`).
- Celery: task `retry` with countdown on exception (`backend/app/workers/extraction_task.py`).

## Cross-Cutting Concerns

**Logging:** Print statements in app lifespan (`backend/app/main.py`); no centralized structured logging module detected.

**Validation:** Pydantic `BaseModel` request/response classes colocated with routers (e.g. `backend/app/api/projects.py`, `backend/app/api/auth.py`).

**Authentication:** JWT signed with `JWT_SECRET` from `backend/app/config.py`; password hashing via passlib bcrypt in `backend/app/api/auth.py`. Frontend attaches Bearer token in `frontend/src/api/client.ts` and clears on 401.

---

*Architecture analysis: 2026-04-11*
