"""Fail-closed PII detection, 7-surface redaction, and >=128-bit identifier tokenization."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal, Protocol
from uuid import UUID

from sentinel.shared.crypto import IdTokenKeyring
from sentinel.shared.errors import RedactionPipelineError, ValidationError

_MAX_JSON_DEPTH = 16
_MAX_JSON_KEYS = 500

# Verhoeff tables for official UIDAI Aadhaar checksum validation
_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def is_valid_verhoeff(digits: str) -> bool:
    """Validate Aadhaar 12-digit Verhoeff checksum."""
    if len(digits) != 12 or not digits.isdigit() or digits[0] in {"0", "1"}:
        return False
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(ch)]]
    return c == 0


def is_valid_luhn(digits: str) -> bool:
    """Validate 13-19 digit payment card number with Luhn checksum."""
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        val = int(ch)
        if idx % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


_RE_SECRET = re.compile(
    r"(?:Bearer\s+[A-Za-z0-9\-._~+/]+=*|snt_live_[A-Za-z0-9_-]{8,}|sk-[A-Za-z0-9_-]{12,})"
)
_RE_PAN = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
_RE_IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
_RE_AADHAAR = re.compile(r"\b([2-9][0-9]{3}[\s-]?[0-9]{4}[\s-]?[0-9]{4})\b")
_RE_CARD = re.compile(r"\b(\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{1,7})\b")
_RE_OTP = re.compile(r"(?i)\b(?:otp|pin|cvv|mpin)\s*(?:is|=|:|-)?\s*([0-9]{3,8})\b")
_RE_ACCOUNT = re.compile(
    r"(?i)\b(?:account|acct|a/c|loan[_\s]?id)\s*(?:no|num|number|id)?\s*(?:is|=|:|-)?\s*([0-9]{9,18})\b"
)
_RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_RE_UPI = re.compile(
    r"\b[a-zA-Z0-9._-]{2,}@(?:okaxis|okhdfcbank|okicici|oksbi|ybl|paytm|upi|ibl|axl|apl)\b",
    re.IGNORECASE,
)
_RE_PHONE = re.compile(
    r"(?<!\d)(?:\+?91[\s-]?[6-9]\d{9}|\+1[\s-]?\d{3}[\s-]?\d{3}[\s-]?\d{4})(?!\d)"
)
_RE_ID_SUSPECT_DIGITS = re.compile(r"\d{8,}")

_SENSITIVE_FIELD_KEYS = {
    "otp",
    "pin",
    "mpin",
    "cvv",
    "password",
    "secret",
    "token",
    "api_key",
    "pan",
    "pan_number",
    "aadhaar",
    "aadhaar_number",
    "ssn",
    "card_number",
    "account_number",
    "customer_phone",
    "phone",
    "email",
    "raw_content",
}


@dataclass(frozen=True, slots=True)
class RedactionSpan:
    start: int
    end: int
    entity_type: str
    replacement: str


@dataclass(frozen=True, slots=True)
class TextRedactionResult:
    redacted_text: str
    entities_detected: list[dict[str, Any]]


class PiiDetectorPort(Protocol):
    """Port abstraction allowing deterministic core or Presidio/spaCy adapter."""

    def redact_text(self, text: str) -> TextRedactionResult: ...

    def redact_json(
        self, data: Any, *, _depth: int = 0, _counter: list[int] | None = None
    ) -> Any: ...

    def contains_pii(self, text: str) -> bool: ...


class DeterministicFsiPiiDetector:
    """Deterministic zero-network FSI & Indian/global PII & credential redactor."""

    def find_spans(self, text: str) -> list[RedactionSpan]:
        spans: list[RedactionSpan] = []

        def _add(start: int, end: int, etype: str, token: str) -> None:
            spans.append(RedactionSpan(start=start, end=end, entity_type=etype, replacement=token))

        for m in _RE_SECRET.finditer(text):
            _add(m.start(), m.end(), "SECRET", "[PII_SECRET]")
        for m in _RE_PAN.finditer(text):
            _add(m.start(), m.end(), "PAN", "[PII_PAN]")
        for m in _RE_IFSC.finditer(text):
            _add(m.start(), m.end(), "IFSC", "[PII_IFSC]")
        for m in _RE_AADHAAR.finditer(text):
            digits = re.sub(r"\D", "", m.group(1))
            if is_valid_verhoeff(digits) or "aadhaar" in text.lower():
                _add(m.start(), m.end(), "AADHAAR", "[PII_AADHAAR]")
        for m in _RE_CARD.finditer(text):
            digits = re.sub(r"\D", "", m.group(1))
            if is_valid_luhn(digits):
                _add(m.start(), m.end(), "PAYMENT_CARD", "[PII_CARD]")
        for m in _RE_OTP.finditer(text):
            _add(m.start(1), m.end(1), "OTP_OR_CVV", "[PII_OTP]")
        for m in _RE_ACCOUNT.finditer(text):
            _add(m.start(1), m.end(1), "BANK_ACCOUNT", "[PII_ACCOUNT]")
        for m in _RE_UPI.finditer(text):
            _add(m.start(), m.end(), "UPI_ID", "[PII_UPI]")
        for m in _RE_EMAIL.finditer(text):
            _add(m.start(), m.end(), "EMAIL", "[PII_EMAIL]")
        for m in _RE_PHONE.finditer(text):
            _add(m.start(), m.end(), "PHONE", "[PII_PHONE]")

        if not spans:
            return []

        # Resolve overlapping spans deterministically (earliest start, longest end wins)
        spans.sort(key=lambda s: (s.start, -(s.end - s.start)))
        merged: list[RedactionSpan] = []
        last_end = -1
        for sp in spans:
            if sp.start >= last_end:
                merged.append(sp)
                last_end = sp.end
        return merged

    def contains_pii(self, text: str) -> bool:
        return bool(self.find_spans(text)) or bool(_RE_ID_SUSPECT_DIGITS.search(text))

    def redact_text(self, text: str) -> TextRedactionResult:
        try:
            spans = self.find_spans(text)
            if not spans:
                return TextRedactionResult(redacted_text=text, entities_detected=[])
            chars = list(text)
            counts: dict[str, int] = {}
            for sp in reversed(spans):
                chars[sp.start : sp.end] = list(sp.replacement)
                counts[sp.entity_type] = counts.get(sp.entity_type, 0) + 1
            entities = [
                {"entity_type": etype, "count": count} for etype, count in sorted(counts.items())
            ]
            return TextRedactionResult(redacted_text="".join(chars), entities_detected=entities)
        except Exception as exc:
            raise RedactionPipelineError("Fail-closed error during text redaction") from exc

    def redact_json(self, data: Any, *, _depth: int = 0, _counter: list[int] | None = None) -> Any:
        if _depth > _MAX_JSON_DEPTH:
            raise ValidationError("JSON structure exceeds maximum nesting depth of 16")
        if _counter is None:
            _counter = [0]

        if isinstance(data, dict):
            _counter[0] += len(data)
            if _counter[0] > _MAX_JSON_KEYS:
                raise ValidationError("JSON payload exceeds maximum key limit of 500")
            out: dict[str, Any] = {}
            for k, v in data.items():
                key_str = str(k)
                if key_str.lower() in _SENSITIVE_FIELD_KEYS:
                    out[key_str] = "[REDACTED_SENSITIVE_FIELD]"
                else:
                    out[key_str] = self.redact_json(v, _depth=_depth + 1, _counter=_counter)
            return out
        if isinstance(data, list):
            if len(data) > _MAX_JSON_KEYS:
                raise ValidationError("JSON list exceeds maximum element limit of 500")
            return [self.redact_json(item, _depth=_depth + 1, _counter=_counter) for item in data]
        if isinstance(data, str):
            return self.redact_text(data).redacted_text
        return data


def protect_external_identifier(
    detector: PiiDetectorPort,
    id_keyring: IdTokenKeyring,
    *,
    tenant_id: UUID,
    prefix: Literal["extcall", "extturn", "extact"],
    raw_identifier: str,
) -> tuple[str, str | None]:
    """Scan external ID for PII/phone/account digits and tokenize via >=128-bit keyring if found."""
    if not raw_identifier or len(raw_identifier) > 128:
        raise ValidationError(f"Invalid external identifier length for {prefix}")
    if detector.contains_pii(raw_identifier):
        token = id_keyring.tokenize_active(tenant_id, prefix, raw_identifier)
        return token, id_keyring.active_key_id
    return raw_identifier, None
