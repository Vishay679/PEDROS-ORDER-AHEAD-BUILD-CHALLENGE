
from sqlalchemy import and_, select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import (
    Store,
    MenuCategory,
    MenuItem,
    MenuItemChoice,
    StoreItemAvailability,
)


def get_store_menu(db: Session, store_id: int) -> list[dict]:

    # Check that the requested store exists and is active.
    store = db.scalar(
        select(Store).where(
            Store.id == store_id,
            Store.is_active.is_(True)
        )
    )

    if store is None:
        raise HTTPException(
            status_code=404,
            detail="Store not found or inactive"
        )

    # Retrieve categories, menu items and store-specific availability.
    statement = (
        select(MenuCategory, MenuItem, StoreItemAvailability)
        .select_from(MenuCategory)
        .outerjoin(
            MenuItem,
            and_(
                MenuItem.category_id == MenuCategory.id,
                MenuItem.is_active.is_(True)
            )
        )
        .outerjoin(
            StoreItemAvailability,
            and_(
                StoreItemAvailability.menu_item_id == MenuItem.id,
                StoreItemAvailability.store_id == store_id
            )
        )
        .where(MenuCategory.is_active.is_(True))
        .order_by(MenuCategory.name, MenuItem.name)
    )

    results = db.execute(statement).all()

    # All item choices in one query (not one query per item), grouped by
    # item id: {12: ["Lemon & Herb", "Mild", "Hot", "Extra Hot"], ...}
    choices_by_item = {}
    for choice in db.scalars(
        select(MenuItemChoice).order_by(MenuItemChoice.position, MenuItemChoice.id)
    ):
        choices_by_item.setdefault(choice.menu_item_id, []).append(choice.name)

    # Build the nested response.
    categories = {}

    for category, item, availability in results:

        if category.id not in categories:
            categories[category.id] = {
                "id": category.id,
                "name": category.name,
                "items": []
            }

        if item is not None:
            categories[category.id]["items"].append({
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "price": item.price,
                "choice_label": item.choice_label,
                "choices": choices_by_item.get(item.id, []),
                "is_available": (
                    availability.is_available
                    if availability is not None
                    else False
                )
            })

    return list(categories.values())
