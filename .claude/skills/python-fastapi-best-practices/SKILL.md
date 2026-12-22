---
name: python-fastapi-best-practices
description: >
  Python rules for this project's backend and scripts (spec 016): FastAPI API,
  Pydantic validation, SQLAlchemy 2 with PostgreSQL, Alembic migrations, the job
  worker, calling the scripts in scripts/, tests with pytest and linting with
  ruff. Use whenever creating, changing, reviewing or testing Python code here
  (the api and worker services, scripts/*.py, migrations, tests), and when the
  owner says "Python", "FastAPI", "API", "back-end", "worker", "banco",
  "migração", "teste".
---

# Python and FastAPI best practices (this project)

Talk to the owner in Brazilian Portuguese; code, comments and docs in English (see `AGENTS.md`). Existing scripts in `scripts/` keep their current style until they are renamed (spec 013 D5).

Official references (read the relevant page when in doubt, do not rely on memory):
FastAPI https://fastapi.tiangolo.com/ · Pydantic https://docs.pydantic.dev/ · SQLAlchemy 2 https://docs.sqlalchemy.org/en/20/ · Alembic https://alembic.sqlalchemy.org/ · pytest https://docs.pytest.org/ · Ruff https://docs.astral.sh/ruff/

## 1. Runtime and versions
- Python 3.12 (Kokoro does not install on 3.14). Same image for `api` and `worker` (spec 016).
- Every package pinned in `requirements/` (or a lock file chosen in the backend PR). Before adding or upgrading a package, run the check in skill `dependency-versions-and-cves`, and `pip-audit` must show no known vulnerability without a reason written down.
- CPU only PyTorch wheel by default; NVIDIA variant only in its compose override.

## 2. API (FastAPI)
- Routers per resource (`books`, `chapters`, `jobs`, `voices`, `events`); thin route functions; logic in services.
- Every input is a Pydantic model or a typed path/query parameter with limits (`Field(max_length=...)`, `ge`, `le`, regex for slugs). Unknown fields are rejected (`model_config = ConfigDict(extra="forbid")`).
- Responses use response models; never return ORM objects or internal paths directly.
- Errors: raise `HTTPException` with a short, safe message; one exception handler logs the details server side and returns no stack trace.
- Security (skill `owasp-security`; list in spec 016): `TrustedHostMiddleware` with `127.0.0.1` and `localhost`; no permissive CORS; header token on changing requests; upload size limit and type checked by content; every path resolved and checked to stay inside `books/`; streaming files with Range support without reading them whole into memory.
- Long work never runs inside a request: the route creates a job row and returns its id.
- Progress to the page with Server-Sent Events from the jobs table.

## 3. Database (SQLAlchemy 2, PostgreSQL, Alembic)
- SQLAlchemy 2 style (`select()`, typed `Mapped[...]` models), psycopg 3 driver.
- Only parameterized queries; never build SQL with string formatting.
- Every schema change is an Alembic migration, reviewed before applying; no `create_all()` in production code.
- Sessions per request (dependency) and per job in the worker; short transactions.
- Credentials only from the environment (`.env`, git ignored); never logged.

## 4. Worker and scripts
- The worker claims jobs with `SELECT ... FOR UPDATE SKIP LOCKED`, updates a heartbeat and progress, requeues stale jobs, and runs one heavy job at a time.
- Scripts are called with `subprocess.run([...], shell=False, check=False, timeout=...)` and an argument list; their output is captured and logged without book text.
- Nothing taken from a book (file names, text, EPUB entries) is ever used as a command, a module name or an unchecked path.
- Scripts stay usable from the terminal and from the container (spec 016).

## 5. Logging
- `logging` with levels; no `print` in the app. Log events and ids, not book text or tokens.
- No telemetry and no external crash reporting.

## 6. Tests and quality
- `pytest` for everything: unit tests for services and extractors, API tests with FastAPI's `TestClient` (or `httpx.AsyncClient`), worker tests with a fake script.
- Database tests run against a real PostgreSQL (the compose `db` service or a throwaway container), each test in a transaction rolled back at the end; migrations applied once per session.
- Security cases are tests: wrong `Host` (403), missing token (403), `../` in names (400), oversized upload (413), wrong file type (415), malicious EPUB zip (400).
- Test data is generated or public domain, never a real copyrighted book.
- `ruff check` and `ruff format --check` clean; type hints on public functions.
- Before finishing a change: tests and ruff pass; report to the owner which checks ran.
