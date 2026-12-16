"""Manager: menu edits, sold out, and the end-of-day summary."""

from decimal import Decimal

import pytest


MANAGER = {"X-Staff-Pin": "9111"}           # Umhlanga
PINETOWN_MANAGER = {"X-Staff-Pin": "9222"}
KITCHEN = {"X-Staff-Pin": "1111"}


def manager_url(seed, path, store="umhlanga"):
    return f"/api/stores/{seed[store].id}/manager{path}"


def customer_menu_item(client, seed, item, store="umhlanga"):
    categories = client.get(f"/api/stores/{seed[store].id}/menu").json()
    for category in categories:
        for menu_item in category["items"]:
            if menu_item["id"] == seed[item].id:
                return menu_item
    return None


# ---------- Editing the shared menu ----------

def test_price_change_shows_at_both_stores(client, seed):
    response = client.patch(manager_url(seed, f"/menu-items/{seed['quarter'].id}"),
                            headers=MANAGER, json={"price": "35.99"})
    assert response.status_code == 200

    for store in ("umhlanga", "pinetown"):
        assert customer_menu_item(client, seed, "quarter", store)["price"] == "35.99"


def test_price_change_does_not_change_old_orders(client, seed, place_order):
    old_order = place_order(item="quarter")

    client.patch(manager_url(seed, f"/menu-items/{seed['quarter'].id}"),
                 headers=MANAGER, json={"price": "99.00"})

    tracked = client.get(f"/api/orders/{old_order['tracking_token']}").json()
    assert tracked["total"] == "32.99"

    new_order = place_order(item="quarter")
    assert new_order["total"] == "99.00"


@pytest.mark.parametrize("body", [
    {"price": "-5"},
    {"price": "0"},
    {"price": "12.345"},
    {"price": "100000"},
    {"price": "abc"},
    {"price": None},
    {"name": "   "},
    {"name": "x" * 151},
])
def test_bad_menu_edits_are_refused(client, seed, body):
    response = client.patch(manager_url(seed, f"/menu-items/{seed['quarter'].id}"),
                            headers=MANAGER, json=body)
    assert response.status_code == 422


def test_hidden_item_disappears_from_customer_menu(client, seed):
    client.patch(manager_url(seed, f"/menu-items/{seed['half'].id}"),
                 headers=MANAGER, json={"is_active": False})

    assert customer_menu_item(client, seed, "half") is None


def test_add_menu_item_appears_at_both_stores(client, seed):
    response = client.post(manager_url(seed, "/menu-items"), headers=MANAGER, json={
        "category_id": seed["quarter"].category_id,
        "name": "Full Chicken",
        "price": "124.99",
    })
    assert response.status_code == 201

    for store in ("umhlanga", "pinetown"):
        names = [i["name"] for c in client.get(f"/api/stores/{seed[store].id}/menu").json() for i in c["items"]]
        assert "Full Chicken" in names


def test_duplicate_menu_item_name_is_refused(client, seed):
    response = client.post(manager_url(seed, "/menu-items"), headers=MANAGER, json={
        "category_id": seed["quarter"].category_id,
        "name": "1/4 chicken",
        "price": "10",
    })
    assert response.status_code == 409


# ---------- Sold out (per store) ----------

def test_sold_out_only_affects_this_store(client, seed):
    response = client.put(manager_url(seed, f"/menu-items/{seed['half'].id}/availability"),
                          headers=MANAGER, json={"is_available": False})
    assert response.status_code == 204

    assert customer_menu_item(client, seed, "half", "umhlanga")["is_available"] is False
    assert customer_menu_item(client, seed, "half", "pinetown")["is_available"] is True


def test_sold_out_can_be_undone(client, seed, place_order):
    url = manager_url(seed, f"/menu-items/{seed['half'].id}/availability")

    client.put(url, headers=MANAGER, json={"is_available": False})
    client.put(url, headers=MANAGER, json={"is_available": True})

    assert place_order(item="half")["total"] == "64.99"


# ---------- End-of-day summary ----------

def test_summary_counts_only_this_store(client, seed, place_order):
    order = place_order(item="quarter", quantity=2)   # 65.98
    place_order(item="half")                          # 64.99
    place_order(store="pinetown", item="half", quantity=5)

    # Collect the first Umhlanga order.
    order_id = next(
        o["id"] for o in client.get(f"/api/stores/{seed['umhlanga'].id}/kitchen/orders", headers=KITCHEN).json()
        if o["order_number"] == order["order_number"]
    )
    for status in ("PENDING", "PREPARING", "READY"):
        client.post(f"/api/stores/{seed['umhlanga'].id}/kitchen/orders/{order_id}/advance",
                    headers=KITCHEN, json={"current_status": status})

    client.put(manager_url(seed, f"/menu-items/{seed['half'].id}/availability"),
               headers=MANAGER, json={"is_available": False})

    summary = client.get(manager_url(seed, "/summary"), headers=MANAGER).json()

    assert summary["store_name"] == "Umhlanga"
    assert summary["total_orders"] == 2
    assert summary["collected_orders"] == 1
    assert summary["open_orders"] == 1
    assert Decimal(summary["total_sales"]) == Decimal("130.97")
    assert Decimal(summary["collected_sales"]) == Decimal("65.98")
    assert Decimal(summary["average_order_value"]) == Decimal("65.49")  # 130.97 / 2, rounded
    assert summary["top_items"][0] == {"name": "1/4 Chicken", "quantity": 2, "revenue": "65.98"}
    assert summary["sold_out_items"] == ["1/2 Chicken"]


def test_summary_for_a_day_with_no_orders(client, seed):
    summary = client.get(manager_url(seed, "/summary?day=2020-01-01"), headers=MANAGER).json()

    assert summary["total_orders"] == 0
    assert Decimal(summary["total_sales"]) == 0
    assert summary["top_items"] == []


def test_summary_rejects_a_bad_date(client, seed):
    response = client.get(manager_url(seed, "/summary?day=yesterday"), headers=MANAGER)
    assert response.status_code == 422
