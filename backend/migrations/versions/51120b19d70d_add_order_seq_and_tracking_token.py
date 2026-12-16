"""add order seq and tracking token

Revision ID: 51120b19d70d
Revises: ff00b8c12352
Create Date: 2026-12-16 18:27:40.772034

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '51120b19d70d'
down_revision: Union[str, Sequence[str], None] = 'ff00b8c12352'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Per-store counter for short order numbers (U-001, P-001 ...).
    op.add_column(
        "stores",
        sa.Column("next_order_seq", sa.Integer(), server_default="0", nullable=False),
    )

    # Tracking token. Autogenerate wanted to add this as NOT NULL straight away,
    # which fails if any orders already exist. So: add it as nullable, give
    # existing rows a random UUID, then make it NOT NULL.
    op.add_column("orders", sa.Column("tracking_token", sa.Uuid(), nullable=True))
    op.execute("UPDATE orders SET tracking_token = gen_random_uuid() WHERE tracking_token IS NULL")
    op.alter_column("orders", "tracking_token", nullable=False)
    op.create_unique_constraint("uq_orders_tracking_token", "orders", ["tracking_token"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("uq_orders_tracking_token", "orders", type_="unique")
    op.drop_column("orders", "tracking_token")
    op.drop_column("stores", "next_order_seq")
