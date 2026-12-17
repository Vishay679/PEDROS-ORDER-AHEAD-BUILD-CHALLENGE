"""Bugs found by trying to break the app (stress and edge-case testing).
Each test failed before its fix."""

import uuid

import pytest


TOO_BIG = 2_147_483_648            # one more than a Postgres INTEGER can hold
KITCHEN = {"X-Staff-Pin": "1111"}
MANAGER = {"X-Staff-Pin": "9111"}


def order_body(seed, **overrides):
    body = {
        "customer_name": "Thandi",
        "mobile_number": "0821234567",
        "idempotency_key": str(uuid.uuid4()),
        "items": [{"menu_item_id": seed["quarter"].id, "quantity": 1}],
    }
    body.update(overrides)
    return body


# ---------- Huge ids used to crash with a 500 ("integer out of range") ----------

@pytest.mark.parametrize("method, path", [
    ("get", f"/api/stores/{TOO_BIG}/menu"),
    ("get", f"/api/stores/{TOO_BIG}/board"),
    ("get", "/api/stores/99999999999999999999/menu"),
    ("get", f"/api/stores/{TOO_BIG}/kitchen/orders"),
    ("post", f"/api/stores/1/kitchen/orders/{TOO_BIG}/advance"),
    ("patch", f"/api/stores/1/manager/menu-items/{TOO_BIG}"),
    ("put", f"/api/stores/1/manager/menu-items/{TOO_BIG}/availability"),
    ("get", "/api/stores/0/menu"),
    ("get", "/api/stores/-1/menu"),
])
def test_out_of_range_ids_in_the_url_are_refused(client, seed, method, path):
    body = {"current_status": "PENDING"} if "advance" in path else {"is_available": True} if "availability" in path else {"price": "10"}
    response = getattr(client, method)(path, headers=MANAGER, **({} if method == "get" else {"json": body}))
    assert response.status_code == 422


def test_out_of_range_ids_in_the_body_are_refused(client, seed):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_body(seed, items=[{"menu_item_id": TOO_BIG, "quantity": 1}]),
    )
    assert response.status_code == 422

    response = client.post(f"/api/stores/{TOO_BIG}/orders", json=order_body(seed))
    assert response.status_code == 422

    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/manager/menu-items",
        headers=MANAGER,
        json={"category_id": TOO_BIG, "name": "X", "price": "1"},
    )
    assert response.status_code == 422


# ---------- Extreme summary dates used to crash with a 500 ----------

@pytest.mark.parametrize("day", ["0001-01-01", "9999-12-31", "2019-12-31", "2101-01-01"])
def test_summary_refuses_dates_outside_a_sensible_range(client, seed, day):
    response = client.get(f"/api/stores/{seed['umhlanga'].id}/manager/summary?day={day}", headers=MANAGER)
    assert response.status_code == 422


# ---------- Mobile numbers: only the digits 0-9 ----------

@pytest.mark.parametrize("mobile", ["08٢١٢٣٤٥٦٧", "٠٨٢١٢٣٤٥٦٧", "０８２１２３４５６７"])
def test_mobile_numbers_with_non_ascii_digits_are_refused(client, seed, mobile):
    response = client.post(f"/api/stores/{seed['umhlanga'].id}/orders", json=order_body(seed, mobile_number=mobile))
    assert response.status_code == 422


# ---------- Names ----------

@pytest.mark.parametrize("name", ["---", "'", "- ' -"])
def test_names_without_any_letter_are_refused(client, seed, name):
    response = client.post(f"/api/stores/{seed['umhlanga'].id}/orders", json=order_body(seed, customer_name=name))
    assert response.status_code == 422


def test_accent_typed_as_a_separate_mark_is_accepted(client, seed):
    # "Zoe" + U+0301 (combining acute accent), as some phone keyboards send it
    response = client.post(f"/api/stores/{seed['umhlanga'].id}/orders", json=order_body(seed, customer_name="Zoe\u0301"))
    assert response.status_code == 201
    assert response.json()["customer_name"] == "Zoé"


# ---------- Quantities and ids must be real whole numbers ----------

@pytest.mark.parametrize("quantity", [True, "3", 2.0])
def test_quantity_must_be_a_real_whole_number(client, seed, quantity):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_body(seed, items=[{"menu_item_id": seed["quarter"].id, "quantity": quantity}]),
    )
    assert response.status_code == 422


def test_menu_item_id_must_be_a_real_whole_number(client, seed):
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/orders",
        json=order_body(seed, items=[{"menu_item_id": str(seed["quarter"].id), "quantity": 1}]),
    )
    assert response.status_code == 422
