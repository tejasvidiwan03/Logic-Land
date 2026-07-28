"""
Central logging configuration.

Two output formats are supported via LOG_FORMAT:
  - "text": human-readable, good for local dev (`docker compose logs -f`)
  - "json": one JSON object per line, good for CloudWatch Logs / any log
    aggregator that parses structured logs

Every log record automatically gets `request_id` and `correlation_id`
fields (from app.middleware.request_context's contextvars) so log lines
from the same HTTP request can be grepped/joined together, even across
services, without passing IDs through every function signature.
"""
import json
import logging
import logging.handlers
import os

from app.config import settings

TEXT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | rid=%(request_id)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class RequestContextFilter(logging.Filter):
    """Injects request_id / correlation_id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            from app.middleware.request_context import correlation_id_ctx, request_id_ctx
            record.request_id = request_id_ctx.get()
            record.correlation_id = correlation_id_ctx.get()
        except Exception:  # noqa: BLE001 — logging must never raise
            record.request_id = "-"
            record.correlation_id = "-"
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, DATE_FORMAT),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
            "correlation_id": getattr(record, "correlation_id", "-"),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def setup_logging() -> None:
    log_dir = os.path.dirname(settings.LOG_FILE) or "."
    os.makedirs(log_dir, exist_ok=True)

    root_logger = logging.getLogger("logicland")
    root_logger.setLevel(settings.LOG_LEVEL.upper())
    root_logger.propagate = False

    if root_logger.handlers:
        return  # avoid duplicate handlers on reload

    formatter = JsonFormatter() if settings.LOG_FORMAT.lower() == "json" else logging.Formatter(
        TEXT_FORMAT, datefmt=DATE_FORMAT
    )
    context_filter = RequestContextFilter()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(context_filter)
    root_logger.addHandler(console_handler)

    file_handler = logging.handlers.RotatingFileHandler(
        settings.LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(context_filter)
    root_logger.addHandler(file_handler)

    # Tame noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"logicland.{name}")
