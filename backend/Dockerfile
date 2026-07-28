# ============================================================================
# LogicLand Backend — multi-stage production build
#   Stage 1: install dependencies into a venv (build tools stay out of the
#            final image)
#   Stage 2: minimal runtime image, non-root user, gunicorn+uvicorn workers
# ============================================================================

ARG PYTHON_VERSION=3.12-slim

# ---- Stage 1: builder -------------------------------------------------------
FROM python:${PYTHON_VERSION} AS builder
WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential gcc \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ---- Stage 2: runtime --------------------------------------------------------
FROM python:${PYTHON_VERSION} AS runtime
WORKDIR /app

# Minimal runtime OS deps only (no compilers, no build tools)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && addgroup --system appuser && adduser --system --ingroup appuser appuser

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY . .

# Persistent SQLite lives under /app/data — mount a volume here in
# docker-compose / ECS / EC2 so the database survives container restarts
# and redeploys.
RUN mkdir -p /app/data /app/logs \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Liveness-style healthcheck baked into the image itself (Docker/ECS use
# this directly; App Runner and an ALB use their own HTTP health check
# pointed at the same /api/health/live path instead of this instruction).
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/health/live || exit 1

# gunicorn manages worker processes + graceful shutdown; uvicorn workers
# handle the actual ASGI/async request serving (including SSE streaming).
CMD ["gunicorn", "-c", "gunicorn_conf.py", "app.main:app"]
