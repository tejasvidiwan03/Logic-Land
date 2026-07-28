"""
Orchestrates a single POST /api/generate-game request end to end:

  Prompt Engineering -> Gemini streaming -> Validation Engine -> SQLite

Yields Server-Sent-Event formatted strings the whole way, so the router
can hand this generator straight to a StreamingResponse. Designed to be
consumed via `fetch()` + AbortController on the client (not native
EventSource, since this is a POST with a body) — each line is a normal
SSE "data: {...}\\n\\n" frame that a fetch ReadableStream reader can
parse manually.
"""
import json

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import GeminiAPIError, GenerationTimeoutError, LogicLandError
from app.logging_config import get_logger
from app.models.user import User
from app.services.gemini_service import stream_gemini_response
from app.services.game_service import log_prompt, save_game
from app.services.prompt_engineering import build_repair_prompt, build_user_prompt
from app.services.validation_service import validate_generated_html
from app.utils.timing import Stopwatch
from app.utils.tokens import estimate_tokens

logger = get_logger("orchestrator")


def sse(event_type: str, **data) -> str:
    payload = {"type": event_type, **data}
    return f"data: {json.dumps(payload)}\n\n"


async def generate_game_stream(*, prompt: str, user: User, db: AsyncSession, request: Request):
    max_attempts = max(1, settings.GEMINI_MAX_VALIDATION_RETRIES)
    current_prompt = build_user_prompt(prompt)
    violations: list[str] = []
    sw = Stopwatch()

    for attempt in range(1, max_attempts + 1):
        if await request.is_disconnected():
            logger.info("Client disconnected before attempt %s began.", attempt)
            return

        if attempt > 1:
            yield sse("retry", attempt=attempt, max_attempts=max_attempts, reason=violations)
            current_prompt = build_repair_prompt(prompt, violations)

        yield sse("thinking", message="Contacting Gemini…", attempt=attempt)

        full_text = ""
        try:
            async for chunk_text in stream_gemini_response(current_prompt, request=request):
                full_text += chunk_text
                yield sse("chunk", content=chunk_text)

            if await request.is_disconnected():
                logger.info("Client disconnected mid-stream on attempt %s.", attempt)
                return

        except GenerationTimeoutError as exc:
            elapsed = sw.elapsed_ms()
            await log_prompt(
                db, user_id=user.id, game_id=None, prompt=prompt, generated_code=full_text or None,
                status="timeout", error_message=str(exc), attempt_count=attempt,
                response_time_ms=elapsed, token_count=estimate_tokens(full_text),
            )
            yield sse("error", message=str(exc), code="generation_timeout")
            return

        except GeminiAPIError as exc:
            elapsed = sw.elapsed_ms()
            await log_prompt(
                db, user_id=user.id, game_id=None, prompt=prompt, generated_code=full_text or None,
                status="error", error_message=str(exc), attempt_count=attempt,
                response_time_ms=elapsed, token_count=estimate_tokens(full_text),
            )
            yield sse("error", message=str(exc), code="gemini_api_error")
            return

        except LogicLandError as exc:
            yield sse("error", message=str(exc), code=exc.error_code)
            return

        # --- Validation Engine ---
        result = validate_generated_html(full_text)
        elapsed = sw.elapsed_ms()
        token_count = estimate_tokens(full_text)

        if result.is_valid:
            game = await save_game(
                db, user_id=user.id, prompt=prompt, html_code=full_text,
                model_used=settings.GEMINI_MODEL, token_count=token_count, response_time_ms=elapsed,
            )
            await log_prompt(
                db, user_id=user.id, game_id=game.id, prompt=prompt, generated_code=full_text,
                status="success", error_message=None, attempt_count=attempt,
                response_time_ms=elapsed, token_count=token_count,
            )
            yield sse(
                "done",
                game_id=game.id, title=game.title, kind=game.kind,
                response_time_ms=elapsed, token_count=token_count, attempt=attempt,
                warnings=result.warnings,
            )
            logger.info(
                "Generation succeeded user_id=%s game_id=%s attempt=%s time=%sms tokens=%s",
                user.id, game.id, attempt, elapsed, token_count,
            )
            return

        violations = result.violations
        logger.warning(
            "Validation failed user_id=%s attempt=%s violations=%s", user.id, attempt, violations
        )

        if attempt >= max_attempts:
            await log_prompt(
                db, user_id=user.id, game_id=None, prompt=prompt, generated_code=full_text,
                status="validation_failed", error_message="; ".join(violations), attempt_count=attempt,
                response_time_ms=elapsed, token_count=token_count,
            )
            yield sse(
                "error",
                message="Generated game failed validation after multiple attempts.",
                code="validation_failed", violations=violations,
            )
            return
        # else: loop continues to the repair attempt
