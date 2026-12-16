
import csv
import unicodedata
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import (
    Store,
    MenuCategory,
    MenuItem,
    StoreItemAvailability,
)


CSV_FILE = Path(__file__).resolve().parent / "data" / "pedros_meals.csv"

STORE_NAMES = ["Umhlanga", "Pinetown"]


def clean_name(name: str) -> str:
    """Remove invisible formatting characters and extra whitespace."""
    name = "".join(
        char for char in name
        if unicodedata.category(char) != "Cf"
    )
    return " ".join(name.split())


def parse_price(price: str) -> Decimal:
    """Convert CSV prices into Decimal currency values."""
    price = price.strip().replace("R", "").replace(",", ".")
    return Decimal(price).quantize(Decimal("0.01"))


def get_category(name: str) -> str:
    """Assign a menu category based on the meal name."""

    name = name.lower()

    # Platters
    if "platter" in name:
        return "Platters"

    # Children's meals
    if "kids" in name:
        return "Kids Meals"

    # Burgers
    if "burger" in name:
        return "Burgers"

    # Wraps
    if "wrap" in name:
        return "Wraps"

    # Salads
    if "salad" in name:
        return "Salads"

    # Specials and combination meals
    special_items = [
        "saucy summer feast",
        "flavour box",
        "fiesta meal",
        "viva meal",
        "ola meal",
        "mini combo",
        "maxi combo",
        "mega meal",
    ]

    if any(item in name for item in special_items):
        return "Specials & Combos"

    # Individual chicken portions
    portions = [
        "1/4 chicken",
        "1/2 chicken",
        "full chicken",
        "4 wings",
    ]

    if name in portions:
        return "Chicken Portions"

    # Extras and dips
    if (
        "roll" in name
        or "dip" in name
        or name == "dips"
    ):
        return "Extras & Dips"

    # Snacks and side dishes
    side_items = [
        "chips",
        "rice",
        "wedges",
        "fries",
        "onion rings",
        "nuggets",
        "rissoles",
        "pap",
        "chakalaka",
    ]

    if any(item in name for item in side_items):
        return "Sides & Snacks"

    # Remaining chicken-based meals
    if any(item in name for item in [
        "chicken",
        "wings",
        "strips",
        "livers",
        "giblets",
        "paella",
    ]):
        return "Chicken Meals"

    return "Sides & Snacks"


def seed_menu():
    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Menu CSV file not found: {CSV_FILE}"
        )

    db = SessionLocal()

    try:
        # Find the two stores.
        stores = db.scalars(
            select(Store).where(
                Store.name.in_(STORE_NAMES)
            )
        ).all()

        store_lookup = {
            store.name: store for store in stores
        }

        missing_stores = [
            name for name in STORE_NAMES
            if name not in store_lookup
        ]

        if missing_stores:
            raise ValueError(
                f"Missing stores: {missing_stores}. "
                "Run seed_stores.py first."
            )

        # Read the CSV file.
        with open(
            CSV_FILE,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as csv_file:

            reader = csv.DictReader(csv_file)

            required_columns = {
                "Meal Name",
                "Price (ZAR)"
            }

            if not required_columns.issubset(
                reader.fieldnames or []
            ):
                raise ValueError(
                    "CSV must contain Meal Name and Price (ZAR) columns."
                )

            for row_number, row in enumerate(reader, start=2):

                name = clean_name(row["Meal Name"])
                price = parse_price(row["Price (ZAR)"])

                if not name:
                    raise ValueError(
                        f"Missing meal name on CSV row {row_number}"
                    )

                if price < 0:
                    raise ValueError(
                        f"Negative price on CSV row {row_number}"
                    )

                category_name = get_category(name)

                # Find or create the category.
                category = db.scalar(
                    select(MenuCategory).where(
                        MenuCategory.name == category_name
                    )
                )

                if category is None:
                    category = MenuCategory(
                        name=category_name,
                        is_active=True
                    )
                    db.add(category)
                    db.flush()

                # Find or create the menu item.
                menu_item = db.scalar(
                    select(MenuItem).where(
                        MenuItem.name == name
                    )
                )

                if menu_item is None:
                    menu_item = MenuItem(
                        name=name,
                        category_id=category.id,
                        price=price,
                        is_active=True
                    )
                    db.add(menu_item)
                    db.flush()

                    print(f"Added: {name} - R{price:.2f}")

                else:
                    # Update its category and price if necessary.
                    menu_item.category_id = category.id
                    menu_item.price = price

                    print(f"Updated: {name} - R{price:.2f}")

                # Create availability records for each store.
                for store_name in STORE_NAMES:

                    store = store_lookup[store_name]

                    availability = db.scalar(
                        select(StoreItemAvailability).where(
                            StoreItemAvailability.store_id == store.id,
                            StoreItemAvailability.menu_item_id == menu_item.id
                        )
                    )

                    if availability is None:
                        db.add(
                            StoreItemAvailability(
                                store_id=store.id,
                                menu_item_id=menu_item.id,
                                is_available=True
                            )
                        )

        db.commit()
        print("\nMenu initialisation completed successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_menu()
