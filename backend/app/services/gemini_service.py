"""
Streaming Engine: talks to Google Gemini and yields text chunks as they
arrive. Handles connection-time retries, request timeouts, and detects
client disconnects (AbortController on the frontend) so we stop pulling
tokens from Gemini as soon as the caller walks away.
"""
import asyncio
from collections.abc import AsyncIterator

import google.generativeai as genai
from fastapi import Request

from app.config import settings
from app.exceptions import GeminiAPIError, GenerationTimeoutError
from app.logging_config import get_logger
from app.services.prompt_engineering import SYSTEM_PROMPT
from app.utils.retry import async_retry

logger = get_logger("gemini")

_configured = False


def _ensure_configured() -> None:
    global _configured
    if not _configured:
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY is not set — generation calls will fail.")
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _configured = True


def _build_model() -> genai.GenerativeModel:
    _ensure_configured()
    return genai.GenerativeModel(
        model_name=settings.GEMINI_MODEL,
        system_instruction=SYSTEM_PROMPT,
        generation_config={
            "temperature": 0.6,
            "top_p": 0.9,
            "max_output_tokens": 4096,
        },
    )


@async_retry(
    max_attempts=settings.GEMINI_MAX_RETRIES,
    base_delay=settings.GEMINI_RETRY_BASE_DELAY,
    exceptions=(Exception,),
)
async def _open_stream(model: genai.GenerativeModel, user_prompt: str):
    """Opens the streaming call to Gemini. Retried on transient failures
    (auth hiccups, rate limits, network errors) since nothing has been
    sent to the client yet at this point."""
    return await model.generate_content_async(user_prompt, stream=True)


async def stream_gemini_response(user_prompt: str, request: Request | None = None) -> AsyncIterator[str]:
    """Async generator yielding text chunks from Gemini as they stream in.

    - Applies an overall timeout via GEMINI_TIMEOUT_SECONDS.
    - Retries the *connection* step (via _open_stream) on failure.
    - Stops early (without raising) if the client disconnects.
    """
    model = _build_model()

    try:
        stream = await asyncio.wait_for(
            _open_stream(model, user_prompt),
            timeout=settings.GEMINI_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError as exc:
        raise GenerationTimeoutError("Gemini did not respond in time.") from exc
    except Exception as exc:  # noqa: BLE001
        raise GeminiAPIError(f"Gemini API request failed: {exc}") from exc

    stream_iter = stream.__aiter__()
    while True:
        if request is not None and await request.is_disconnected():
            logger.info("Client disconnected — aborting Gemini stream early.")
            return
        try:
            # Per-chunk timeout: if Gemini stalls mid-stream for longer than
            # the configured window, treat it as a timeout rather than
            # hanging the connection open indefinitely.
            chunk = await asyncio.wait_for(stream_iter.__anext__(), timeout=settings.GEMINI_TIMEOUT_SECONDS)
        except StopAsyncIteration:
            return
        except asyncio.TimeoutError as exc:
            raise GenerationTimeoutError("Gemini stopped responding mid-stream.") from exc
        except Exception as exc:  # noqa: BLE001
            raise GeminiAPIError(f"Gemini streaming failed mid-response: {exc}") from exc

        text = getattr(chunk, "text", None)
        if text:
            yield text
