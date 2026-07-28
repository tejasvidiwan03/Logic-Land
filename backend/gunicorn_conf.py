"""Gunicorn config for production ASGI serving (gunicorn + uvicorn workers).

Runs multiple worker processes for real concurrency/throughput and gives
us a battle-tested graceful-shutdown implementation for free (SIGTERM ->
stop accepting new connections -> wait up to `graceful_timeout` for
in-flight requests -> SIGKILL stragglers).
"""
import multiprocessing
import os

bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"
worker_class = "uvicorn.workers.UvicornWorker"
workers = int(os.getenv("WEB_CONCURRENCY", max(2, (multiprocessing.cpu_count() * 2) + 1)))

timeout = int(os.getenv("GUNICORN_TIMEOUT", "75"))  # > GEMINI_TIMEOUT_SECONDS so long streams aren't killed mid-flight
graceful_timeout = int(os.getenv("GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS", "30"))
keepalive = 5

accesslog = "-"   # stdout — captured by Docker/CloudWatch, not a separate file
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info").lower()

# Trust X-Forwarded-* from the front proxy (ALB / CloudFront / nginx). In a
# real deployment, narrow this from "*" to your load balancer's actual CIDR.
forwarded_allow_ips = os.getenv("GUNICORN_FORWARDED_ALLOW_IPS", "*")

proc_name = "logicland-api"
max_requests = 2000        # recycle workers periodically to bound memory growth
max_requests_jitter = 200
