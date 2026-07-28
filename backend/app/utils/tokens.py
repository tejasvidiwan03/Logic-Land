"""Very rough token estimator, used as a fallback when the Gemini SDK
response doesn't expose exact usage_metadata (e.g. mid-stream chunks)."""


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    # ~4 characters per token is a commonly used rough heuristic for
    # English/code text; good enough for logging/analytics purposes.
    return max(1, len(text) // 4)
