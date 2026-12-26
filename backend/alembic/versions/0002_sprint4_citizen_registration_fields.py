"""Add citizen registration fields to user_account (Sprint 4).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-22 12:15:00.000000+00:00

Adds PBKDF2 password hash, KVKK-compliant T.C. Kimlik digest (unique), and
encrypted contact phone columns to ``user_account`` for real database citizen
registration (``POST /api/v1/auth/register``).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("user_account") as batch_op:
        batch_op.add_column(
            sa.Column("password_hash", sa.String(length=256), nullable=True)
        )
        batch_op.add_column(
            sa.Column("tc_kimlik_hash", sa.String(length=128), nullable=True)
        )
        batch_op.add_column(
            sa.Column("contact_phone_encrypted", sa.LargeBinary(), nullable=True)
        )
        batch_op.create_unique_constraint(
            op.f("uq_user_account_tc_kimlik_hash"), ["tc_kimlik_hash"]
        )


def downgrade() -> None:
    with op.batch_alter_table("user_account") as batch_op:
        batch_op.drop_constraint(
            op.f("uq_user_account_tc_kimlik_hash"), type_="unique"
        )
        batch_op.drop_column("contact_phone_encrypted")
        batch_op.drop_column("tc_kimlik_hash")
        batch_op.drop_column("password_hash")
