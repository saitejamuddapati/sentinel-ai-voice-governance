"""FastAPI authentication and RBAC/scope enforcement dependencies."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.session import get_db_session
from sentinel.modules.identity_access.service import verify_api_key, verify_bearer_jwt
from sentinel.observability.logging import set_log_context
from sentinel.shared.config import Settings, get_settings
from sentinel.shared.enums import RoleName
from sentinel.shared.errors import AuthenticationError, AuthorizationError
from sentinel.shared.tenant import PrincipalContext


def get_current_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    x_sentinel_api_key: str | None = Header(default=None),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PrincipalContext:
    """Resolve authenticated JWT or API Key principal bound strictly to one tenant."""
    trace_id = getattr(request.state, "trace_id", "")
    if x_sentinel_api_key:
        principal = verify_api_key(session, settings, x_sentinel_api_key, trace_id=trace_id)
    elif authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        principal = verify_bearer_jwt(session, settings, token, trace_id=trace_id)
    else:
        raise AuthenticationError("Missing Bearer token or X-Sentinel-Api-Key header")

    set_log_context(trace_id=trace_id, tenant_id=str(principal.tenant_id))
    return principal


def require_human_roles(*allowed_roles: RoleName) -> Callable[[PrincipalContext], PrincipalContext]:
    """Dependency requiring HUMAN_USER JWT with one of the specified roles."""

    def _guard(principal: PrincipalContext = Depends(get_current_principal)) -> PrincipalContext:
        if principal.principal_type != "HUMAN_USER":
            raise AuthorizationError("Endpoint requires authenticated human user role")
        if not principal.has_any_role(*allowed_roles):
            raise AuthorizationError("Insufficient role permissions for requested operation")
        return principal

    return _guard


def require_ingest_principal(
    principal: PrincipalContext = Depends(get_current_principal),
) -> PrincipalContext:
    """Allow scoped API credentials or IntegrationDev/OrgAdmin/PlatformAdmin human users."""
    if principal.principal_type == "API_CREDENTIAL":
        if not (principal.has_scope("calls:ingest") or principal.has_scope("calls:write")):
            raise AuthorizationError("API credential lacks 'calls:ingest' scope")
        return principal
    if not principal.has_any_role(
        RoleName.PLATFORM_ADMIN,
        RoleName.ORG_ADMIN,
        RoleName.INTEGRATION_DEV,
    ):
        raise AuthorizationError("User role is not permitted to ingest conversation calls")
    return principal
