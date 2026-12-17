
from sqlalchemy import String, Boolean, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from decimal import Decimal
from sqlalchemy import Numeric
from sqlalchemy import UniqueConstraint, CheckConstraint

from app.db.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.store import Store


class MenuCategory(Base):
    __tablename__ = "menu_categories"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    items: Mapped[list["MenuItem"]] = relationship(
        back_populates="category"
    )


class MenuItem(Base):
    __tablename__ = "menu_items"
    
    __table_args__ = ( #no negative prices for menu items
    CheckConstraint(
        "price >= 0",
        name="ck_menu_item_price_nonnegative"
    ),
)

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("menu_categories.id"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    price: Mapped[Decimal] = mapped_column( #price as decimal for precision (cents value)
    Numeric(10, 2),
    nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Item choices (a nice-to-have in the brief), e.g. "Basting".
    # None = this item has no choices. When set, the customer must pick
    # exactly one of the item's choices below.
    choice_label: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    category: Mapped["MenuCategory"] = relationship(
        back_populates="items"
    )

    choices: Mapped[list["MenuItemChoice"]] = relationship(
        back_populates="menu_item",
        order_by="MenuItemChoice.position"
    )
    
    availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="menu_item"
)
    
    


class StoreItemAvailability(Base):
    __tablename__ = "store_item_availability"

    __table_args__ = (
        UniqueConstraint(
            "store_id",
            "menu_item_id",
            name="uq_store_menu_item"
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

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"),
        nullable=False
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    store: Mapped["Store"] = relationship(back_populates="availability")

    menu_item: Mapped["MenuItem"] = relationship(back_populates="availability")


class MenuItemChoice(Base):
    """One option for an item, e.g. "Hot" for the "Basting" of 1/4 Chicken.
    Choices are free: they never change the price."""

    __tablename__ = "menu_item_choices"

    __table_args__ = (
        # The same option can't be listed twice for one item.
        UniqueConstraint(
            "menu_item_id",
            "name",
            name="uq_menu_item_choice_name"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"),
        nullable=False,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    # Order the options are shown in (mildest first).
    position: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    menu_item: Mapped["MenuItem"] = relationship(back_populates="choices")
