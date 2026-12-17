"""
Shared test setup.

By default the tests use an in-memory SQLite database, so `pytest` works
with no setup at all. To run the same tests against a real Postgres
database (recommended, it also runs the concurrency test), set:

    TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/pedros_test

Never point TEST_DATABASE_URL at your real database: every test wipes it.
"""

import os
import uuid
import sys
from decimal import Decimal
from pathlib import Path

# The app reads DATABASE_URL when it is imported and creates its engine
# with Postgres pool settings. Give it a dummy Postgres address: SQLAlchemy
# only connects when a query runs, and the tests replace get_db with the
# test database below, so this address is never used and the real
# (Supabase) database is never touched.
os.environ["DATABASE_URL"] = "postgresql+psycopg://unused:unused@localhost:1/unused"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_pin
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import (
    MenuCategory,
    MenuItem,
    MenuItemChoice,
    StaffCredential,
    Store,
    StoreItemAvailability,
)


# Hashing is slow on purpose (Argon2), so hash the test PINs only once.
TEST_PINS = {
    "umhlanga_kitchen": "1111",
    "umhlanga_manager": "9111",
    "pinetown_kitchen": "2222",
    "pinetown_manager": "9222",
}
TEST_PIN_HASHES = {name: hash_pin(pin) for name, pin in TEST_PINS.items()}


TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite://")
IS_SQLITE = TEST_DATABASE_URL.startswith("sqlite")

if IS_SQLITE:
    # One shared in-memory database for the whole test run.
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def db():
    # Fresh, empty tables for every test.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    session = TestingSessionLocal()
    yield session
    session.close()


@pytest.fixture()
def client(db):
    # Point the app at the test database instead of the real one.
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def seed(db):
    """Two stores and a small menu. Returns the objects by name."""

    umhlanga = Store(name="Umhlanga", location="Umhlanga")
    pinetown = Store(name="Pinetown", location="Pinetown")
    category = MenuCategory(name="Chicken Meals")
    db.add_all([umhlanga, pinetown, category])
    db.flush()

    quarter = MenuItem(name="1/4 Chicken", price=Decimal("32.99"), category_id=category.id)
    half = MenuItem(name="1/2 Chicken", price=Decimal("64.99"), category_id=category.id)
    retired = MenuItem(name="Old Item", price=Decimal("10.00"), category_id=category.id, is_active=False)
    # An item with choices: the customer must pick a basting.
    wings = MenuItem(name="4 Wings", price=Decimal("39.99"), category_id=category.id, choice_label="Basting")
    db.add_all([quarter, half, retired, wings])
    db.flush()

    for position, basting in enumerate(["Lemon & Herb", "Mild", "Hot"]):
        db.add(MenuItemChoice(menu_item_id=wings.id, name=basting, position=position))

    for store in (umhlanga, pinetown):
        for item in (quarter, half, retired, wings):
            db.add(StoreItemAvailability(store_id=store.id, menu_item_id=item.id, is_available=True))

    for store, store_key in ((umhlanga, "umhlanga"), (pinetown, "pinetown")):
        for role in ("KITCHEN", "MANAGER"):
            db.add(StaffCredential(
                store_id=store.id,
                role=role,
                pin_hash=TEST_PIN_HASHES[f"{store_key}_{role.lower()}"],
            ))

    db.commit()

    return {
        "umhlanga": umhlanga,
        "pinetown": pinetown,
        "quarter": quarter,
        "half": half,
        "retired": retired,
        "wings": wings,
    }


@pytest.fixture()
def place_order(client, seed):
    """Returns a function that places an order and returns the JSON."""

    def _place(store="umhlanga", item="quarter", quantity=1, name="Thandi"):
        response = client.post(
            f"/api/stores/{seed[store].id}/orders",
            json={
                "customer_name": name,
                "mobile_number": "0821234567",
                "idempotency_key": str(uuid.uuid4()),
                "items": [{"menu_item_id": seed[item].id, "quantity": quantity}],
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _place
