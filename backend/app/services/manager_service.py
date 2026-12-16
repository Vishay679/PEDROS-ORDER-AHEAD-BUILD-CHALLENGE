
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    MenuCategory,
    MenuItem,
    Order,
    OrderItem,
    Store,
    StoreItemAvailability,
)
from app.schemas.manager import MenuItemCreate, MenuItemUpdate


STORE_TIMEZONE = ZoneInfo("Africa/Johannesburg")


def to_rands(amount: Decimal) -> Decimal:
    """Round to cents the way people expect (R65.485 -> R65.49).
    Decimal's default rounding is 'half to even', which would give R65.48."""
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------- Menu ----------

def get_manager_menu(db: Session, store_id: int) -> dict:
    """The whole shared menu (including hidden items), with THIS store's
    sold-out flags."""

    categories = db.scalars(
        select(MenuCategory)
        .where(MenuCategory.is_active.is_(True))
        .order_by(MenuCategory.name)
    ).all()

    rows = db.execute(
        select(MenuItem, MenuCategory.name, StoreItemAvailability.is_available)
        .join(MenuCategory, MenuItem.category_id == MenuCategory.id)
        .outerjoin(
            StoreItemAvailability,
            (StoreItemAvailability.menu_item_id == MenuItem.id)
            & (StoreItemAvailability.store_id == store_id)
        )
        .order_by(MenuCategory.name, MenuItem.name)
    ).all()

    items = [
        {
            "id": item.id,
            "category_id": item.category_id,
            "category_name": category_name,
            "name": item.name,
            "description": item.description,
            "price": item.price,
            "is_active": item.is_active,
            # No availability row = not available at this store.
            "is_available": bool(is_available),
        }
        for item, category_name, is_available in rows
    ]

    return {
        "categories": [{"id": c.id, "name": c.name} for c in categories],
        "items": items,
    }


def _check_name_is_free(db: Session, name: str, ignore_item_id: int | None = None):
    statement = select(MenuItem).where(func.lower(MenuItem.name) == name.lower())

    if ignore_item_id is not None:
        statement = statement.where(MenuItem.id != ignore_item_id)

    if db.scalar(statement) is not None:
        raise HTTPException(status_code=409, detail=f"'{name}' is already on the menu")


def create_menu_item(db: Session, data: MenuItemCreate) -> MenuItem:
    category = db.scalar(
        select(MenuCategory).where(
            MenuCategory.id == data.category_id,
            MenuCategory.is_active.is_(True)
        )
    )

    if category is None:
        raise HTTPException(status_code=400, detail="Category not found")

    _check_name_is_free(db, data.name)

    item = MenuItem(
        category_id=data.category_id,
        name=data.name,
        description=data.description,
        price=data.price,
    )
    db.add(item)
    db.flush()

    # The menu is shared, so a new item appears at every store.
    for store_id in db.scalars(select(Store.id)).all():
        db.add(StoreItemAvailability(store_id=store_id, menu_item_id=item.id, is_available=True))

    db.commit()
    return item


def update_menu_item(db: Session, item_id: int, data: MenuItemUpdate) -> MenuItem:
    """Changes the SHARED menu, so both stores see the new name or price.
    Orders already placed keep the price they were placed at, because
    order_items stores its own unit_price."""

    item = db.get(MenuItem, item_id)

    if item is None:
        raise HTTPException(status_code=404, detail="Menu item not found")

    changes = data.model_dump(exclude_unset=True)

    if "name" in changes:
        _check_name_is_free(db, changes["name"], ignore_item_id=item_id)

    for field, value in changes.items():
        setattr(item, field, value)

    db.commit()
    return item


def set_item_availability(
    db: Session,
    store_id: int,
    item_id: int,
    is_available: bool
) -> None:
    """Sold out is per store: only THIS store's row is touched."""

    if db.get(MenuItem, item_id) is None:
        raise HTTPException(status_code=404, detail="Menu item not found")

    availability = db.scalar(
        select(StoreItemAvailability).where(
            StoreItemAvailability.store_id == store_id,
            StoreItemAvailability.menu_item_id == item_id
        )
    )

    if availability is None:
        availability = StoreItemAvailability(store_id=store_id, menu_item_id=item_id)
        db.add(availability)

    availability.is_available = is_available
    db.commit()


# ---------- End-of-day summary ----------

def _day_bounds_utc(day: date) -> tuple[datetime, datetime]:
    """Midnight to midnight in South Africa, converted to UTC, because
    created_at is stored in UTC."""

    start_local = datetime.combine(day, time.min, tzinfo=STORE_TIMEZONE)
    end_local = start_local + timedelta(days=1)

    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def today_in_store_timezone() -> date:
    return datetime.now(STORE_TIMEZONE).date()


def get_day_summary(db: Session, store_id: int, day: date) -> dict:
    store = db.get(Store, store_id)

    if store is None:
        raise HTTPException(status_code=404, detail="Store not found")

    start, end = _day_bounds_utc(day)

    # Every query below filters on THIS store and THIS day.
    in_this_store_today = (
        (Order.store_id == store_id)
        & (Order.created_at >= start)
        & (Order.created_at < end)
    )

    # Count and sales per status, e.g. [("COLLECTED", 12, 940.88), ...]
    by_status = db.execute(
        select(Order.status, func.count(Order.id), func.coalesce(func.sum(Order.total), 0))
        .where(in_this_store_today)
        .group_by(Order.status)
    ).all()

    total_orders = sum(count for _, count, _ in by_status)
    total_sales = sum((Decimal(str(sales)) for _, _, sales in by_status), Decimal("0"))

    collected_orders = 0
    collected_sales = Decimal("0")
    for status, count, sales in by_status:
        if status == "COLLECTED":
            collected_orders = count
            collected_sales = Decimal(str(sales))

    average = (total_sales / total_orders) if total_orders else Decimal("0")

    # Best sellers today.
    top_rows = db.execute(
        select(
            OrderItem.item_name,
            func.sum(OrderItem.quantity).label("quantity"),
            func.sum(OrderItem.subtotal).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .where(in_this_store_today)
        .group_by(OrderItem.item_name)
        .order_by(func.sum(OrderItem.quantity).desc(), OrderItem.item_name)
        .limit(5)
    ).all()

    # What is still marked sold out, so it can be reset for tomorrow.
    sold_out = db.scalars(
        select(MenuItem.name)
        .join(StoreItemAvailability, StoreItemAvailability.menu_item_id == MenuItem.id)
        .where(
            StoreItemAvailability.store_id == store_id,
            StoreItemAvailability.is_available.is_(False),
            MenuItem.is_active.is_(True)
        )
        .order_by(MenuItem.name)
    ).all()

    return {
        "store_name": store.name,
        "day": day,
        "total_orders": total_orders,
        "collected_orders": collected_orders,
        "open_orders": total_orders - collected_orders,
        "total_sales": to_rands(total_sales),
        "collected_sales": to_rands(collected_sales),
        "average_order_value": to_rands(average),
        "top_items": [
            {"name": name, "quantity": int(quantity), "revenue": to_rands(Decimal(str(revenue)))}
            for name, quantity, revenue in top_rows
        ],
        "sold_out_items": list(sold_out),
    }
