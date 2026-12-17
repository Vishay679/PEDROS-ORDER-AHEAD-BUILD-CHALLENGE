
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Store,
    MenuCategory,
    MenuItem,
    MenuItemChoice,
    StoreItemAvailability,
    Order,
    OrderItem,
    OrderStatusHistory,
)
from app.schemas.order import OrderCreate


def _find_by_idempotency_key(
    db: Session,
    store_id: int,
    idempotency_key: UUID
) -> Order | None:
    """Return the order already made with this key (a double tap), if any."""

    existing_order = db.scalar(
        select(Order).where(Order.idempotency_key == idempotency_key)
    )

    if existing_order is not None and existing_order.store_id != store_id:
        # Same key used for a different store: never return another
        # store's order.
        raise HTTPException(
            status_code=409,
            detail="Idempotency key already used"
        )

    return existing_order


def create_order(
    db: Session,
    store_id: int,
    order_data: OrderCreate
) -> Order:

    try:
        # 1. Lock the store row for the rest of this transaction.
        #    Any other order for the SAME store waits here until we commit.
        #    This keeps the order counter safe and makes step 2 reliable.
        #    (Other stores are not blocked.)
        store = db.scalar(
            select(Store)
            .where(
                Store.id == store_id,
                Store.is_active.is_(True)
            )
            .with_for_update()
        )

        if store is None:
            raise HTTPException(
                status_code=404,
                detail="Store not found or inactive"
            )

        # 2. Double tap on "Place order"? Return the order we already made.
        #    Because of the lock above, a second request with the same key
        #    only gets here after the first one has committed, so it sees it.
        existing_order = _find_by_idempotency_key(
            db, store_id, order_data.idempotency_key
        )

        if existing_order is not None:
            db.rollback()  # release the store lock
            return existing_order

        # 3. Get the requested menu item IDs. A set, because the same item
        #    can now appear on two lines with different choices.
        requested_ids = {
            item.menu_item_id for item in order_data.items
        }

        # 4. Retrieve active menu items in active categories.
        menu_items = db.scalars(
            select(MenuItem)
            .join(MenuCategory)
            .where(
                MenuItem.id.in_(requested_ids),
                MenuItem.is_active.is_(True),
                MenuCategory.is_active.is_(True)
            )
        ).all()

        menu_items_by_id = {
            item.id: item for item in menu_items
        }

        # 5. Every requested item must exist and be active.
        if len(menu_items_by_id) != len(requested_ids):
            raise HTTPException(
                status_code=400,
                detail="One or more menu items are invalid or inactive"
            )

        # 6. Retrieve and lock this store's availability records, so a
        #    manager can't mark an item sold out halfway through this order.
        availability_records = db.scalars(
            select(StoreItemAvailability)
            .where(
                StoreItemAvailability.store_id == store_id,
                StoreItemAvailability.menu_item_id.in_(requested_ids)
            )
            .with_for_update()
        ).all()

        availability_by_item_id = {
            record.menu_item_id: record
            for record in availability_records
        }

        # 6b. Each item's real choices, e.g. {12: {"Mild", "Hot", ...}}.
        #     Items with no rows here have no choices.
        choices_by_item = {}
        for choice in db.scalars(
            select(MenuItemChoice).where(MenuItemChoice.menu_item_id.in_(requested_ids))
        ):
            choices_by_item.setdefault(choice.menu_item_id, set()).add(choice.name)

        # 7. Calculate the order using DATABASE prices only.
        #    The browser only sends item IDs and quantities, never prices.
        order_items = []
        order_total = Decimal("0.00")

        for requested_item in order_data.items:
            menu_item = menu_items_by_id[requested_item.menu_item_id]

            availability = availability_by_item_id.get(menu_item.id)

            if availability is None or not availability.is_available:
                raise HTTPException(
                    status_code=409,
                    detail=f"{menu_item.name} is sold out at this store"
                )

            # The choice must match the item: required and real if the item
            # has choices, absent if it has none. Choices never change the price.
            item_choices = choices_by_item.get(menu_item.id)
            label = (menu_item.choice_label or "option").lower()

            if item_choices and requested_item.choice is None:
                raise HTTPException(
                    status_code=400,
                    detail=f"Please choose a {label} for {menu_item.name}"
                )

            if item_choices and requested_item.choice not in item_choices:
                raise HTTPException(
                    status_code=400,
                    detail=f"'{requested_item.choice}' is not a {label} for {menu_item.name}"
                )

            if not item_choices and requested_item.choice is not None:
                raise HTTPException(
                    status_code=400,
                    detail=f"{menu_item.name} has no choices"
                )

            quantity = requested_item.quantity
            unit_price = menu_item.price
            subtotal = unit_price * quantity

            order_total += subtotal

            order_items.append(
                OrderItem(
                    menu_item_id=menu_item.id,
                    item_name=menu_item.name,
                    choice=requested_item.choice,
                    quantity=quantity,
                    unit_price=unit_price,
                    subtotal=subtotal
                )
            )

        # 8. Short per-store order number, e.g. U-007 for Umhlanga.
        #    Easy to call out at the counter. Safe because the store row
        #    is locked (step 1).
        store.next_order_seq += 1
        order_number = f"{store.name[0].upper()}-{store.next_order_seq:03d}"

        new_order = Order(
            store_id=store_id,
            order_number=order_number,
            customer_name=order_data.customer_name,
            mobile_number=order_data.mobile_number,
            status="PENDING",
            total=order_total,
            idempotency_key=order_data.idempotency_key,
            items=order_items
        )

        db.add(new_order)
        db.flush()  # gives new_order an id for the history row

        # 9. Record the initial order status.
        db.add(
            OrderStatusHistory(
                order_id=new_order.id,
                old_status=None,
                new_status="PENDING"
            )
        )

        # 10. Save everything in one transaction (this also releases the lock).
        db.commit()
        db.refresh(new_order)

        return new_order

    except IntegrityError:
        # Safety net: if the unique idempotency_key constraint still fired,
        # another request made this order first. Return that one.
        db.rollback()

        existing_order = _find_by_idempotency_key(
            db, store_id, order_data.idempotency_key
        )

        if existing_order is not None:
            return existing_order

        raise

    except Exception:
        db.rollback()
        raise


def get_order_by_token(db: Session, tracking_token: UUID) -> Order:
    order = db.scalar(
        select(Order)
        .where(Order.tracking_token == tracking_token)
        .options(
            selectinload(Order.items),
            selectinload(Order.store)
        )
    )

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return order


def to_tracking_response(order: Order) -> dict:
    """Shape an order for the customer. Leaves out the mobile number."""

    return {
        "order_number": order.order_number,
        "tracking_token": order.tracking_token,
        "store_id": order.store_id,
        "store_name": order.store.name,
        "customer_name": order.customer_name,
        "status": order.status,
        "total": order.total,
        "created_at": order.created_at,
        "items": order.items,
    }
