"""The `lookups` table: the leadership finder feature's own migration branch."""

import sqlalchemy as sa
from alembic import op
from sqlmodel.sql.sqltypes import AutoString

revision = "leadership_0001"
down_revision = None
branch_labels = "leadership_finder"
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lookups",
        sa.Column("id", AutoString(), primary_key=True),
        sa.Column("company_name", AutoString(), nullable=False),
        sa.Column("address", AutoString(), nullable=True),
        sa.Column("status", AutoString(), nullable=False),
        sa.Column("execution_id", AutoString(), nullable=True),
        sa.Column("error", AutoString(), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_lookups_status"), "lookups", ["status"])


def downgrade() -> None:
    op.drop_index(op.f("ix_lookups_status"), table_name="lookups")
    op.drop_table("lookups")
