# Production checklist

## Secrets & configuration
- [ ] `GEMINI_API_KEY` set via environment/secret manager only — never in
      the image, never in git, never logged (verified: `app/config.py`
      redacts it in `repr()`, no router/response ever returns it).
- [ ] `JWT_SECRET_KEY` is a real random 32+ byte value, not the placeholder.
- [ ] `ENVIRONMENT=production` and `DEBUG=false` — `app/config.py`'s
      `_validate_production_secrets` **refuses to boot** if these are
      misconfigured (fails fast instead of running insecurely).
- [ ] `CORS_ORIGINS` lists your exact frontend origin(s) — no `*`.
- [ ] `ALLOWED_HOSTS` lists your exact API domain(s) — no `*`.
- [ ] `TRUST_PROXY_HEADERS=true` once behind an ALB/CloudFront/nginx.

## Networking & edge
- [ ] HTTPS terminated at the ALB / App Runner / CloudFront (see
      `docs/DEPLOYMENT.md`) — the app itself is HTTP-only behind the proxy.
- [ ] Route 53 DNS pointed at the correct origin.
- [ ] Security group / firewall only exposes 80/443 (and 22 to your IP,
      if using EC2).

## Application hardening (already implemented — verify at review time)
- [ ] Rate limiting active (`RATE_LIMIT_ENABLED=true`) — tighter limit on
      `/api/generate-game` than general traffic.
- [ ] Security headers present on every response (`SecurityHeadersMiddleware`).
- [ ] `/docs`, `/redoc`, `/openapi.json` disabled in production.
- [ ] Request ID / Correlation ID present on every response
      (`X-Request-ID` / `X-Correlation-ID` headers).
- [ ] Structured JSON logs (`LOG_FORMAT=json`) shipped to CloudWatch (or
      your log aggregator of choice).
- [ ] Validation Engine rejecting `eval`, `Function()`, `fetch`, external
      scripts, cookie/storage access in every generated game (covered by
      `tests/test_validation_service.py`).
- [ ] Every generation attempt — success or failure — persisted to
      `PromptLogs` with response time, token count, timestamp, user id.

## Data & persistence
- [ ] SQLite file lives on a durable volume (EBS-backed for EC2, EFS for
      App Runner/Beanstalk with >1 instance) — not on ephemeral
      container storage.
- [ ] A backup strategy exists for the SQLite file (e.g. periodic S3
      sync of the volume, or migrate to RDS once traffic justifies it).

## Observability
- [ ] `/api/health/live` wired to the container/orchestrator's liveness
      check (restarts the process if it fails).
- [ ] `/api/health/ready` wired to the load balancer's health check
      (pulls traffic without restarting if the DB is unreachable).
- [ ] `SENTRY_DSN` set (or equivalent) for error monitoring — optional
      but recommended before real user traffic.
- [ ] Access logs include request duration (`X-Process-Time-Ms` /
      `LoggingMiddleware`) for basic performance monitoring; consider
      adding a metrics exporter (e.g. CloudWatch embedded metric format)
      once traffic is non-trivial.

## Resilience
- [ ] Graceful shutdown verified: `docker stop` / a rolling deploy does
      not 502 in-flight requests (gunicorn's `graceful_timeout`, set to
      exceed `GEMINI_TIMEOUT_SECONDS`).
- [ ] Gemini retry/backoff and per-chunk timeout confirmed against a
      throttled/slow response (see `app/services/gemini_service.py`).
- [ ] Validation-failure auto-repair retry confirmed
      (`GEMINI_MAX_VALIDATION_RETRIES`).

## CI/CD
- [ ] `ci.yml` green on `main` (lint, tests, both Docker images build).
- [ ] `deploy.yml` OIDC role scoped to least privilege (see `AWS_SETUP.md`)
      — no long-lived AWS access keys stored in GitHub.
- [ ] Image tags are immutable (`:${{ github.sha }}`) in addition to
      `:latest`, so a bad deploy can be rolled back by tag.

## Pre-launch smoke test
- [ ] Register → login → generate a game → see it in history → favorite
      it → delete it, all through the deployed HTTPS URL.
- [ ] Confirm `curl -I https://api.<domain>/docs` returns 404 (docs
      disabled in production).
- [ ] Confirm response headers include `Strict-Transport-Security`,
      `X-Frame-Options`, `X-Content-Type-Options`.
- [ ] Confirm a request with a stale/garbage JWT returns 401, not 500.
- [ ] Confirm hammering `/api/generate-game` past the configured rate
      limit returns 429, not a crash.
