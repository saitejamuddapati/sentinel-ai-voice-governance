"""Tenant-scoped authentication, Argon2id verification, rate limiting, API keys, and user RBAC."""

from __future__ import annotations

import secrets
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import (
    ApiCredential,
    Organization,
    Role,
    User,
    UserRole,
    VoiceAgent,
)
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.modules.identity_access.rbac import ROLE_PERMISSIONS
from sentinel.shared.config import Settings
from sentinel.shared.crypto import (
    create_access_token,
    decode_access_token,
    hash_api_key,
    hash_password,
    verify_password,
)
from sentinel.shared.enums import RoleName
from sentinel.shared.errors import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    RateLimitError,
    ResourceNotFoundError,
    ValidationError,
)
from sentinel.shared.tenant import PrincipalContext

_DUMMY_ARGON2_HASH = hash_password("dummy-constant-time-sentinel-password")
_LOGIN_FAILURES: dict[str, list[float]] = defaultdict(list)
_RATE_WINDOW_SECONDS = 60.0
_MAX_FAILURES_PER_WINDOW = 10


def reset_rate_limiter() -> None:
    """Clear in-memory rate-limit counters (intended for isolated test teardown)."""
    _LOGIN_FAILURES.clear()


def _check_rate_limit(bucket_key: str) -> None:
    now = time.monotonic()
    recent = [ts for ts in _LOGIN_FAILURES[bucket_key] if now - ts < _RATE_WINDOW_SECONDS]
    _LOGIN_FAILURES[bucket_key] = recent
    if len(recent) >= _MAX_FAILURES_PER_WINDOW:
        raise RateLimitError(
            "Too many failed authentication attempts; retry shortly", retry_after=60
        )


def _record_login_failure(bucket_key: str) -> None:
    _LOGIN_FAILURES[bucket_key].append(time.monotonic())


def seed_roles(session: Session) -> dict[str, Role]:
    """Ensure all 6 canonical RBAC roles exist."""
    existing = {r.name: r for r in session.execute(select(Role)).scalars().all()}
    for role_name, perms in ROLE_PERMISSIONS.items():
        if role_name not in existing:
            role = Role(role_id=uuid.uuid4(), name=role_name, permissions={"allow": perms})
            session.add(role)
            existing[role_name] = role
    session.flush()
    return existing


def authenticate_user(
    session: Session,
    settings: Settings,
    *,
    tenant_slug: str,
    email: str,
    password: str,
    trace_id: str = "",
) -> dict[str, Any]:
    """Authenticate human user bound strictly to tenant_slug and return JWT response dict."""
    norm_slug = tenant_slug.strip().lower()
    norm_email = email.strip().lower()
    bucket_key = f"{norm_slug}:{norm_email}"
    _check_rate_limit(bucket_key)

    org = session.execute(
        select(Organization).where(Organization.slug == norm_slug)
    ).scalar_one_or_none()
    if org is None or org.status != "ACTIVE":
        verify_password(password, _DUMMY_ARGON2_HASH)
        _record_login_failure(bucket_key)
        raise AuthenticationError("Invalid tenant slug, email, or password")

    user = session.execute(
        select(User).where(User.tenant_id == org.tenant_id, User.email == norm_email)
    ).scalar_one_or_none()
    if user is None or user.status != "ACTIVE" or not verify_password(password, user.password_hash):
        if user is None:
            verify_password(password, _DUMMY_ARGON2_HASH)
        _record_login_failure(bucket_key)
        raise AuthenticationError("Invalid tenant slug, email, or password")

    _LOGIN_FAILURES.pop(bucket_key, None)

    role_rows = (
        session.execute(
            select(Role.name)
            .join(UserRole, UserRole.role_id == Role.role_id)
            .where(UserRole.tenant_id == org.tenant_id, UserRole.user_id == user.user_id)
        )
        .scalars()
        .all()
    )
    roles = sorted(set(role_rows))

    token = create_access_token(
        settings=settings,
        user_id=user.user_id,
        tenant_id=org.tenant_id,
        tenant_slug=org.slug,
        roles=roles,
        email=user.email,
    )
    record_audit_event(
        session,
        tenant_id=org.tenant_id,
        actor_id=str(user.user_id),
        actor_type="HUMAN_USER",
        event_type="USER_LOGIN_SUCCEEDED",
        entity_type="User",
        entity_id=user.user_id,
        payload_summary={"roles": roles, "tenant_slug": org.slug},
        trace_id=trace_id,
    )
    session.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_access_token_ttl_seconds,
        "tenant_id": str(org.tenant_id),
        "roles": roles,
        "email": user.email,
        "tenant_slug": org.slug,
    }


