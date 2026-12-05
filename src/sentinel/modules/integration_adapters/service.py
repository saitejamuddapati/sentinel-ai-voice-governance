"""Vendor-neutral adapters transforming raw REST/batch/CLI records to canonical ingest shape."""

from __future__ import annotations

from typing import Any

from sentinel.shared.errors import ValidationError


def normalize_ingest_payload(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize supported ingest shapes into canonical SENTINEL call/turns/agent_actions."""
    if not isinstance(raw_payload, dict):
        raise ValidationError("Ingest payload must be a JSON object")
    if "call" in raw_payload and "turns" in raw_payload:
        return raw_payload
    raise ValidationError("Payload must provide 'call' and 'turns' objects")
