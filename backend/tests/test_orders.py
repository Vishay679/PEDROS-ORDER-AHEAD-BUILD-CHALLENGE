"""Tests for the most important customer ordering rules."""

import os
import threading
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import Order, StoreItemAvailability

# Worked out here rather than imported from conftest.py: importing conftest
# directly can load it a second time, which creates a second, empty test
# database (this caused "no such table: stores" when run on Windows).
IS_SQLITE = os.environ.get("TEST_DATABASE_URL", "sqlite://").startswith("sqlite")


def order_payload(items, **overrides):
    payload = {
        "customer_name": "Thandi",
        "mobile_number": "082 123 4567",
        "idempotency_key": str(uuid.uuid4()),
        "items": items,
    }
    payload.update(overrides)
    return payload


def count_orders(db):
    return db.scalar(select(func.count()).select_from(Order))


# ---------- Totals come from the database, not the browser ----------

def test_total_is_calculated_from_database_prices(client, seed):
    store_id = seed["umhlanga"].id
    payload = order_payload([
        {"menu_item_id": seed["quarter"].id, "quantity": 2},
        {"menu_item_id": seed["half"].id, "quantity": 1},
    ])

    response = client.post(f"/api/stores/{store_id}/orders", json=payload)

    assert response.status_code == 201
    # 2 x 32.99 + 1 x 64.99
    assert Decimal(response.json()["total"]) == Decimal("130.97")


def test_fake_prices_sent_by_browser_are_ignored(client, seed):
    store_id = seed["umhlanga"].id
    payload = order_payload(
        [{"menu_item_id": seed["half"].id, "quantity": 1, "price": "0.01"}],
        total="0.01",
    )

    response = client.post(f"/api/stores/{store_id}/orders", json=payload)

    assert response.status_code == 201
    assert Decimal(response.json()["total"]) == Decimal("64.99")


# ---------- Sold out and invalid items ----------

def test_sold_out_item_is_refused(client, db, seed):
    store_id = seed["umhlanga"].id
    availability = db.scalar(
        select(StoreItemAvailability).where(
            StoreItemAvailability.store_id == store_id,
            StoreItemAvailability.menu_item_id == seed["half"].id,
        )
    )
    availability.is_available = False
    db.commit()

    response = client.post(
        f"/api/stores/{store_id}/orders",
        json=order_payload([{"menu_item_id": seed["half"].id, "quantity": 1}]),
    )

    assert response.status_code == 409
    assert "sold out" in response.json()["detail"]
    assert count_orders(db) == 0


def test_sold_out_in_one_store_does_not_affect_the_other(client, db, seed):
    umhlanga_availability = db.scalar(
        select(StoreItemAvailability).where(
            StoreItemAvailability.store_id == seed["umhlanga"].id,
            StoreItemAvailability.menu_item_id == seed["half"].id,
        )
    )
    umhlanga_availability.is_available = False
    db.commit()

    response = client.post(
        f"/api/stores/{seed['pinetown'].id}/orders",
        json=order_payload([{"menu_item_id": seed["half"].id, "quantity": 1}]),
    )

    assert response.status_code == 201


def test_unknown_or_inactive_item_is_refused(client, db, seed):
    store_id = seed["umhlanga"].id

    for item_id in (999999, seed["retired"].id):
        response = client.post(
            f"/api/stores/{store_id}/orders",
            json=order_payload([{"menu_item_id": item_id, "quantity": 1}]),
        )
        assert response.status_code == 400

    assert count_orders(db) == 0


def test_unknown_store_is_refused(client, seed):
    response = client.post(
        "/api/stores/999/orders",
        json=order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}]),
    )
    assert response.status_code == 404


# ---------- Input validation ----------

@pytest.mark.parametrize("quantity", [0, -1, 21, 1.5, "two"])
def test_bad_quantities_are_refused(client, db, seed, quantity):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([{"menu_item_id": seed["quarter"].id, "quantity": quantity}]),
    )
    assert response.status_code == 422
    assert count_orders(db) == 0


def test_empty_cart_is_refused(client, seed):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([]),
    )
    assert response.status_code == 422


def test_same_item_twice_is_refused(client, seed):
    item_id = seed["quarter"].id
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([
            {"menu_item_id": item_id, "quantity": 1},
            {"menu_item_id": item_id, "quantity": 1},
        ]),
    )
    assert response.status_code == 422


@pytest.mark.parametrize("mobile", ["abcdefghij", "12345", "0121234567", "08212345678", ""])
def test_bad_mobile_numbers_are_refused(client, seed, mobile):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}], mobile_number=mobile),
    )
    assert response.status_code == 422


@pytest.mark.parametrize("mobile", ["0821234567", "082 123 4567", "+27 82 123 4567", "27821234567"])
def test_valid_mobile_formats_are_stored_the_same_way(client, db, seed, mobile):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}], mobile_number=mobile),
    )
    assert response.status_code == 201
    assert db.scalar(select(Order.mobile_number)) == "0821234567"


@pytest.mark.parametrize("name", ["", "   ", "<script>", "1234", "x" * 51])
def test_bad_names_are_refused(client, seed, name):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}], customer_name=name),
    )
    assert response.status_code == 422


# ---------- Double tap on "Place order" ----------

def test_double_tap_creates_only_one_order(client, db, seed):
    payload = order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}])
    url = f"/api/stores/{seed['umhlanga'].id}/orders"

    first = client.post(url, json=payload)
    second = client.post(url, json=payload)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["order_number"] == second.json()["order_number"]
    assert count_orders(db) == 1


def test_same_key_for_a_different_store_is_refused(client, seed):
    payload = order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}])

    client.post(f"/api/stores/{seed['umhlanga'].id}/orders", json=payload)
    response = client.post(f"/api/stores/{seed['pinetown'].id}/orders", json=payload)

    assert response.status_code == 409


@pytest.mark.skipif(IS_SQLITE, reason="needs Postgres row locks (set TEST_DATABASE_URL)")
def test_simultaneous_double_tap_creates_only_one_order(client, db, seed):
    payload = order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 1}])
    url = f"/api/stores/{seed['umhlanga'].id}/orders"
    results = []

    def tap():
        results.append(client.post(url, json=payload))

    threads = [threading.Thread(target=tap) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert all(response.status_code == 201 for response in results)
    assert len({response.json()["order_number"] for response in results}) == 1
    assert count_orders(db) == 1


# ---------- Order numbers and tracking ----------

def test_each_store_has_its_own_order_numbers(client, seed):
    item = [{"menu_item_id": seed["quarter"].id, "quantity": 1}]

    u1 = client.post(f"/api/stores/{seed['umhlanga'].id}/orders", json=order_payload(item))
    u2 = client.post(f"/api/stores/{seed['umhlanga'].id}/orders", json=order_payload(item))
    p1 = client.post(f"/api/stores/{seed['pinetown'].id}/orders", json=order_payload(item))

    assert u1.json()["order_number"] == "U-001"
    assert u2.json()["order_number"] == "U-002"
    assert p1.json()["order_number"] == "P-001"


def test_customer_can_track_order_without_seeing_mobile_number(client, seed):
    created = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_payload([{"menu_item_id": seed["quarter"].id, "quantity": 3}]),
    ).json()

    response = client.get(f"/api/orders/{created['tracking_token']}")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["items"][0]["quantity"] == 3
    assert "mobile_number" not in body


def test_unknown_tracking_token_returns_404(client, seed):
    assert client.get(f"/api/orders/{uuid.uuid4()}").status_code == 404
    assert client.get("/api/orders/U-001").status_code == 422
