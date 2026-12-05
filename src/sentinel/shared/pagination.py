"""Opaque keyset cursor pagination utilities."""

from __future__ import annotations

import base64
import json
from datetime import datetime
from uuid import UUID

from sentinel.shared.errors import ValidationError


def encode_cursor(created_at: datetime, item_id: UUID) -> str:
    """Encode a deterministic descending keyset cursor."""
    payload = {"t": created_at.isoformat(), "id": str(item_id)}
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    """Decode and validate keyset pagination cursor."""
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        ts = datetime.fromisoformat(data["t"])
        item_id = UUID(data["id"])
        return ts, item_id
    except Exception as exc:
        raise ValidationError("Invalid pagination cursor") from exc
