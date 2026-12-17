
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Order, OrderStatusHistory, Store


# The only allowed moves. Orders can never go backwards or skip a step.
NEXT_STATUS = {
    "PENDING": "PREPARING",
    "PREPARING": "READY",
    "READY": "COLLECTED",
}


def get_open_orders(db: Session, store_id: int) -> list[Order]:
    """Everything not yet collected for THIS store, oldest first,
    so the kitchen cooks in the order people ordered."""

    return list(db.scalars(
        select(Order)
        .where(
            Order.store_id == store_id,
            Order.status != "COLLECTED"
        )
        .options(selectinload(Order.items))
        .order_by(Order.created_at, Order.id)
    ).all())


def send_ready_sms(order: Order, store_name: str) -> None:
    """Nice-to-have from the brief: the SMS is only printed to the
    server console, no real SMS is sent."""

    print(
        f"[SMS to {order.mobile_number}] Hi {order.customer_name}, "
        f"your Pedros order {order.order_number} is ready to collect "
        f"at Pedros {store_name}.",
        # Write it out straight away. On a server, Python can otherwise
        # hold printed text in a buffer, so it might show up late (or not
        # at all) in Vercel's Logs tab.
        flush=True
    )


def advance_order(
    db: Session,
    store_id: int,
    order_id: int,
    current_status: str
) -> Order:

    # 1. Find the order IN THIS STORE and lock it. An order from another
    #    store gives "not found", even if the id exists.
    order = db.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.store_id == store_id
        )
        .with_for_update()
    )

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    # 2. The screen must agree with the database about where the order is.
    #    Stops a double tap moving PENDING straight to READY.
    if order.status != current_status:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Order {order.order_number} is already {order.status}"
        )

    if order.status not in NEXT_STATUS:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Order {order.order_number} has already been collected"
        )

    # 3. Move one step forward and keep a record of the change.
    old_status = order.status
    order.status = NEXT_STATUS[old_status]

    db.add(
        OrderStatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=order.status
        )
    )

    db.commit()

    if order.status == "READY":
        store = db.get(Store, store_id)
        send_ready_sms(order, store.name)

    # Reload with items for the response.
    return db.scalar(
        select(Order)
        .where(Order.id == order.id)
        .options(selectinload(Order.items))
    )


def get_collection_board(db: Session, store_id: int) -> dict:
    """For a TV at the counter. Order numbers only: no names or phone numbers."""

    store = db.scalar(
        select(Store).where(Store.id == store_id, Store.is_active.is_(True))
    )

    if store is None:
        raise HTTPException(status_code=404, detail="Store not found or inactive")

    rows = db.execute(
        select(Order.order_number, Order.status)
        .where(
            Order.store_id == store_id,
            Order.status.in_(["PENDING", "PREPARING", "READY"])
        )
        .order_by(Order.created_at, Order.id)
    ).all()

    return {
        "store_name": store.name,
        "preparing": [number for number, status in rows if status != "READY"],
        "ready": [number for number, status in rows if status == "READY"],
    }
