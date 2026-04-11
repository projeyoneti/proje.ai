# Coding Conventions

**Analysis Date:** 2026-04-11

## Naming Patterns

**Files:**

- **Frontend (TypeScript/React):** PascalCase for route and UI components (e.g. `AgentChat.tsx`, `ExtractionReview.tsx`, `ProjectDashboard.tsx`). Lowercase for entry and API modules (`main.tsx`, `client.ts`, `hooks.ts`).
- **Backend (Python):** `snake_case` module filenames (`provider_manager.py`, `agent_chat.py`). Package layout under `backend/app/` with `api/`, `models/`, `services/`, `ai/`, `workers/`.

**Functions:**

- **Frontend:** `camelCase` for functions and hooks (`useLogin`, `useProjects`, `handleLogout`). Arrow functions are common in hooks and callbacks.
- **Backend:** `snake_case` for functions and async route handlers (`get_current_user`, `list_projects`, `hash_password`).

**Variables:**

- **Frontend:** `camelCase` (`queryClient`, `projectId`, `formData`).
- **Backend:** `snake_case` (`user_id`, `filtered_messages`). Pydantic fields use `snake_case` aligned with JSON/API payloads (e.g. `full_name`, `start_date`).

**Types:**

- **Frontend:** Inline object types and `React.ReactNode` for children; no dedicated `types/` folder observed—types are co-located or inferred from API usage.
- **Backend:** SQLAlchemy 2.0 style `Mapped[...]` annotations on models (`backend/app/models/user.py`). Pydantic `BaseModel` classes for request/response schemas, often suffixed with `Request`, `Response`, `Create`, `Update` (e.g. `RegisterRequest`, `ProjectResponse`, `ProjectCreate` in `backend/app/api/auth.py`, `backend/app/api/projects.py`).

## Code Style

**Formatting:**

- **Frontend:** No Prettier or Biome config in the repository. Rely on ESLint-driven consistency and editor defaults. TypeScript compiler enforces unused symbol rules (see below).
- **Backend:** No Black, Ruff, or isort configuration files. PEP 8–style layout is followed informally (4-space indent, module docstrings).

**Linting:**

- **Frontend:** ESLint 9 flat config in `frontend/eslint.config.js`:
  - `@eslint/js` recommended
  - `typescript-eslint` recommended rules for `**/*.{ts,tsx}`
  - `eslint-plugin-react-hooks` recommended
  - `eslint-plugin-react-refresh` Vite preset
  - `dist/` ignored globally
- **Run command:** `npm run lint` from `frontend/` (script: `eslint .`).

**TypeScript compiler (`frontend/tsconfig.app.json`):**

- Prefer matching these settings for new code: `noUnusedLocals`, `noUnusedParameters`, `verbatimModuleSyntax` (use `import type` for type-only imports when required), `noFallthroughCasesInSwitch`, `jsx: react-jsx`.

## Import Organization

**Order (observed in backend, e.g. `backend/app/api/auth.py`, `backend/app/api/projects.py`):**

1. Standard library (`uuid`, `datetime`, `typing`)
2. Third-party (`fastapi`, `pydantic`, `sqlalchemy`, `jose`)
3. Application imports (`from app.config import ...`, `from app.database import ...`, `from app.models...`, `from app.api...`)

**Frontend (`frontend/src/App.tsx`, `frontend/src/api/hooks.ts`):**

1. External packages (`react-router-dom`, `@tanstack/react-query`)
2. Relative imports (`./components/...`, `./pages/...`, `./client`)

**Path Aliases:**

- Not detected in `frontend/tsconfig.app.json`—use relative paths from the importing file (e.g. `./api/client`, `./components/Layout`).

## Error Handling

**Patterns:**

- **Backend:** Raise `fastapi.HTTPException` with `status_code` and Turkish `detail` strings for client errors and auth failures (`backend/app/api/auth.py`). JWT decode errors map to 401. Use `scalar_one_or_none()` and explicit checks for missing entities before raising.
- **Frontend:** Axios response interceptor on the shared client (`frontend/src/api/client.ts`): on HTTP 401, clear `token`/`user` from `localStorage` and redirect to `/login` if not already there; reject the promise so callers can still handle errors. Mutations/queries surface failures via React Query defaults unless overridden per hook.

**API responses:**

- Backend mixes structured Pydantic `response_model` returns with plain `dict`/`list` constructions in some routes (e.g. project list building in `backend/app/api/projects.py`)—when extending, prefer consistent response shapes per route group.

## Logging

**Framework:** No structured logging package (e.g. `structlog`, `loguru`) in `backend/requirements.txt`.

**Patterns:**

- Lifespan and startup messages use `print()` in `backend/app/main.py`.
- SQLAlchemy `echo` is tied to `APP_ENV == "development"` in `backend/app/database.py` for SQL logging in dev.

**Guidance for new code:** Prefer the standard library `logging` module with a module-level logger in new backend modules rather than bare `print()`, unless matching existing files in the same layer.

## Comments

**When to Comment:**

- Module-level docstrings in Python describe purpose in Turkish (`backend/app/main.py`, `backend/app/config.py`, model files).
- Section comments in TS group related hooks (e.g. `// === Auth ===` in `frontend/src/api/hooks.ts`).
- Inline comments clarify non-obvious behavior (e.g. JWT interceptor redirect in `frontend/src/api/client.ts`).

**JSDoc/TSDoc:**

- Not used systematically; types are expressed in TypeScript instead.

## Function Design

**Size:** Route handlers and service methods vary in length; complex list/aggregation logic may live inline in API modules (e.g. project listing with document counts in `backend/app/api/projects.py`). Prefer extracting reusable query/build logic into `backend/app/services/` when it grows.

**Parameters:**

- FastAPI `Depends(get_db)`, `Depends(get_current_user)` for DB session and auth. Request bodies use Pydantic models.

**Return Values:**

- Async handlers return dicts or Pydantic models; AI layer returns parsed JSON dicts from HTTP clients (`backend/app/ai/provider_manager.py`).

## Module Design

**Exports:**

- **Frontend:** Default export for page components and layout (`export default function App`); named exports for hooks in `frontend/src/api/hooks.ts`.
- **Backend:** Router per module (`router = APIRouter()`), included from `backend/app/main.py`.

**Barrel Files:**

- `backend/app/models/__init__.py` and `backend/app/api/__init__.py` exist for package structure; not a heavy re-export pattern across the whole tree.

## Styling (Frontend)

**Approach:** Global CSS with CSS variables for theme tokens in `frontend/src/index.css` (`:root` custom properties such as `--bg-primary`, `--accent-primary`). Class names follow `kebab-case` / BEM-like usage (`app-layout`, `sidebar-nav`, `nav-item`). Prefer extending existing variables and layout classes for visual consistency.

---

*Convention analysis: 2026-04-11*
