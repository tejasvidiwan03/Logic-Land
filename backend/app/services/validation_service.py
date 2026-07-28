"""
Validation Engine.

Runs generated HTML through a security blocklist (rejecting eval(),
Function(), fetch(), external scripts, cookie/localStorage abuse, etc.)
and a structural allowlist (must contain canvas/script/style, a game
loop, collision detection, score, and restart capability).
"""
import re
from dataclasses import dataclass, field

# (pattern, human-readable reason)
FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    (r"\beval\s*\(", "Use of eval() is forbidden"),
    (r"\bnew\s+Function\s*\(", "Use of the Function() constructor is forbidden"),
    (r"(?<!new\s)\bFunction\s*\(\s*['\"]", "Use of the Function() constructor is forbidden"),
    (r"\bfetch\s*\(", "Network requests via fetch() are forbidden"),
    (r"\bXMLHttpRequest\b", "XMLHttpRequest is forbidden"),
    (r"<script[^>]+src\s*=", "External <script src=...> tags are forbidden"),
    (r"<link[^>]+href\s*=", "External stylesheet <link> tags are forbidden"),
    (r"@import\s", "CSS @import of external resources is forbidden"),
    (r"\bdocument\.cookie\b", "Reading/writing document.cookie is forbidden"),
    (r"\blocalStorage\b", "localStorage access is forbidden"),
    (r"\bsessionStorage\b", "sessionStorage access is forbidden"),
    (r"\bindexedDB\b", "indexedDB access is forbidden"),
    (r"\bwindow\.open\s*\(", "window.open() is forbidden"),
    (r"\btop\.location\b", "Frame-breaking navigation (top.location) is forbidden"),
    (r"\bparent\.location\b", "Frame-breaking navigation (parent.location) is forbidden"),
    (r"<iframe\b", "Nested <iframe> elements are forbidden"),
    (r"\bimportScripts\s*\(", "importScripts() is forbidden"),
    (r"\bnavigator\.sendBeacon\b", "navigator.sendBeacon is forbidden"),
    (r"\bnew\s+WebSocket\s*\(", "WebSocket connections are forbidden"),
    (r"\bnew\s+Worker\s*\(", "Web Workers are forbidden"),
]

REQUIRED_PATTERNS: list[tuple[str, str]] = [
    (r"<canvas\b", "Missing a <canvas> element"),
    (r"<script\b", "Missing an inline <script> block"),
    (r"(<style\b|style\s*=)", "Missing any styling (<style> block or style attribute)"),
    (r"requestAnimationFrame", "Missing a real game loop (requestAnimationFrame)"),
    (r"\bscore\b", "Missing score tracking (no reference to 'score' found)"),
    (r"(restart|reset)\s*\(", "Missing a restart/reset mechanism"),
]

# Any one of these counts as evidence of real collision detection.
COLLISION_PATTERNS = [
    r"\bcollide", r"\bcollision", r"\bintersect", r"Math\.hypot", r"\boverlap",
    r"getBoundingClientRect", r"\.dx\s*\*\s*\.dx|dx\s*\*\s*dx",
]

MAX_DOC_LENGTH = 60_000  # sanity cap; generated single-file games shouldn't exceed this


@dataclass
class ValidationResult:
    is_valid: bool
    violations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _strip_markdown_fences(html: str) -> str:
    """Gemini is instructed not to use fences, but strip them defensively
    if they slip through, so validation checks the real HTML underneath."""
    text = html.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"```\s*$", "", text)
    return text.strip()


def clean_html(html: str) -> str:
    return _strip_markdown_fences(html)


def validate_generated_html(raw_html: str) -> ValidationResult:
    html = clean_html(raw_html)
    violations: list[str] = []
    warnings: list[str] = []

    if not html:
        return ValidationResult(is_valid=False, violations=["Empty response from the model."])

    if len(html) > MAX_DOC_LENGTH:
        warnings.append(f"Generated document is unusually large ({len(html)} chars).")

    if not re.search(r"<!DOCTYPE html>", html, re.IGNORECASE):
        warnings.append("Missing <!DOCTYPE html> declaration.")

    # --- Security blocklist ---
    for pattern, reason in FORBIDDEN_PATTERNS:
        if re.search(pattern, html, re.IGNORECASE):
            violations.append(reason)

    # --- Structural allowlist ---
    for pattern, reason in REQUIRED_PATTERNS:
        if not re.search(pattern, html, re.IGNORECASE):
            violations.append(reason)

    # --- Collision detection heuristic ---
    if not any(re.search(p, html, re.IGNORECASE) for p in COLLISION_PATTERNS):
        violations.append("No recognizable collision detection logic found")

    return ValidationResult(is_valid=len(violations) == 0, violations=violations, warnings=warnings)