def verify_bearer_jwt(
    session: Session, settings: Settings, token: str, trace_id: str = ""
) -> PrincipalContext:
    """Validate Bearer JWT and re-verify active user & tenant in PostgreSQL."""
    claims = decode_access_token(token, settings)
    try:
        user_id = uuid.UUID(str(claims["sub"]))
        tenant_id = uuid.UUID(str(claims["tenant_id"]))
    except ValueError as exc:
        raise AuthenticationError("Malformed subject or tenant identifier in token") from exc

    row = session.execute(
        select(User, Organization)
        .join(Organization, Organization.tenant_id == User.tenant_id)
        .where(
            User.tenant_id == tenant_id,
            User.user_id == user_id,
            User.status == "ACTIVE",
            Organization.status == "ACTIVE",
        )
    ).first()
    if row is None:
        raise AuthenticationError("Authenticated user or tenant is inactive or missing")
    user, org = row
    role_rows = (
        session.execute(
            select(Role.name)
            .join(UserRole, UserRole.role_id == Role.role_id)
            .where(UserRole.tenant_id == org.tenant_id, UserRole.user_id == user.user_id)
        )
        .scalars()
        .all()
    )
    roles = frozenset(role_rows)
    return PrincipalContext(
        tenant_id=org.tenant_id,
        tenant_slug=org.slug,
        principal_type="HUMAN_USER",
        user_id=user.user_id,
        email=user.email,
        roles=roles,
        trace_id=trace_id,
    )


def verify_api_key(
    session: Session, settings: Settings, raw_api_key: str, trace_id: str = ""
) -> PrincipalContext:
    """Authenticate integration API credential via keyed HMAC-SHA256 hash lookup."""
    if not raw_api_key or len(raw_api_key) < 16:
        raise AuthenticationError("Missing or malformed API key")
    key_hash = hash_api_key(raw_api_key, settings.api_key_pepper)
    row = session.execute(
        select(ApiCredential, Organization)
        .join(Organization, Organization.tenant_id == ApiCredential.tenant_id)
        .where(
            ApiCredential.key_hash == key_hash,
            ApiCredential.status == "ACTIVE",
            Organization.status == "ACTIVE",
        )
    ).first()
    if row is None:
        raise AuthenticationError("Invalid or revoked API key")
    cred, org = row
    if cred.expires_at is not None and cred.expires_at <= datetime.now(UTC):
        raise AuthenticationError("API key has expired")
    return PrincipalContext(
        tenant_id=org.tenant_id,
        tenant_slug=org.slug,
        principal_type="API_CREDENTIAL",
        credential_id=cred.credential_id,
        bound_voice_agent_id=cred.voice_agent_id,
        scopes=frozenset(cred.scopes),
        trace_id=trace_id,
    )


def create_api_credential(
    session: Session,
    settings: Settings,
    *,
    principal: PrincipalContext,
    scopes: list[str],
    voice_agent_id: uuid.UUID | None = None,
    expires_in_days: int | None = None,
) -> dict[str, Any]:
    """Issue a new hashed integration API key scoped cleanly to tenant."""
    if voice_agent_id is not None:
        agent = session.execute(
            select(VoiceAgent).where(
                VoiceAgent.tenant_id == principal.tenant_id,
                VoiceAgent.voice_agent_id == voice_agent_id,
            )
        ).scalar_one_or_none()
        if agent is None:
            raise ResourceNotFoundError("VoiceAgent not found within tenant")

    raw_secret = f"snt_live_{secrets.token_urlsafe(32)}"
    key_prefix = raw_secret[:14]
    key_hash = hash_api_key(raw_secret, settings.api_key_pepper)
    expires_at = datetime.now(UTC) + timedelta(days=expires_in_days) if expires_in_days else None
    cred = ApiCredential(
        credential_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        voice_agent_id=voice_agent_id,
        key_prefix=key_prefix,
        key_hash=key_hash,
        scopes=scopes,
        status="ACTIVE",
        expires_at=expires_at,
    )
    session.add(cred)
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id),
        actor_type=principal.principal_type,
        event_type="API_CREDENTIAL_CREATED",
        entity_type="ApiCredential",
        entity_id=cred.credential_id,
        payload_summary={"key_prefix": key_prefix, "scopes": scopes},
    )
    session.commit()
    return {
        "credential_id": str(cred.credential_id),
        "api_key": raw_secret,
        "key_prefix": key_prefix,
        "scopes": scopes,
    }


