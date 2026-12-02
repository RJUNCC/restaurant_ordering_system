"""Guest checkout, payment, stock and order tracking (questions 1.2, 1.3, 2.1-2.4, 2.7)."""
from decimal import Decimal

from api.models.resources import Resource

GUEST = {
    "name": "Test Guest",
    "phone": "980-555-0199",
    "address": "1 Test Ln, Charlotte, NC",
    "order_type": "delivery",
}


def stock(session_factory, ingredient):
    db = session_factory()
    try:
        return db.query(Resource).filter(Resource.ingredient == ingredient).one().amount
    finally:
        db.close()


def test_checkout_with_promo_and_card(api, seeded_db):
    response = api.post("/orders/checkout", json={
        **GUEST,
        "items": [{"menu_id": 1, "amount": 2}, {"menu_id": 8, "amount": 1}],  # 2 Classic Burgers + Lemonade
        "promo_code": "FALL20",
        "payment": {"type": "credit", "card_number": "4111 1111 1111 1111"},
    })
    assert response.status_code == 200, response.text
    order = response.json()
    assert order["total_price"] == 19.98          # (2 x 10.99 + 2.99) - 20%
    assert order["status"] == "pending"
    assert order["order_type"] == "delivery"
    assert order["tracking_number"]
    assert order["payment"]["status"] == "paid"
    assert order["payment"]["card_number"] == "1111"
    assert stock(seeded_db, "Beef Patty") == Decimal("38")  # 40 in stock - 2 burgers


def test_checkout_rejects_when_ingredients_run_out(api, seeded_db):
    response = api.post("/orders/checkout", json={**GUEST, "items": [{"menu_id": 2, "amount": 3}]})
    assert response.status_code == 400
    assert "Avocado" in response.json()["detail"]
    assert stock(seeded_db, "Avocado") == Decimal("2")  # nothing deducted


def test_expired_promo_does_not_deduct_stock(api, seeded_db):
    response = api.post("/orders/checkout", json={**GUEST, "items": [{"menu_id": 1, "amount": 1}],
                                                  "promo_code": "SUMMER15"})
    assert response.status_code == 400
    assert stock(seeded_db, "Beef Patty") == Decimal("40")


def test_unknown_promo_code(api):
    response = api.post("/orders/checkout", json={**GUEST, "items": [{"menu_id": 1, "amount": 1}],
                                                  "promo_code": "NOPE"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid promo code"


def test_invalid_card_number_is_rejected(api):
    response = api.post("/orders/checkout", json={**GUEST, "items": [{"menu_id": 1, "amount": 1}],
                                                  "payment": {"type": "credit", "card_number": "1234"}})
    assert response.status_code == 422


def test_pay_later_then_block_second_payment(api):
    order = api.post("/orders/checkout", json={**GUEST, "items": [{"menu_id": 7, "amount": 1}]}).json()
    assert order["payment"] is None

    paid = api.post(f"/orders/{order['id']}/pay", json={"type": "debit", "card_number": "5500-0000-0000-0004"})
    assert paid.status_code == 200
    assert paid.json()["payment"]["amount"] == 3.49

    again = api.post(f"/orders/{order['id']}/pay", json={"type": "debit", "card_number": "5500000000000004"})
    assert again.status_code == 400


def test_cannot_pay_canceled_order(api):
    # OROS1005 is canceled in the seed data
    order_id = api.get("/orders/track/OROS1005").json()["id"]
    response = api.post(f"/orders/{order_id}/pay", json={"type": "credit", "card_number": "4111111111111111"})
    assert response.status_code == 400


def test_track_order_by_tracking_number(api):
    response = api.get("/orders/track/OROS1008")
    assert response.status_code == 200
    assert response.json()["status"] == "preparing"
    assert api.get("/orders/track/NOTREAL").status_code == 404


def test_staff_filter_orders_by_status(api):
    pending = api.get("/orders/?status=pending").json()
    assert [order["tracking_number"] for order in pending] == ["OROS1009"]
    assert api.get("/orders/?status=bogus").status_code == 422
