"""Promo code validation (question 1.6)."""


def test_create_promo_with_expiration_date(api):
    response = api.post("/promotions/", json={"promo_code": "WINTER30", "start_date": "2026-12-01T00:00:00",
                                              "end_date": "2099-02-28T23:59:00", "discount": 30})
    assert response.status_code == 200
    assert response.json()["end_date"] == "2099-02-28T23:59:00"


def test_timezone_aware_dates_are_accepted(api):
    # regression: comparing an aware date with a naive one used to raise a 500
    response = api.post("/promotions/", json={"promo_code": "UTC10", "end_date": "2099-01-01T00:00:00Z",
                                              "discount": 10})
    assert response.status_code == 200


def test_end_date_before_start_date(api):
    response = api.post("/promotions/", json={"promo_code": "BAD1", "start_date": "2099-12-10T00:00:00",
                                              "end_date": "2099-12-05T00:00:00", "discount": 10})
    assert response.status_code == 400


def test_end_date_in_the_past(api):
    response = api.post("/promotions/", json={"promo_code": "OLD", "end_date": "2020-01-01T00:00:00",
                                              "discount": 10})
    assert response.status_code == 400


def test_discount_must_be_between_0_and_100(api):
    response = api.post("/promotions/", json={"promo_code": "HUGE", "end_date": "2099-01-01T00:00:00",
                                              "discount": 150})
    assert response.status_code == 400
    assert response.json()["detail"] == "Discount must be between 0 and 100"


def test_duplicate_promo_code_is_rejected(api):
    response = api.post("/promotions/", json={"promo_code": "FALL20", "end_date": "2099-01-01T00:00:00",
                                              "discount": 5})
    assert response.status_code == 400
