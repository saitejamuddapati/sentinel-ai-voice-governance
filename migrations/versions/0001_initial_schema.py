"""Initial 23-table SENTINEL schema with composite tenant FKs, partial anti-replay indexes, and audit immutability.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-06 00:00:00
"""

from __future__ import annotations

from alembic import op
from sqlalchemy import text

from sentinel.infrastructure.db import models  # noqa: F401
from sentinel.infrastructure.db.base import Base

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)
    bind.execute(
        text(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sentinel_app') THEN
                    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO sentinel_app;
                    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO sentinel_app;
                    REVOKE UPDATE, DELETE ON audit_events FROM sentinel_app;
                    REVOKE TRUNCATE ON ALL TABLES IN SCHEMA public FROM sentinel_app;
                END IF;
            END
            $$;
            """
        )
    )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind, checkfirst=True)
