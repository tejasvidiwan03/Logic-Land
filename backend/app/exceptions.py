"""Custom application exceptions, translated to HTTP responses by the
handlers registered in app/middleware/error_handler.py."""


class LogicLandError(Exception):
    """Base class for all app-specific errors."""
    status_code = 500
    error_code = "internal_error"

    def __init__(self, message: str | None = None):
        self.message = message or "Something went wrong."
        super().__init__(self.message)


class InvalidCredentialsError(LogicLandError):
    status_code = 401
    error_code = "invalid_credentials"


class UserAlreadyExistsError(LogicLandError):
    status_code = 409
    error_code = "user_already_exists"


class NotAuthenticatedError(LogicLandError):
    status_code = 401
    error_code = "not_authenticated"


class ResourceNotFoundError(LogicLandError):
    status_code = 404
    error_code = "not_found"


class GenerationTimeoutError(LogicLandError):
    status_code = 504
    error_code = "generation_timeout"


class GeminiAPIError(LogicLandError):
    status_code = 502
    error_code = "gemini_api_error"


class ValidationFailedError(LogicLandError):
    status_code = 422
    error_code = "validation_failed"

    def __init__(self, message: str, violations: list[str] | None = None):
        super().__init__(message)
        self.violations = violations or []
