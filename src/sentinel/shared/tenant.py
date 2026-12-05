"""Tenant-scoped authenticated caller context."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

from sentinel.shared.enums import RoleName


@dataclass(frozen=True, slots=True)
class PrincipalContext:
    """Verified server-side identity bound to exactly one tenant."""

    tenant_id: UUID
    tenant_slug: str
    principal_type: Literal["HUMAN_USER", "API_CREDENTIAL"]
    user_id: UUID | None = None
    credential_id: UUID | None = None
    bound_voice_agent_id: UUID | None = None
    email: str | None = None
    roles: frozenset[str] = field(default_factory=frozenset)
    scopes: frozenset[str] = field(default_factory=frozenset)
    trace_id: str = ""

    def has_any_role(self, *allowed: RoleName | str) -> bool:
        allowed_strs = {r.value if isinstance(r, RoleName) else r for r in allowed}
        return bool(self.roles & allowed_strs)

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes or "admin:*" in self.scopes
