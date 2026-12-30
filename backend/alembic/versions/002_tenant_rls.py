"""Backfill tenant ids and finish RLS policies.

Revision ID: 002_tenant_rls
Revises: 001_initial
"""

from pathlib import Path

from alembic import op
import sqlalchemy as sa

revision = "002_tenant_rls"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    migration = Path(__file__).resolve().parents[2] / "migrations" / "010_tenant_rls_backfill.sql"
    sql = migration.read_text(encoding="utf-8")
    op.execute(sa.text(sql))


def downgrade() -> None:
    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation_files ON files"))
    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation_devices ON devices"))
    op.execute(sa.text("DROP POLICY IF EXISTS tenant_isolation_api_keys ON api_keys"))
