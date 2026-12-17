"""Item choices (nice-to-have): e.g. picking a basting for chicken wings."""

import uuid
from decimal import Decimal


KITCHEN = {"X-Staff-Pin": "1111"}


def place(client, seed, items, store="umhlanga"):
    return client.post(
        f"/api/stores/{seed[store].id}/orders",
        json={
            "customer_name": "Thandi",
            "mobile_number": "0821234567",
            "idempotency_key": str(uuid.uuid4()),
            "items": items,
        },
    )


def test_menu_lists_an_items_choices(client, seed):
    items = {i["name"]: i for c in client.get(f"/api/stores/{seed['umhlanga'].id}/menu").json() for i in c["items"]}

    assert items["4 Wings"]["choice_label"] == "Basting"
    assert items["4 Wings"]["choices"] == ["Lemon & Herb", "Mild", "Hot"]
    assert items["1/4 Chicken"]["choices"] == []


def test_order_with_a_choice_is_saved_and_shown(client, seed):
    response = place(client, seed, [{"menu_item_id": seed["wings"].id, "quantity": 2, "choice": "Hot"}])

    assert response.status_code == 201
    line = response.json()["items"][0]
    assert line["choice"] == "Hot"
    assert Decimal(line["subtotal"]) == Decimal("79.98")  # choices never change the price

    # The kitchen sees the basting too.
    ticket = client.get(f"/api/stores/{seed['umhlanga'].id}/kitchen/orders", headers=KITCHEN).json()[0]
    assert ticket["items"][0]["choice"] == "Hot"


def test_choice_is_required_when_the_item_has_choices(client, seed):
    response = place(client, seed, [{"menu_item_id": seed["wings"].id, "quantity": 1}])

    assert response.status_code == 400
    assert response.json()["detail"] == "Please choose a basting for 4 Wings"


def test_made_up_choice_is_refused(client, seed):
    response = place(client, seed, [{"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "Nuclear"}])

    assert response.status_code == 400
    assert "not a basting" in response.json()["detail"]


def test_choice_on_an_item_without_choices_is_refused(client, seed):
    response = place(client, seed, [{"menu_item_id": seed["quarter"].id, "quantity": 1, "choice": "Hot"}])

    assert response.status_code == 400
    assert response.json()["detail"] == "1/4 Chicken has no choices"


def test_same_item_with_two_different_choices_is_two_lines(client, seed):
    response = place(client, seed, [
        {"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "Hot"},
        {"menu_item_id": seed["wings"].id, "quantity": 2, "choice": "Mild"},
    ])

    assert response.status_code == 201
    lines = {line["choice"]: line["quantity"] for line in response.json()["items"]}
    assert lines == {"Hot": 1, "Mild": 2}
    assert Decimal(response.json()["total"]) == Decimal("119.97")


def test_same_item_with_the_same_choice_twice_is_refused(client, seed):
    response = place(client, seed, [
        {"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "Hot"},
        {"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "Hot"},
    ])

    assert response.status_code == 422


def test_choice_that_is_too_long_is_refused(client, seed):
    response = place(client, seed, [{"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "x" * 51}])

    assert response.status_code == 422


def test_sold_out_still_applies_to_items_with_choices(client, db, seed):
    from sqlalchemy import select
    from app.models import StoreItemAvailability

    availability = db.scalar(select(StoreItemAvailability).where(
        StoreItemAvailability.store_id == seed["umhlanga"].id,
        StoreItemAvailability.menu_item_id == seed["wings"].id,
    ))
    availability.is_available = False
    db.commit()

    response = place(client, seed, [
        {"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "Hot"},
        {"menu_item_id": seed["wings"].id, "quantity": 1, "choice": "Mild"},
    ])
    assert response.status_code == 409
