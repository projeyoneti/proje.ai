# Testing Patterns

**Analysis Date:** 2026-04-11

## Test Framework

**Runner:**

- Not configured in this repository. There is no `vitest`, `jest`, `pytest`, or `unittest` suite under the application source trees (`frontend/src`, `backend/app`).

**Config:**

- Not applicable — no `vitest.config.*`, `jest.config.*`, `pytest.ini`, or `pyproject.toml` test configuration for the app.

**Assertion Library:**

- Not applicable until a runner is added.

**Run Commands:**

```bash
# Frontend — lint only (no test script today)
cd frontend && npm run lint

# Backend — no standard test entrypoint in requirements or scripts
```

## Test File Organization

**Location:**

- No `*.test.ts`, `*.spec.ts`, `*.test.tsx`, or `test_*.py` / `*_test.py` files detected for application code (excluding tooling under `.cursor/`).

**Naming:**

- When adding tests, recommended patterns:
  - **Frontend:** co-locate `ComponentName.test.tsx` next to the component, or use `frontend/src/__tests__/` for integration-style tests.
  - **Backend:** `tests/` package at `backend/tests/` with `test_<module>.py` matching `pytest` discovery defaults.

**Structure:**

```
# Recommended (not yet present)
backend/
  tests/
    conftest.py          # async client, DB fixtures
    test_auth.py
frontend/
  src/
    components/
      AgentChat.test.tsx
```

## Test Structure

**Suite Organization:**

- Not applicable — no existing suites to mirror.

**Patterns (recommended for future work):**

**Backend (FastAPI + async SQLAlchemy):**

- Use `httpx.AsyncClient` with `app` from `backend/app/main.py` and dependency overrides for `get_db` (in-memory SQLite or test PostgreSQL) and optional auth overrides for `get_current_user`.
- Example shape:

```python
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        r = await client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"
```

**Frontend (when Vitest or Jest is added):**

- Use `@testing-library/react` with `jsdom` for components; mock `frontend/src/api/client` or MSW for HTTP.

## Mocking

**Framework:** Not in use. Recommended: `pytest-mock` or `unittest.mock` for Python; Vitest `vi.mock` for ESM-friendly TS mocking.

**Patterns:**

- Mock external AI and storage: `httpx` calls in `backend/app/ai/provider_manager.py`, MinIO in `backend/app/services/storage.py`, and Celery task submission in workers—use fakes or `respx`/`pytest-httpx` for HTTP.
- Mock `localStorage` in tests for code paths in `frontend/src/api/client.ts` and `frontend/src/components/Layout.tsx`.

**What to Mock:**

- Network I/O to Anthropic, OpenAI, Gemini, Ollama, and document parsers.
- Redis, PostgreSQL, and MinIO in unit tests; use real services only in optional integration jobs.

**What NOT to Mock:**

- Pure Pydantic validation and small helpers unless they are I/O-free and stable—test them directly.

## Fixtures and Factories

**Test Data:**

- No factories yet. For backend, add pytest fixtures in `backend/tests/conftest.py` for `AsyncSession`, seeded `User`, and `Project` rows aligned with models in `backend/app/models/`.

**Location:**

- Place shared fixtures in `backend/tests/conftest.py`; frontend factory helpers can live beside tests or in `frontend/src/test-utils/` if introduced.

## Coverage

**Requirements:** None enforced — no coverage tool or CI gate in the repository.

**View Coverage (after adding tooling):**

```bash
# Example once pytest-cov is added
cd backend && pytest --cov=app --cov-report=term-missing

# Example once Vitest + coverage is added
cd frontend && npx vitest run --coverage
```

## Test Types

**Unit Tests:**

- Not present. Target: Pydantic schemas, password hashing helpers, AI provider response normalization, and pure React state helpers.

**Integration Tests:**

- Not present. Target: API routes with overridden DB, WebSocket agent endpoint behavior in `backend/app/api/agent_chat.py`, and Celery task wiring with broker fakes.

**E2E Tests:**

- Not used (no Playwright/Cypress config).

## Common Patterns

**Async Testing:**

- Backend is async-first—use `pytest-asyncio` with `@pytest.mark.asyncio` or anyio plugin when adding pytest.

**Error Testing:**

- Assert `HTTPException` status codes and `detail` for auth and validation paths (`401`, `400`) consistent with `backend/app/api/auth.py` and related routers.

## Gaps and Next Steps

1. Add **pytest** (+ `pytest-asyncio`, `httpx`) to `backend/requirements.txt` or an optional `requirements-dev.txt`, with `tests/` and CI invocation.
2. Add **Vitest** (fits Vite) and **@testing-library/react** to `frontend/package.json`, plus `npm test` script.
3. Keep **`.env` and secrets out of tests**—use `pydantic-settings` overrides or env vars in CI only via the runner’s secret store, never committed fixtures.

---

*Testing analysis: 2026-04-11*
