"""RFC 9457 Problem Details error hierarchy for SENTINEL."""

from __future__ import annotations

from typing import Any


class SentinelError(Exception):
    """Base domain exception mapped to RFC 9457 application/problem+json."""

    status_code: int = 500
    error_type: str = "https://sentinel.example.invalid/errors/internal"
    title: str = "Internal Server Error"

    def __init__(
        self,
        detail: str,
        *,
        status_code: int | None = None,
        error_type: str | None = None,
        title: str | None = None,
        headers: dict[str, str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code
        if error_type is not None:
            self.error_type = error_type
        if title is not None:
            self.title = title
        self.headers = headers or {}
        self.extra = extra or {}


class AuthenticationError(SentinelError):
    status_code = 401
    error_type = "https://sentinel.example.invalid/errors/unauthorized"
    title = "Authentication Failed"


class AuthorizationError(SentinelError):
    status_code = 403
    error_type = "https://sentinel.example.invalid/errors/forbidden"
    title = "Forbidden"


class ResourceNotFoundError(SentinelError):
    status_code = 404
    error_type = "https://sentinel.example.invalid/errors/not-found"
    title = "Resource Not Found"


class ConflictError(SentinelError):
    status_code = 409
    error_type = "https://sentinel.example.invalid/errors/conflict"
    title = "Conflict"


class PayloadTooLargeError(SentinelError):
    status_code = 413
    error_type = "https://sentinel.example.invalid/errors/payload-too-large"
    title = "Payload Too Large"


class ValidationError(SentinelError):
    status_code = 422
    error_type = "https://sentinel.example.invalid/errors/validation-failed"
    title = "Validation Error"


class RateLimitError(SentinelError):
    status_code = 429
    error_type = "https://sentinel.example.invalid/errors/rate-limited"
    title = "Too Many Requests"

    def __init__(self, detail: str, retry_after: int = 60) -> None:
        super().__init__(detail, headers={"Retry-After": str(retry_after)})


class RedactionPipelineError(SentinelError):
    status_code = 500
    error_type = "https://sentinel.example.invalid/errors/redaction-failure"
    title = "Redaction Pipeline Failed (Fail-Closed)"


class CryptoKeyUnavailableError(SentinelError):
    status_code = 500
    error_type = "https://sentinel.example.invalid/errors/crypto-key-unavailable"
    title = "Cryptographic Verification Key Unavailable"
