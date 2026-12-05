"""PII-, secret-, and hash-scrubbed structlog logging configuration with trace context."""

from __future__ import annotations

import logging
import re
from collections.abc import MutableMapping
from contextvars import ContextVar
from typing import Any

import structlog

_TRACE_ID_CTX: ContextVar[str] = ContextVar("sentinel_trace_id", default="")
_TENANT_ID_CTX: ContextVar[str] = ContextVar("sentinel_tenant_id", default="")

_FORBIDDEN_LOG_KEYS = {
    "password",
    "password_hash",
    "api_key",
    "plaintext_api_key",
    "jwt_signing_key",
    "api_key_pepper",
    "raw_content",
    "raw_payload",
    "raw_content_sha256",
    "raw_content_hmac",
    "normalized_content_hmac",
    "payload_hmac",
    "event_signature",
    "secret",
    "key_b64",
    "authorization",
}

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
_AADHAAR_RE = re.compile(r"\b[2-9][0-9]{3}[\s-]?[0-9]{4}[\s-]?[0-9]{4}\b")
_LONG_DIGITS_RE = re.compile(r"\b\d{10,19}\b")


def set_log_context(*, trace_id: str | None = None, tenant_id: str | None = None) -> None:
    if trace_id is not None:
        _TRACE_ID_CTX.set(trace_id)
    if tenant_id is not None:
        _TENANT_ID_CTX.set(tenant_id)


def get_trace_id() -> str:
    return _TRACE_ID_CTX.get()


def _scrub_string(value: str) -> str:
    value = _EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    value = _PAN_RE.sub("[REDACTED_PAN]", value)
    value = _AADHAAR_RE.sub("[REDACTED_AADHAAR]", value)
    value = _LONG_DIGITS_RE.sub("[REDACTED_NUMBER]", value)
    return value


def _scrub_value(val: Any, key_name: str = "") -> Any:
    if key_name.lower() in _FORBIDDEN_LOG_KEYS:
        return "[REDACTED_SECRET_OR_DIGEST]"
    if isinstance(val, str):
        return _scrub_string(val)
    if isinstance(val, dict):
        return {k: _scrub_value(v, str(k)) for k, v in val.items()}
    if isinstance(val, list):
        return [_scrub_value(item) for item in val]
    return val


def _scrub_event_dict(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    trace_id = _TRACE_ID_CTX.get()
    tenant_id = _TENANT_ID_CTX.get()
    if trace_id and "trace_id" not in event_dict:
        event_dict["trace_id"] = trace_id
    if tenant_id and "tenant_id" not in event_dict:
        event_dict["tenant_id"] = tenant_id
    return {k: _scrub_value(v, str(k)) for k, v in event_dict.items()}


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structlog JSON logging with automatic PII and digest scrubbing."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.stdlib.add_log_level,
            _scrub_event_dict,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "sentinel") -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)  # type: ignore[no-any-return]
