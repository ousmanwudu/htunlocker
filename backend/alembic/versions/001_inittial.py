"""Initial SQL migrations 001 through 008

Revision ID: 001_initial
Revises: 
Create Date: 2026-12-28
"""
from pathlib import Path
import re
from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    migrations_dir = Path(__file__).resolve().parents[2] / "migrations"
    sql_files = sorted(
        path for path in migrations_dir.glob("*.sql")
        if re.match(r"^00[1-9]_.*\.sql$", path.name)
    )

    for sql_file in sql_files:
        sql_text = sql_file.read_text(encoding="utf-8")
        # Strip explicit BEGIN/COMMIT if present so Alembic manages the transaction
        cleaned_sql = "\n".join(
            line for line in sql_text.splitlines()
            if line.strip().upper() not in ("BEGIN;", "COMMIT;")
        )
        op.execute(sa.text(cleaned_sql))


def downgrade() -> None:
    pass
