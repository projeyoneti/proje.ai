# Codebase Concerns

**Analysis Date:** 2026-04-11

## Tech Debt

**Document processing pipeline (HTTP vs worker):**
- Issue: `process_document` sets status to `processing` but the Celery trigger is commented out, so the async extraction path may never run from this endpoint.
- Files: `backend/app/api/documents.py`
- Impact: Users may see "processing" without background work completing unless another path enqueues `process_document_task`.
- Fix approach: Wire `process_document_task.delay(str(doc.id))` (or equivalent) after commit, or remove the stub and document the intended flow.

**User-supplied AI API keys (storage vs usage):**
- Issue: `UserSettings.encrypted_api_key` is written in `backend/app/api/settings.py`, but agent WebSocket/HTTP handlers and the Celery worker build provider config only from environment keys in `backend/app/api/agent_chat.py` and `backend/app/workers/extraction_task.py`. Stored keys are never decrypted or passed into `get_provider`.
- Files: `backend/app/api/settings.py`, `backend/app/api/agent_chat.py`, `backend/app/workers/extraction_task.py`, `backend/app/ai/provider_manager.py`
- Impact: UI suggests per-user keys; runtime still depends on server env vars. Extraction and chat behavior diverge from user expectations.
- Fix approach: Decrypt user key in a single settings helper, merge into `config` dict by provider, and use the same path in the worker.

**Agent tool execution (`extract_document`):**
- Issue: `_exec_extract` marks a document as processing and returns a queue message without invoking extraction logic (comment notes stub).
- Files: `backend/app/ai/tool_executor.py`
- Impact: Agent-driven "extract" may not perform real vision extraction.
- Fix approach: Reuse `vision_extractor` + storage download or delegate to `process_document_task`.

**Silent failure paths:**
- Issue: Broad `except Exception: pass` (or equivalent) swallows audit logging failures in the agent path and skips JSON parse failures in vision parsing.
- Files: `backend/app/ai/agent.py`, `backend/app/services/extraction.py`, `backend/app/ai/tool_executor.py`
- Impact: Audit trail can be incomplete; extraction can return empty field lists without a clear error surface.
- Fix approach: Log failures with `logging`, return structured errors to the client where appropriate, keep audit retry or dead-letter pattern.

**Excel cell update tool:**
- Issue: `_exec_update_excel_cell` returns a static acknowledgment without persisting sheet/cell changes.
- Files: `backend/app/ai/tool_executor.py`
- Impact: Agent reports success without mutating Excel outputs.
- Fix approach: Implement against generated workbook storage or clarify tool as no-op in system prompts.

## Known Bugs

**Authorization gaps on document routes (IDOR risk):**
- Symptoms: Any authenticated user who can guess or obtain a UUID can read or mutate resources scoped by `document_id` or `project_id` without verifying `Project.owner_id`.
- Files: `backend/app/api/documents.py` (`list_documents`, `get_document`, `update_field`, `preview_document`, `process_document`), `backend/app/api/exports.py` (`generate_excel`, `create_export_package`)
- Trigger: Call APIs with another user's `project_id` or `document_id` while authenticated as a different user.
- Workaround: None; treat as a security defect, not a user workaround.

**Agent session project scope:**
- Symptoms: WebSocket and HTTP agent routes accept `project_id` in the path but do not verify that the authenticated user owns that project before running tools.
- Files: `backend/app/api/agent_chat.py`, `backend/app/ai/agent.py`, `backend/app/ai/tool_executor.py`
- Trigger: Open `/api/agent/ws/{foreign_project_id}` with a valid JWT or POST to `/api/agent/{foreign_project_id}/message`.
- Workaround: Restrict at reverse proxy (not a real fix); application must enforce ownership.

**Tool parameter override:**
- Symptoms: Several tools honor `params.get("project_id", project_id)`, allowing the model-supplied JSON to target a different project than the chat session.
- Files: `backend/app/ai/tool_executor.py` (`_exec_query`, `_exec_generate_excel`, `_exec_export`, `_exec_create_table`, `_exec_list_docs`, `_exec_fill_template`)
- Trigger: Model emits tool calls with an arbitrary `project_id` in arguments.
- Workaround: Ignore `project_id` in params and always use the session `project_id`, or validate ownership for the param value.

**`_exec_update_field` query logic:**
- Symptoms: First `select` joins on `project_id` and `field_name`, then if `document_id` is present a second query runs without the project join; first query result may be discarded incorrectly depending on params.
- Files: `backend/app/ai/tool_executor.py`
- Impact: Wrong field row updated or `scalar_one_or_none` ambiguity when multiple documents share field names.
- Fix approach: Single query with explicit `Document.project_id` and optional `ExtractedField.document_id` filter.

**Bulk approve without project check:**
- Issue: `_exec_approve` loads documents by ID and updates status without ensuring each document belongs to `project_id` from context.
- Files: `backend/app/ai/tool_executor.py`
- Impact: Cross-project approval if IDs leak.
- Fix approach: Join `Document` to `project_id` before update.

## Security Considerations

**Default and example secrets in settings:**
- Risk: Committed defaults for `JWT_SECRET`, `ENCRYPTION_KEY`, database URL credentials, and MinIO keys allow token forgery and decryption if `.env` is not overridden in production.
- Files: `backend/app/config.py`
- Current mitigation: Pydantic Settings can load `.env` (file presence expected; do not commit real secrets).
- Recommendations: Fail fast in production when defaults are detected; use strong random secrets via environment only; never rely on repository defaults outside local dev.

