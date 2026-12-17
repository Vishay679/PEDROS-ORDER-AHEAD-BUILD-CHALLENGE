"""
Give the chicken items a "Basting" choice (a nice-to-have in the brief).

Every item in the "Chicken Meals" category, plus the Chicken Platter, gets
the four bastings below. Safe to run more than once: options that already
exist are kept, missing ones are added.

    python seed_choices.py
"""

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import MenuCategory, MenuItem, MenuItemChoice


CHOICE_LABEL = "Basting"
BASTINGS = ["Lemon & Herb", "Mild", "Hot", "Extra Hot"]  # mildest first
EXTRA_ITEMS = ["Chicken Platter"]  # chicken items outside "Chicken Meals"


def main():
    db = SessionLocal()

    try:
        items = db.scalars(
            select(MenuItem)
            .join(MenuCategory)
            .where(
                (MenuCategory.name == "Chicken Meals")
                | (MenuItem.name.in_(EXTRA_ITEMS))
            )
        ).all()

        for item in items:
            item.choice_label = CHOICE_LABEL
            existing = {choice.name for choice in item.choices}

            for position, name in enumerate(BASTINGS):
                if name not in existing:
                    db.add(MenuItemChoice(menu_item_id=item.id, name=name, position=position))

        db.commit()
        print(f"{CHOICE_LABEL} choices set on {len(items)} items")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
