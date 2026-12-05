"""Tenant organization creation and lookup."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import Organization
from sentinel.shared.errors import ConflictError, ResourceNotFoundError


def create_organization(
    session: Session,
    *,
    name: str,
    slug: str,
    retention_days: int = 365,
    pii_masking_profile: dict[str, Any] | None = None,
) -> Organization:
    norm_slug = slug.strip().lower()
    existing = session.execute(
        select(Organization).where(Organization.slug == norm_slug)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(f"Organization slug '{norm_slug}' already exists")
    org = Organization(
        tenant_id=uuid.uuid4(),
        name=name.strip(),
        slug=norm_slug,
        status="ACTIVE",
        retention_days=retention_days,
        pii_masking_profile=pii_masking_profile or {"mask_mode": "STANDARD_FSI"},
    )
    session.add(org)
    session.flush()
    return org


def get_organization_by_slug(session: Session, slug: str) -> Organization:
    org = session.execute(
        select(Organization).where(Organization.slug == slug.strip().lower())
    ).scalar_one_or_none()
    if org is None:
        raise ResourceNotFoundError("Organization not found")
    return org
