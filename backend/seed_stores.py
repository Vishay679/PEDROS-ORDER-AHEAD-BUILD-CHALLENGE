
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Store


def seed_stores():
    db = SessionLocal()

    stores = [
        {
            "name": "Umhlanga",
            "location": "Umhlanga, KwaZulu-Natal",
        },
        {
            "name": "Pinetown",
            "location": "Pinetown, KwaZulu-Natal",
        },
    ]

    try:
        for store_data in stores:
            statement = select(Store).where(
                Store.name == store_data["name"]
            )

            existing_store = db.scalar(statement)

            if existing_store is None:
                new_store = Store(**store_data)
                db.add(new_store)
                print(f"Added store: {store_data['name']}")
            else:
                print(f"Store already exists: {store_data['name']}")

        db.commit()
        print("Store initialisation complete!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_stores()
