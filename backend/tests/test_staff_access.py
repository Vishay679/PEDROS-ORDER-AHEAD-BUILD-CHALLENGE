"""Staff PINs and keeping the two stores' data apart."""

import pytest


def pin(value):
    return {"X-Staff-Pin": value}


UMHLANGA_KITCHEN = pin("1111")
UMHLANGA_MANAGER = pin("9111")
PINETOWN_KITCHEN = pin("2222")


# ---------- PIN checks ----------

def test_check_pin_returns_the_role(client, seed):
    url = f"/api/stores/{seed['umhlanga'].id}/staff/check-pin"

    assert client.post(url, headers=UMHLANGA_KITCHEN).json() == {"role": "KITCHEN"}
    assert client.post(url, headers=UMHLANGA_MANAGER).json() == {"role": "MANAGER"}


@pytest.mark.parametrize("headers", [{}, pin("0000"), pin("abcd"), pin("11111"), pin("")])
def test_kitchen_screen_needs_the_right_pin(client, seed, headers):
    response = client.get(f"/api/stores/{seed['umhlanga'].id}/kitchen/orders", headers=headers)
    assert response.status_code == 401


def test_kitchen_pin_cannot_open_the_manager_screen(client, seed):
    response = client.get(f"/api/stores/{seed['umhlanga'].id}/manager/menu", headers=UMHLANGA_KITCHEN)
    assert response.status_code == 403


def test_manager_pin_can_open_the_kitchen_screen(client, seed):
    response = client.get(f"/api/stores/{seed['umhlanga'].id}/kitchen/orders", headers=UMHLANGA_MANAGER)
    assert response.status_code == 200


def test_too_many_wrong_pins_locks_out_for_a_while(client, seed):
    url = f"/api/stores/{seed['umhlanga'].id}/kitchen/orders"

    for _ in range(5):
        assert client.get(url, headers=pin("0000")).status_code == 401

    # Even the right PIN is refused during the lockout...
    assert client.get(url, headers=UMHLANGA_KITCHEN).status_code == 429

    # ...but the other store is not affected.
    other = f"/api/stores/{seed['pinetown'].id}/kitchen/orders"
    assert client.get(other, headers=PINETOWN_KITCHEN).status_code == 200


# ---------- Store separation ----------

def test_umhlanga_pin_cannot_open_pinetown_screens(client, seed):
    pinetown = seed["pinetown"].id

    assert client.get(f"/api/stores/{pinetown}/kitchen/orders", headers=UMHLANGA_KITCHEN).status_code == 401
    assert client.get(f"/api/stores/{pinetown}/manager/menu", headers=UMHLANGA_MANAGER).status_code == 401


def test_kitchen_only_sees_its_own_store_orders(client, seed, place_order):
    place_order(store="umhlanga", name="Thandi")
    place_order(store="pinetown", name="Lerato")

    umhlanga_orders = client.get(
        f"/api/stores/{seed['umhlanga'].id}/kitchen/orders", headers=UMHLANGA_KITCHEN
    ).json()
    pinetown_orders = client.get(
        f"/api/stores/{seed['pinetown'].id}/kitchen/orders", headers=PINETOWN_KITCHEN
    ).json()

    assert [o["customer_name"] for o in umhlanga_orders] == ["Thandi"]
    assert [o["customer_name"] for o in pinetown_orders] == ["Lerato"]


def test_cannot_move_another_stores_order(client, seed, place_order):
    pinetown_order = place_order(store="pinetown")
    pinetown_order_id = client.get(
        f"/api/stores/{seed['pinetown'].id}/kitchen/orders", headers=PINETOWN_KITCHEN
    ).json()[0]["id"]

    # Umhlanga kitchen tries to move a Pinetown order using its own store URL.
    response = client.post(
        f"/api/stores/{seed['umhlanga'].id}/kitchen/orders/{pinetown_order_id}/advance",
        headers=UMHLANGA_KITCHEN,
        json={"current_status": "PENDING"},
    )

    assert response.status_code == 404
    assert client.get(f"/api/orders/{pinetown_order['tracking_token']}").json()["status"] == "PENDING"


def test_board_only_shows_its_own_store(client, seed, place_order):
    umhlanga_order = place_order(store="umhlanga")
    place_order(store="pinetown")

    board = client.get(f"/api/stores/{seed['umhlanga'].id}/board").json()

    assert board["preparing"] == [umhlanga_order["order_number"]]
    assert "Thandi" not in str(board)  # numbers only, no names