def list_tenant_users(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    """Return cursor-ordered tenant users with assigned RBAC roles."""
    stmt = select(User).where(User.tenant_id == tenant_id)
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (User.created_at < cursor_ts)
            | ((User.created_at == cursor_ts) & (User.user_id < cursor_id))
        )
    stmt = stmt.order_by(desc(User.created_at), desc(User.user_id)).limit(limit + 1)
    users = session.execute(stmt).scalars().all()
    if not users:
        return []
    user_ids = [u.user_id for u in users]
    role_pairs = session.execute(
        select(UserRole.user_id, Role.name)
        .join(Role, Role.role_id == UserRole.role_id)
        .where(UserRole.tenant_id == tenant_id, UserRole.user_id.in_(user_ids))
    ).all()
    roles_by_user: dict[uuid.UUID, list[str]] = defaultdict(list)
    for uid, rname in role_pairs:
        roles_by_user[uid].append(rname)
    return [
        {
            "user_id": u.user_id,
            "tenant_id": u.tenant_id,
            "email": u.email,
            "roles": sorted(roles_by_user[u.user_id]),
            "status": u.status,
            "created_at": u.created_at,
        }
        for u in users
    ]


def create_tenant_user(
    session: Session,
    *,
    principal: PrincipalContext,
    email: str,
    password: str,
    roles: list[str],
) -> dict[str, Any]:
    """Create a tenant-scoped human user and assign validated RBAC roles."""
    norm_email = email.strip().lower()
    existing = session.execute(
        select(User).where(User.tenant_id == principal.tenant_id, User.email == norm_email)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(f"User '{norm_email}' already exists in tenant")

    role_map = seed_roles(session)
    valid_role_names = set(ROLE_PERMISSIONS.keys())
    unknown = set(roles) - valid_role_names
    if unknown:
        raise ValidationError(f"Unsupported role(s): {sorted(unknown)}")
    if RoleName.PLATFORM_ADMIN.value in roles and not principal.has_any_role(
        RoleName.PLATFORM_ADMIN
    ):
        raise AuthorizationError("Only PlatformAdmin may grant PlatformAdmin role")

    user = User(
        user_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        email=norm_email,
        password_hash=hash_password(password),
        status="ACTIVE",
    )
    session.add(user)
    session.flush()
    for rname in sorted(set(roles)):
        session.add(
            UserRole(
                user_id=user.user_id,
                role_id=role_map[rname].role_id,
                tenant_id=principal.tenant_id,
            )
        )
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id),
        actor_type=principal.principal_type,
        event_type="USER_CREATED",
        entity_type="User",
        entity_id=user.user_id,
        payload_summary={"roles": sorted(set(roles))},
    )
    session.commit()
    return {
        "user_id": user.user_id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "roles": sorted(set(roles)),
        "status": user.status,
        "created_at": user.created_at,
    }


def update_tenant_user_roles(
    session: Session,
    *,
    principal: PrincipalContext,
    target_user_id: uuid.UUID,
    roles: list[str] | None,
    status: str | None,
) -> dict[str, Any]:
    """Update roles/status for a tenant user with self-demotion guard."""
    user = session.execute(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.user_id == target_user_id,
        )
    ).scalar_one_or_none()
    if user is None:
        raise ResourceNotFoundError("User not found in tenant")

    if principal.user_id == target_user_id:
        if status == "DISABLED":
            raise AuthorizationError("Admins cannot disable their own account")
        if roles is not None and not (
            {RoleName.ORG_ADMIN.value, RoleName.PLATFORM_ADMIN.value} & set(roles)
        ):
            raise AuthorizationError("Admins cannot self-revoke all administrative roles")

    if status is not None:
        if status not in {"ACTIVE", "DISABLED"}:
            raise ValidationError("Invalid user status")
        user.status = status

    role_map = seed_roles(session)
    if roles is not None:
        if not roles:
            raise ValidationError("At least one role is required")
        unknown = set(roles) - set(ROLE_PERMISSIONS.keys())
        if unknown:
            raise ValidationError(f"Unsupported role(s): {sorted(unknown)}")
        if RoleName.PLATFORM_ADMIN.value in roles and not principal.has_any_role(
            RoleName.PLATFORM_ADMIN
        ):
            raise AuthorizationError("Only PlatformAdmin may assign PlatformAdmin role")

        current_links = (
            session.execute(
                select(UserRole).where(
                    UserRole.tenant_id == principal.tenant_id,
                    UserRole.user_id == user.user_id,
                )
            )
            .scalars()
            .all()
        )
        for link in current_links:
            session.delete(link)
        session.flush()
        for rname in sorted(set(roles)):
            session.add(
                UserRole(
                    user_id=user.user_id,
                    role_id=role_map[rname].role_id,
                    tenant_id=principal.tenant_id,
                )
            )

    assigned = sorted(
        session.execute(
            select(Role.name)
            .join(UserRole, UserRole.role_id == Role.role_id)
            .where(UserRole.tenant_id == principal.tenant_id, UserRole.user_id == user.user_id)
        )
        .scalars()
        .all()
    )
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id),
        actor_type=principal.principal_type,
        event_type="USER_ROLES_UPDATED",
        entity_type="User",
        entity_id=user.user_id,
        payload_summary={"roles": assigned, "status": user.status},
    )
    session.commit()
    return {
        "user_id": user.user_id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "roles": assigned,
        "status": user.status,
        "created_at": user.created_at,
    }