**JWT in WebSocket query string:**
- Risk: Tokens may appear in access logs, browser history, or Referer headers when using query parameters.
- Files: `backend/app/api/agent_chat.py`, `frontend/src/components/AgentChat.tsx`
- Current mitigation: TLS in production reduces passive sniffing; still not ideal for secrets in URLs.
- Recommendations: Prefer subprotocol headers, short-lived WS tickets, or POST upgrade patterns supported by the client stack.

**Token storage in the browser:**
- Risk: `localStorage` is readable to any script on the origin (XSS amplification).
- Files: `frontend/src/pages/Login.tsx`, `frontend/src/api/client.ts`, `frontend/src/App.tsx`, `frontend/src/components/AgentChat.tsx`
- Current mitigation: Same-origin policy; no `dangerouslySetInnerHTML` observed in app sources.
- Recommendations: HttpOnly cookies with CSRF strategy, CSP, and XSS hardening for any user-generated HTML if introduced later.

**Open self-service registration:**
- Risk: `/api/auth/register` allows arbitrary account creation without admin approval or rate limits.
- Files: `backend/app/api/auth.py`
- Current mitigation: None observed in code.
- Recommendations: Rate limiting, email verification, admin-only registration toggle for production.

**Global template catalog and uploads:**
- Risk: Any authenticated user can upload templates visible organization-wide (`list_templates` has no ownership filter).
- Files: `backend/app/api/templates.py`
- Current mitigation: Authentication required.
- Recommendations: Scope templates per tenant/user or add admin role checks.

**AI HTTP clients:**
- Risk: Provider calls in `backend/app/ai/provider_manager.py` do not check `resp.raise_for_status()`; error bodies may be parsed as success shapes, leaking provider error text into downstream logic.
- Files: `backend/app/ai/provider_manager.py`
- Recommendations: Check status codes, normalize errors, avoid logging full provider responses if they can contain prompts.

## Performance Bottlenecks

**Unbounded agent memory:**
- Problem: `AgentRouter.conversation_history` grows for the lifetime of the WebSocket session.
- Files: `backend/app/ai/agent.py`, `backend/app/api/agent_chat.py`
- Cause: No trimming or summarization window.
- Improvement path: Cap messages, summarize older turns, or persist and reload with limits.

**Per-request HTTP clients:**
- Problem: Each `chat`/`vision` call creates a new `httpx.AsyncClient`.
- Files: `backend/app/ai/provider_manager.py`
- Cause: Client construction inside hot paths.
- Improvement path: Shared client with connection pooling or lifespan-managed client.

**Synchronous CPU in async routes:**
- Problem: Heavy JSON or zip work may block the event loop if expanded without offload (monitor as features grow).
- Files: `backend/app/services/export_packager.py`, `backend/app/services/excel_generator.py` (review as usage grows)
- Improvement path: `run_in_executor` for CPU-heavy work if profiling shows blocking.

## Fragile Areas

**Vision response parsing:**
- Files: `backend/app/services/extraction.py`
- Why fragile: Depends on model returning parseable JSON; markdown fences and provider-specific shapes; returns `[]` on parse failure.
- Safe modification: Add golden tests per provider response shape; surface `needs_review` when parse fails.
- Test coverage: No automated tests in repository for this path.

**Provider response normalization:**
- Files: `backend/app/ai/agent.py` (`_extract_tool_calls`, `_extract_text`)
- Why fragile: Assumes indices like `response["choices"][0]` exist; provider API changes or error JSON breaks assumptions.
- Safe modification: Schema validation per provider before access; explicit error objects.

**CORS allowlist:**
- Files: `backend/app/main.py`
- Why fragile: Production deployments on new origins require code changes unless refactored to env-driven origins.
- Safe modification: Load allowed origins from `Settings`.

## Scaling Limits

**In-process agent registry:**
- Resource/System: `active_agents` dictionary on the API process.
- Current capacity: One entry per `(user_id, project_id)` session.
- Limit: Not shared across workers; lost on restart; can grow if disconnect handlers fail under load.
- Scaling path: External session store or stateless design with sticky sessions.

**Database pool defaults:**
- Files: `backend/app/database.py` (`pool_size=20`, `max_overflow=10`)
- Limit: Sufficient for moderate load; high concurrency may require tuning per deployment.

## Dependencies at Risk

**Not detected:** Automated dependency audit (e.g. `pip-audit`, `npm audit`) is not represented in repository scripts. Run periodically in CI.

## Missing Critical Features

**Automated tests for the application:**
- Problem: No `*.test.*`, `*.spec.*`, or `tests/` tree under `backend/` or `frontend/` for product code.
- Blocks: Safe refactoring of authorization and extraction pipelines.
- Priority: High for security-sensitive areas (`documents`, `exports`, `agent_chat`, `tool_executor`).

## Test Coverage Gaps

**Authorization matrix:**
- What's not tested: Cross-user access to projects, documents, exports, and agent routes.
- Files: `backend/app/api/documents.py`, `backend/app/api/exports.py`, `backend/app/api/agent_chat.py`, `backend/app/ai/tool_executor.py`
- Risk: Regressions reintroduce IDOR.
- Priority: High

**AI integration:**
- What's not tested: Provider adapters, tool routing, and Celery `process_document_task` happy/error paths.
- Files: `backend/app/ai/provider_manager.py`, `backend/app/workers/extraction_task.py`
- Risk: Silent breakage when APIs change.
- Priority: Medium (use recorded fixtures or contract tests)

---

*Concerns audit: 2026-04-11*
