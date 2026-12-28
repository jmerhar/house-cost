"""bank accounts: the IBAN each household is paid at, and the name it is held in

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-28 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("household", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("iban", sa.String(length=34), nullable=False, server_default="")
        )
        batch_op.add_column(
            sa.Column("account_holder", sa.String(length=100), nullable=False, server_default="")
        )


def downgrade() -> None:
    with op.batch_alter_table("household", schema=None) as batch_op:
        batch_op.drop_column("account_holder")
        batch_op.drop_column("iban")
