"""
Create (or reset) the kitchen and manager PIN for each store.

These demo PINs are listed in the README so reviewers can open the staff
screens. In a real roll-out each store would choose its own PINs. Run it
again with different values to change them, e.g.:

    python seed_staff.py Umhlanga MANAGER 4821
"""

import sys

from sqlalchemy import select

from app.core.security import hash_pin
from app.db.session import SessionLocal
from app.models import StaffCredential, Store


DEMO_PINS = {
    ("Umhlanga", "KITCHEN"): "1111",
    ("Umhlanga", "MANAGER"): "9111",
    ("Pinetown", "KITCHEN"): "2222",
    ("Pinetown", "MANAGER"): "9222",
}


def set_pin(db, store_name: str, role: str, pin: str) -> None:
    if role not in ("KITCHEN", "MANAGER"):
        raise ValueError("Role must be KITCHEN or MANAGER")

    if not (len(pin) == 4 and pin.isdigit()):
        raise ValueError("PIN must be exactly 4 digits")

    store = db.scalar(select(Store).where(Store.name == store_name))
    if store is None:
        raise ValueError(f"Store '{store_name}' not found. Run seed_stores.py first.")

    credential = db.scalar(
        select(StaffCredential).where(
            StaffCredential.store_id == store.id,
            StaffCredential.role == role
        )
    )

    if credential is None:
        credential = StaffCredential(store_id=store.id, role=role)
        db.add(credential)

    credential.pin_hash = hash_pin(pin)
    credential.is_active = True
    print(f"PIN set: {store_name} {role}")


def main():
    db = SessionLocal()

    try:
        if len(sys.argv) == 4:
            store_name, role, pin = sys.argv[1], sys.argv[2].upper(), sys.argv[3]
            set_pin(db, store_name, role, pin)
        else:
            for (store_name, role), pin in DEMO_PINS.items():
                set_pin(db, store_name, role, pin)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
