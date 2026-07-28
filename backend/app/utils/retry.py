"""A small async retry decorator with exponential backoff.

Used to retry the *initial* connection to the Gemini API (auth errors,
rate limits, transient network failures) before any streaming has begun.
We deliberately do NOT retry mid-stream — once tokens have started
flowing to the client, a failure is surfaced as an error event instead,
so the client never sees duplicated/partial-then-restarted content.
"""
import asyncio
import functools
from collections.abc import Callable

from app.logging_config import get_logger

logger = get_logger("retry")


def async_retry(max_attempts: int = 3, base_delay: float = 1.5, exceptions: tuple = (Exception,)):
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            attempt = 0
            last_exc: Exception | None = None
            while attempt < max_attempts:
                attempt += 1
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:  # noqa: BLE001
                    last_exc = exc
                    if attempt >= max_attempts:
                        logger.error(
                            "%s failed after %s attempt(s): %s", func.__name__, attempt, exc
                        )
                        raise
                    delay = base_delay * (2 ** (attempt - 1))
                    logger.warning(
                        "%s attempt %s/%s failed (%s). Retrying in %.1fs...",
                        func.__name__, attempt, max_attempts, exc, delay,
                    )
                    await asyncio.sleep(delay)
            if last_exc:
                raise last_exc
        return wrapper
    return decorator
