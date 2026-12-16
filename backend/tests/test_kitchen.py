"""Moving an order from placed to collected."""

KITCHEN = {"X-Staff-Pin": "1111"}


def kitchen_orders(client, seed):
    return client.get(f"/api/stores/{seed['umhlanga'].id}/kitchen/orders", headers=KITCHEN).json()


def advance(client, seed, order_id, current_status):
    return client.post(
        f"/api/stores/{seed['umhlanga'].id}/kitchen/orders/{order_id}/advance",
        headers=KITCHEN,
        json={"current_status": current_status},
    )


def test_order_goes_from_placed_to_collected(client, seed, place_order):
    order = place_order()
    order_id = kitchen_orders(client, seed)[0]["id"]

    for current, expected in [("PENDING", "PREPARING"), ("PREPARING", "READY"), ("READY", "COLLECTED")]:
        response = advance(client, seed, order_id, current)
        assert response.status_code == 200
        assert response.json()["status"] == expected

        # The customer's tracking page sees the same status.
        tracked = client.get(f"/api/orders/{order['tracking_token']}").json()
        assert tracked["status"] == expected

    # Collected orders leave the kitchen screen.
    assert kitchen_orders(client, seed) == []


def test_double_tap_cannot_skip_a_step(client, seed, place_order):
    place_order()
    order_id = kitchen_orders(client, seed)[0]["id"]

    first = advance(client, seed, order_id, "PENDING")
    second = advance(client, seed, order_id, "PENDING")  # same button tapped again

    assert first.status_code == 200
    assert second.status_code == 409
    assert kitchen_orders(client, seed)[0]["status"] == "PREPARING"


def test_collected_order_cannot_move_further(client, seed, place_order):
    place_order()
    order_id = kitchen_orders(client, seed)[0]["id"]

    for status in ("PENDING", "PREPARING", "READY"):
        advance(client, seed, order_id, status)

    assert advance(client, seed, order_id, "COLLECTED").status_code == 409


def test_invalid_status_is_refused(client, seed, place_order):
    place_order()
    order_id = kitchen_orders(client, seed)[0]["id"]

    assert advance(client, seed, order_id, "COOKED").status_code == 422


def test_kitchen_queue_is_oldest_first(client, seed, place_order):
    first = place_order(name="First")
    second = place_order(name="Second")

    numbers = [o["order_number"] for o in kitchen_orders(client, seed)]
    assert numbers == [first["order_number"], second["order_number"]]


def test_ready_sms_is_printed_to_the_console(client, seed, place_order, capsys):
    order = place_order()
    order_id = kitchen_orders(client, seed)[0]["id"]

    advance(client, seed, order_id, "PENDING")
    assert "[SMS" not in capsys.readouterr().out

    advance(client, seed, order_id, "PREPARING")
    output = capsys.readouterr().out
    assert "[SMS to 0821234567]" in output
    assert order["order_number"] in output
