# LogicLand

Describe a mini-game in plain English → LogicLand generates, validates, and
runs it live in a sandboxed iframe.

```
User → React Frontend → FastAPI Backend → Prompt Engineering Layer
     → Google Gemini API → Streaming Engine → Validation Engine
     → SQLite Database → Frontend
```

## Repository layout

```
logicland/
├── frontend/                 # React + Vite + Tailwind + Framer Motion SPA
│   ├── src/App.jsx           # the LogicLand UI (unchanged from the artifact)
│   ├── Dockerfile            # multi-stage: node build → nginx runtime
│   └── nginx.conf            # security headers, gzip, SPA routing, /healthz
│
├── backend/                  # FastAPI + async SQLAlchemy + SQLite
│   ├── app/                  # models / schemas / services / routers / middleware
│   ├── tests/                # pytest suite (auth, validation engine, full generate flow)
│   ├── Dockerfile            # multi-stage: build venv → slim runtime, non-root, gunicorn
│   └── gunicorn_conf.py      # production ASGI server config (workers, graceful shutdown)
│
├── docker-compose.yml        # runs both services locally with healthchecks + a persistent volume
├── .github/workflows/        # ci.yml (lint/test/build) + deploy.yml (ECR push + AWS deploy)
└── docs/
    ├── DEPLOYMENT.md         # Docker commands + EC2 / App Runner / Beanstalk / CloudFront / Route 53
    ├── AWS_SETUP.md          # one-time IAM/OIDC/ECR/secrets setup
    └── PRODUCTION_CHECKLIST.md
```

Nothing here required restructuring the frontend or backend that were
already built — this stage only added the deployment/production layer
around them, exactly as intended ("runnable without major structural
changes").

**Frontend ↔ backend wiring**: `frontend/src/lib/api.js` is the single
client used by the UI — it handles JWT storage, register/login, game
CRUD, favorites/history, and parses the `/api/generate-game`
Server-Sent-Event stream via `fetch()` + `ReadableStream` (paired with an
`AbortController`, exposed in the UI as the "Stop" button during
generation). All calls use relative `/api/...` paths, which resolve
correctly with zero extra configuration in every supported run mode:
- `docker compose up --build` → `frontend/nginx.conf` reverse-proxies
  `/api/` to the `backend` container, same-origin, streaming-safe
  (`proxy_buffering off`).
- `npm run dev` → the Vite dev server proxy (`frontend/vite.config.js`)
  forwards `/api/` to `http://localhost:8000`.
- A split-origin production deployment → set `VITE_API_BASE_URL` (build
  arg or `.env`) to the real API origin and the client calls it directly
  (this is the only case where `CORS_ORIGINS` on the backend matters).

## Quick start

### Option A — Docker (recommended)

```bash
cp backend/.env.example backend/.env
# edit backend/.env: set GEMINI_API_KEY and JWT_SECRET_KEY

docker compose up -d --build

open http://localhost:8080        # frontend
curl  http://localhost:8000/api/health/live
```

### Option B — run each service directly

```bash
# Backend
cd backend
pip install -r requirements.txt
cp .env.example .env   # set GEMINI_API_KEY and JWT_SECRET_KEY
uvicorn app.main:app --reload   # http://localhost:8000, docs at /docs

# Frontend (separate terminal)
cd frontend
npm install
npm run dev              # http://localhost:5173, proxies /api to :8000
```

Full command reference: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## What "production-ready" means here

| Concern | Where it lives |
|---|---|
| Multi-stage, non-root Docker builds | `backend/Dockerfile`, `frontend/Dockerfile` |
| Persistent SQLite volume | `docker-compose.yml` (`logicland_db_data`), `DATABASE_URL=/app/data/...` |
| Liveness / readiness / health endpoints | `backend/app/routers/health.py` |
| Production logging (structured JSON option) | `backend/app/logging_config.py` |
| Compression | `GZipMiddleware` (backend), nginx `gzip` (frontend) |
| Rate limiting | `backend/app/core/rate_limit.py` (slowapi, per-route limits) |
| Helmet-equivalent security headers | `backend/app/middleware/security_headers.py`, `frontend/nginx.conf` |
| Trusted proxy handling | `TRUST_PROXY_HEADERS`, `TrustedHostMiddleware`, `gunicorn_conf.py`'s `forwarded_allow_ips` |
| Secure CORS | `CORSMiddleware` with explicit origins, no `*` allowed in production (enforced) |
| Graceful shutdown | gunicorn's `graceful_timeout` + `engine.dispose()` in the FastAPI lifespan |
| Environment validation | `app/config.py` refuses to boot with insecure production settings |
| Secret management | env vars / AWS Secrets Manager only — `GEMINI_API_KEY` never logged, never returned, never in the image (see `docs/AWS_SETUP.md`) |
| Request IDs / Correlation IDs | `backend/app/middleware/request_context.py` |
| Centralized logging | `backend/app/logging_config.py` (request-id-tagged, JSON-capable) |
| Performance monitoring | `X-Process-Time-Ms` response header + access logs; `SENTRY_DSN` hook for APM/tracing |
| Error monitoring | optional Sentry init in `backend/app/main.py` (`SENTRY_DSN`) |
| Testing structure | `backend/tests/` (pytest, isolated in-memory DB, mocked Gemini calls) |
| CI/CD | `.github/workflows/ci.yml`, `.github/workflows/deploy.yml` |
| AWS deployment | `docs/DEPLOYMENT.md` (EC2, App Runner, Elastic Beanstalk, CloudFront, Route 53, HTTPS) |

## Architecture principles applied

- **Clean architecture / SOLID** — routers (controllers) never contain
  business logic; that lives in `services/`. Each service has one
  responsibility (prompt engineering, streaming, validation, persistence,
  auth) and depends on the others through plain function calls, not
  inheritance — easy to swap (e.g. SQLite → Postgres is a `DATABASE_URL` +
  driver change, not a rewrite, since every DB access goes through
  `app/database.py`).
- **Reusable modules** — `app/utils/` (retry, timing, token estimation)
  and `app/middleware/` are dependency-free of any one route and reused
  across the auth, games, and health routers.
- **Lazy/on-demand initialization** — the Gemini client is configured on
  first use (`_ensure_configured()` in `gemini_service.py`), not at
  import time, so importing the module (e.g. in tests) never requires a
  real API key.

## Before you deploy

Run through [`docs/PRODUCTION_CHECKLIST.md`](docs/PRODUCTION_CHECKLIST.md).
The short version: real secrets, `ENVIRONMENT=production`, explicit
`CORS_ORIGINS`/`ALLOWED_HOSTS`, HTTPS at the edge, and a durable volume
(EBS/EFS) for the SQLite file if you're running more than one instance.
