"""Shared PostgreSQL fixtures, isolated per-test tenants, and Ed25519 test helpers."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from sentinel.api.app import create_app
from sentinel.datasets.generator import get_synthetic_ed25519_keypair
from sentinel.infrastructure.db.models import Organization, User, UserRole
from sentinel.infrastructure.db.session import get_session_factory
from sentinel.modules.identity_access.rbac import ROLE_PERMISSIONS
from sentinel.modules.identity_access.service import reset_rate_limiter, seed_roles
from sentinel.modules.policy_management.service import seed_starter_policies
from sentinel.modules.tenant_management.service import create_organization
from sentinel.modules.voice_agent_registry.service import register_signing_key, register_voice_agent
from sentinel.shared.config import Settings, get_settings
from sentinel.shared.crypto import hash_password
from sentinel.shared.enums import RoleName
from sentinel.shared.tenant import PrincipalContext


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session")
def db_session_factory(test_settings: Settings) -> sessionmaker[Session]:
    return get_session_factory(test_settings.database_url)


@pytest.fixture()
def db_session(db_session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    session = db_session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(autouse=True)
def _clear_rate_limit() -> Generator[None, None, None]:
    reset_rate_limiter()
    yield
    reset_rate_limiter()


@pytest.fixture()
def api_client() -> TestClient:
    app = create_app(get_settings())
    return TestClient(app)


def provision_isolated_tenant(
    session: Session,
    *,
    slug_prefix: str = "test-tenant",
    activate_policies: bool = True,
) -> dict[str, object]:
    """Create a fresh isolated tenant with all 6 roles, voice agents, Ed25519 key, & policies."""
    role_map = seed_roles(session)
    slug = f"{slug_prefix}-{uuid.uuid4().hex[:8]}"
    org: Organization = create_organization(session, name=f"Tenant {slug}", slug=slug)
    password = "TestPassword#2026"
    pw_hash = hash_password(password)

    users: dict[str, User] = {}
    for role_name in ROLE_PERMISSIONS:
        user = User(
            user_id=uuid.uuid4(),
            tenant_id=org.tenant_id,
            email=f"{role_name.lower()}@{slug}.invalid",
            password_hash=pw_hash,
            status="ACTIVE",
        )
        session.add(user)
        session.flush()
        session.add(
            UserRole(
                user_id=user.user_id,
                role_id=role_map[role_name].role_id,
                tenant_id=org.tenant_id,
            )
        )
        users[role_name] = user
    session.commit()

    admin = users[RoleName.PLATFORM_ADMIN.value]
    principal = PrincipalContext(
        tenant_id=org.tenant_id,
        tenant_slug=org.slug,
        principal_type="HUMAN_USER",
        user_id=admin.user_id,
        email=admin.email,
        roles=frozenset({RoleName.PLATFORM_ADMIN.value}),
    )

    policies = seed_starter_policies(session, principal=principal, activate=activate_policies)
    priv_key, pub_b64 = get_synthetic_ed25519_keypair()

    agent_lending = register_voice_agent(
        session,
        principal=principal,
        external_agent_key="yuvoice-lending-bot-01",
        name="Test Lending Agent",
        domain="lending",
        allowed_tool_catalog=[
            "check_balance",
            "verify_kyc_status",
            "waive_late_fee",
            "create_support_ticket",
            "schedule_callback",
        ],
    )
    agent_collections = register_voice_agent(
        session,
        principal=principal,
        external_agent_key="yuvoice-collections-bot-01",
        name="Test Collections Agent",
        domain="collections",
        allowed_tool_catalog=["check_balance", "schedule_callback", "create_support_ticket"],
    )
    signing_key = register_signing_key(
        session,
        principal=principal,
        key_id="synth-ed25519-v1",
        public_key=pub_b64,
        valid_from=datetime.now(UTC) - timedelta(days=2),
    )

    return {
        "org": org,
        "slug": slug,
        "password": password,
        "users": users,
        "admin_principal": principal,
        "policies": policies,
        "agent_lending": agent_lending,
        "agent_collections": agent_collections,
        "priv_key": priv_key,
        "pub_b64": pub_b64,
        "signing_key": signing_key,
    }
