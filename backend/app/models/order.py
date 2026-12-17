
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Numeric,
    DateTime,
    UniqueConstraint,
    CheckConstraint,
    Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.store import Store
    from app.models.menu import MenuItem
    from app.models.order_status_history import OrderStatusHistory


class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
    UniqueConstraint(
        "store_id",
        "order_number",
        name="uq_store_order_number"
    ),
    CheckConstraint(
        "total >= 0",
        name="ck_order_total_nonnegative"
    ),
    CheckConstraint(
        "status IN ('PENDING', 'PREPARING', 'READY', 'COLLECTED')",
        name="ck_order_valid_status"
    ),
    Index(
        "ix_orders_store_status_created",
        "store_id",
        "status",
        "created_at"
    ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    store_id: Mapped[int] = mapped_column(
        ForeignKey("stores.id"),
        nullable=False
    )

    order_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    customer_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    mobile_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        nullable=False
    )

    total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    idempotency_key: Mapped[UUID] = mapped_column( #ensures the same order is not processed multiple times accoring to brief
        unique=True,
        nullable=False
    )

    # Random, unguessable ID used in the customer's tracking link.
    # Order numbers are sequential (U-001, U-002), so they must not be
    # enough on their own to look up someone else's order.
    tracking_token: Mapped[UUID] = mapped_column(
        unique=True,
        default=uuid4,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    store: Mapped["Store"] = relationship()

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan"
    )
    
    status_history: Mapped[list["OrderStatusHistory"]] = relationship(
    back_populates="order",
    cascade="all, delete-orphan",
    order_by="OrderStatusHistory.changed_at"
)


class OrderItem(Base):
    __tablename__ = "order_items"
    
    __table_args__ = ( #no negative quantities, prices, or subtotals for order items
    CheckConstraint(
        "quantity > 0",
        name="ck_order_item_quantity_positive"
    ),
    CheckConstraint(
        "unit_price >= 0",
        name="ck_order_item_price_nonnegative"
    ),
    CheckConstraint(
        "subtotal >= 0",
        name="ck_order_item_subtotal_nonnegative"
    ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False
    )

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"),
        nullable=False
    )

    item_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    # The choice picked, e.g. "Hot" basting, or None for items without
    # choices. Saved as text (like item_name) so the order still shows
    # what was ordered even if the menu's choices change later.
    choice: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    order: Mapped["Order"] = relationship(
        back_populates="items"
    )

    menu_item: Mapped["MenuItem"] = relationship()
