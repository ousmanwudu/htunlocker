"""Store partition images linked to firmware packages.

Revision ID: 003_firmware_partitions
Revises: 002_tenant_rls
"""

from pathlib import Path

from alembic import op
import sqlalchemy as sa

revision = "003_firmware_partitions"
down_revision = "002_tenant_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    migration = Path(__file__).resolve().parents[2] / "migrations" / "011_firmware_partitions.sql"
    op.execute(sa.text(migration.read_text(encoding="utf-8")))


def downgrade() -> None:
    op.execute(sa.text("DROP TABLE IF EXISTS firmware_partitions"))
