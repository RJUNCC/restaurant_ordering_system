"""Create, read, update and delete work for every table (one test per table)."""
import pytest

# (url, body to create, fields to update)
CRUD_CASES = [
    ("/customers/", {"name": "Zoe Kim", "phone": "704-555-0199", "address": "1 Test St, Charlotte, NC",
                     "email": "zoe.kim@example.com"}, {"phone": "704-555-0100"}),
    ("/menu/", {"name": "Onion Rings", "description": "Beer-battered rings", "price": 4.49, "calories": 410,
                "category": "side"}, {"price": 4.99}),
    ("/resources/", {"ingredient": "Onions", "amount": 500, "unit": "g"}, {"amount": 750}),
    ("/recipes/", {"menu_id": 7, "resource_id": 12, "amount": 50}, {"amount": 60}),
    ("/promotions/", {"promo_code": "TEST5", "end_date": "2099-01-01T00:00:00", "discount": 5}, {"discount": 7.5}),
    ("/payments/", {"type": "credit", "status": "pending", "amount": 12.5, "card_number": "4242424242424242"},
     {"status": "paid"}),
    ("/orders/", {"customer_id": 1, "order_type": "takeout", "description": "CRUD test"}, {"status": "preparing"}),
    ("/orderdetails/", {"order_id": 1, "menu_id": 7, "amount": 1}, {"amount": 2}),
    ("/reviews/", {"customer_id": 1, "menu_id": 1, "score": 4, "review_text": "Pretty good"}, {"score": 5}),
]


@pytest.mark.parametrize("url, body, changes", CRUD_CASES, ids=[case[0].strip("/") for case in CRUD_CASES])
def test_crud(api, url, body, changes):
    created = api.post(url, json=body)
    assert created.status_code == 200, created.text
    item_id = created.json()["id"]

    assert api.get(f"{url}{item_id}").status_code == 200
    assert item_id in [row["id"] for row in api.get(url).json()]

    updated = api.put(f"{url}{item_id}", json=changes)
    assert updated.status_code == 200, updated.text
    for field, value in changes.items():
        assert updated.json()[field] == value

    assert api.delete(f"{url}{item_id}").status_code == 204
    assert api.get(f"{url}{item_id}").status_code == 404


def test_read_missing_id_returns_404(api):
    for url, _, _ in CRUD_CASES:
        assert api.get(f"{url}99999").status_code == 404


def test_payment_keeps_only_last_four_digits(api):
    response = api.post("/payments/", json={"type": "debit", "status": "paid", "amount": 9.99,
                                            "card_number": "5500 0000 0000 0004"})
    assert response.status_code == 200
    assert response.json()["card_number"] == "0004"
