# Codebase Structure

**Analysis Date:** 2026-04-11

## Directory Layout

```
[project-root]/
├── backend/                 # Python FastAPI application
│   ├── app/
│   │   ├── main.py          # FastAPI app, CORS, router includes
│   │   ├── config.py        # Pydantic Settings (env-based)
│   │   ├── database.py      # Async engine, session, Base, get_db
│   │   ├── api/             # HTTP/WebSocket routers
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── services/        # Business logic: storage, extraction, exports
│   │   ├── ai/              # Providers, agent, tools, tool_executor
│   │   └── workers/         # Celery app and tasks
│   ├── alembic/             # DB migrations (env + versions/)
│   ├── scripts/             # One-off scripts (e.g. seed_db.py)
│   └── requirements.txt
├── frontend/                # React + Vite SPA
│   ├── src/
│   │   ├── main.tsx         # React root, QueryClient, Router
│   │   ├── App.tsx          # Routes and auth gate
│   │   ├── api/             # Axios client + React Query hooks
│   │   ├── components/      # Layout, AgentChat, etc.
│   │   ├── pages/           # Route-level screens
│   │   └── index.css
│   ├── vite.config.ts       # Dev server + /api proxy
│   ├── tsconfig.json
│   └── package.json
├── docker-compose.yml       # Postgres, Redis, MinIO (local/dev infra)
├── ROADMAP.md
└── .planning/               # GSD / planning artifacts
    └── codebase/            # Stack/architecture docs (this folder)
```

## Directory Purposes

**`backend/app/api/`:**
- Purpose: FastAPI routers only — endpoints, Pydantic schemas for requests/responses, dependencies.
- Contains: `*.py` modules per area (`auth`, `projects`, `documents`, `agent_chat`, `templates`, `exports`, `settings`).
- Key files: `backend/app/api/auth.py` (JWT, `get_current_user`), `backend/app/api/documents.py` (upload, listing), `backend/app/api/agent_chat.py` (WebSocket).

**`backend/app/models/`:**
- Purpose: One module per aggregate/table; imported in `backend/app/models/__init__.py` for Alembic metadata.
- Contains: SQLAlchemy models (`user.py`, `project.py`, `document.py`, etc.).
- Key files: `backend/app/models/__init__.py`

**`backend/app/services/`:**
- Purpose: Reusable logic not tied to HTTP — storage, extraction, Excel, templates, packaging.
- Contains: `storage.py`, `extraction.py`, `excel_generator.py`, `template_filler.py`, `export_packager.py`.

**`backend/app/ai/`:**
- Purpose: LLM provider wiring, agent orchestration, tool definitions and execution.
- Contains: `provider_manager.py`, `agent.py`, `tools.py`, `tool_executor.py`.

**`backend/app/workers/`:**
- Purpose: Celery configuration and tasks for async/background work.
- Contains: `celery_app.py`, `extraction_task.py`.

**`backend/alembic/`:**
- Purpose: Schema migrations; async env uses `app.database.Base` and model imports.
- Contains: `env.py`, `versions/*.py`

**`backend/scripts/`:**
- Purpose: Operational scripts (database seeding, maintenance).
- Contains: `seed_db.py`

**`frontend/src/pages/`:**
- Purpose: Top-level route components — one file per major screen.
- Contains: `Login.tsx`, `Projects.tsx`, `ProjectDashboard.tsx`, `Upload.tsx`, `ExtractionReview.tsx`, `DataView.tsx`, `Templates.tsx`, `Export.tsx`, `Settings.tsx`.

**`frontend/src/components/`:**
- Purpose: Shared UI — shell layout, chat widget, etc.
- Contains: `Layout.tsx`, `AgentChat.tsx`

**`frontend/src/api/`:**
- Purpose: API boundary — shared Axios instance and TanStack Query hooks.
- Contains: `client.ts`, `hooks.ts`

## Key File Locations

**Entry Points:**
- `backend/app/main.py`: FastAPI application factory and router registration.
- `frontend/src/main.tsx`: React mount and providers.
- `frontend/index.html` (Vite default): HTML shell for SPA (not listed above but standard for Vite).

**Configuration:**
- `backend/app/config.py`: Central `Settings` class (`pydantic-settings`); optional `.env` file at backend root (do not commit secrets).
- `frontend/vite.config.ts`: Port 5173, proxy `/api` to `http://localhost:8000`, WebSocket proxy for agent.
- `docker-compose.yml`: Local Postgres, Redis, MinIO service definitions.

**Core Logic:**
- `backend/app/services/extraction.py`: Vision/document extraction pipeline (used by workers).
- `backend/app/ai/agent.py`: `AgentRouter` — main agent loop for chat.
- `frontend/src/App.tsx`: Client-side route table and `PrivateRoute` guard.

**Testing:**
- Not detected: no `*.test.ts`, `*.spec.ts`, or `pytest` layout in the repository root at analysis time. Add tests under a chosen convention when introducing them (see future `TESTING.md`).

## Naming Conventions

**Files:**
- Backend: `snake_case.py` modules (`user_settings.py`, `extraction_task.py`).
- Frontend: `PascalCase.tsx` for React components/pages (`ExtractionReview.tsx`); `camelCase.ts` for non-component modules (`client.ts`, `hooks.ts`).

**Directories:**
- Backend: plural functional names (`api/`, `models/`, `services/`, `workers/`).
- Frontend: conventional `components/`, `pages/`, `api/`.

**Python symbols:**
- Classes: `PascalCase` (`StorageService`, `AgentRouter`).
- Functions and module-level helpers: `snake_case` (`get_db`, `get_current_user`, `execute_tool`).

**TypeScript/React:**
- Components: `PascalCase` default exports.
- Hooks: `use*` prefix in `frontend/src/api/hooks.ts` (`useProjects`, `useUploadDocuments`).

## Where to Add New Code

**New REST feature (e.g. resource CRUD):**
- Primary code: new module or new routes in `backend/app/api/<area>.py`; register router in `backend/app/main.py`.
- Persistence: model(s) in `backend/app/models/` + import in `backend/app/models/__init__.py`; generate migration with Alembic under `backend/alembic/versions/`.
- Client: add hooks in `frontend/src/api/hooks.ts` and a page or section under `frontend/src/pages/`.

**New Component/Module:**
- Implementation: reusable pieces in `frontend/src/components/`; route screens in `frontend/src/pages/`.
- Backend shared logic: `backend/app/services/` if not HTTP-specific.

**Utilities:**
- Shared helpers: prefer small functions next to the feature or a new module under `backend/app/` only if truly cross-cutting (avoid a deep `utils/` tree until needed).

**Background processing:**
- New task: add task function in `backend/app/workers/` and ensure `celery_app.autodiscover_tasks` scope includes it (`backend/app/workers/celery_app.py` uses `["app.workers"]`).

**Agent capabilities:**
- New tool: implement handler in `backend/app/ai/tool_executor.py`, register name in `executors` dict and add schema to `backend/app/ai/tools.py`.

## Special Directories

**`backend/alembic/versions/`:**
- Purpose: Revision scripts for database schema.
- Generated: Yes (by `alembic revision`); hand-edited for data migrations as needed.
- Committed: Yes.

**`.planning/`:**
- Purpose: GSD planning outputs and codebase reference docs.
- Generated: Partially by tooling.
- Committed: Per project policy; codebase maps live under `.planning/codebase/`.

---

*Structure analysis: 2026-04-11*