WORKSPACE_AUTHORITY_PROFILES: dict[str, tuple[str, ...]] = {
    "WORKSPACE_OWNER": (
        RoleName.PLATFORM_ADMIN.value,
        RoleName.ORG_ADMIN.value,
        RoleName.COMPLIANCE_ADMIN.value,
        RoleName.SAFETY_REVIEWER.value,
        RoleName.AUDITOR.value,
        RoleName.INTEGRATION_DEV.value,
    ),
    "COMPLIANCE_LEAD": (
        RoleName.ORG_ADMIN.value,
        RoleName.COMPLIANCE_ADMIN.value,
        RoleName.SAFETY_REVIEWER.value,
        RoleName.AUDITOR.value,
    ),
    "INTEGRATION_ENGINEER": (
        RoleName.ORG_ADMIN.value,
        RoleName.INTEGRATION_DEV.value,
        RoleName.AUDITOR.value,
    ),
}


def register_isolated_workspace(
    session: Session,
    settings: Settings,
    *,
    organization_name: str,
    tenant_slug: str,
    email: str,
    password: str,
    authority_profile: str = "WORKSPACE_OWNER",
    trace_id: str = "",
) -> tuple[dict[str, Any], PrincipalContext]:
    """Create a brand-new isolated tenant workspace and issue its owner's JWT.

    Never joins or escalates roles inside an existing tenant (fails 409 if slug exists).
    """
    from sentinel.modules.tenant_management.service import create_organization

    norm_email = email.strip().lower()
    if "@" not in norm_email or " " in norm_email:
        raise ValidationError("A valid email address is required")
    if authority_profile not in WORKSPACE_AUTHORITY_PROFILES:
        raise ValidationError(
            f"Unsupported authority_profile '{authority_profile}'. "
            f"Choose one of: {sorted(WORKSPACE_AUTHORITY_PROFILES)}"
        )

    org = create_organization(session, name=organization_name, slug=tenant_slug)
    role_map = seed_roles(session)
    roles = sorted(WORKSPACE_AUTHORITY_PROFILES[authority_profile])

    user = User(
        user_id=uuid.uuid4(),
        tenant_id=org.tenant_id,
        email=norm_email,
        password_hash=hash_password(password),
        status="ACTIVE",
    )
    session.add(user)
    session.flush()
    for rname in roles:
        session.add(
            UserRole(
                user_id=user.user_id,
                role_id=role_map[rname].role_id,
                tenant_id=org.tenant_id,
            )
        )

    token = create_access_token(
        settings=settings,
        user_id=user.user_id,
        tenant_id=org.tenant_id,
        tenant_slug=org.slug,
        roles=roles,
        email=user.email,
    )
    record_audit_event(
        session,
        tenant_id=org.tenant_id,
        actor_id=str(user.user_id),
        actor_type="HUMAN_USER",
        event_type="WORKSPACE_REGISTERED",
        entity_type="Organization",
        entity_id=org.tenant_id,
        payload_summary={
            "tenant_slug": org.slug,
            "authority_profile": authority_profile,
            "roles": roles,
        },
        trace_id=trace_id,
    )
    session.commit()

    principal = PrincipalContext(
        tenant_id=org.tenant_id,
        tenant_slug=org.slug,
        principal_type="HUMAN_USER",
        user_id=user.user_id,
        email=user.email,
        roles=frozenset(roles),
        trace_id=trace_id,
    )
    return (
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.jwt_access_token_ttl_seconds,
            "tenant_id": str(org.tenant_id),
            "roles": roles,
            "email": user.email,
            "tenant_slug": org.slug,
        },
        principal,
    )
