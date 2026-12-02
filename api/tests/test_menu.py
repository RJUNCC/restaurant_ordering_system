"""Menu search and the dish ratings / popularity reports (questions 1.4, 1.5, 2.5)."""


def names(rows):
    return [row["name"] for row in rows]


def test_filter_menu_by_category_ignores_case(api):
    response = api.get("/menu/?category=Vegetarian")
    assert response.status_code == 200
    assert names(response.json()) == ["Veggie Burger", "Margherita Flatbread"]


def test_search_menu_by_name(api):
    response = api.get("/menu/?search=burger")
    assert names(response.json()) == ["Classic Burger", "Veggie Burger"]


def test_category_and_search_together(api):
    assert names(api.get("/menu/?category=vegetarian&search=burger").json()) == ["Veggie Burger"]


def test_unknown_category_returns_empty_list(api):
    assert api.get("/menu/?category=dessert").json() == []


def test_list_categories(api):
    assert api.get("/menu/categories").json() == ["classic", "drink", "kids", "low fat", "side", "spicy", "vegetarian"]


def test_ratings_list_worst_dish_first(api):
    rows = api.get("/menu/ratings").json()
    assert rows[0] == {"menu_id": 2, "name": "Veggie Burger", "category": "vegetarian",
                       "average_score": 1.5, "review_count": 2}
    # dishes nobody reviewed come last
    assert rows[-1]["review_count"] == 0 and rows[-1]["average_score"] is None


def test_ratings_only_poorly_rated(api):
    rows = api.get("/menu/ratings?max_average=2.5").json()
    assert names(rows) == ["Veggie Burger", "Margherita Flatbread"]


def test_popularity_least_ordered_first_and_skips_canceled_orders(api):
    rows = api.get("/menu/popularity").json()
    by_name = {row["name"]: row for row in rows}
    # Kids Chicken Tenders: 2 on a canceled order (not counted) + 1 on an active order
    assert by_name["Kids Chicken Tenders"]["quantity_ordered"] == 1
    assert by_name["Classic Burger"]["quantity_ordered"] == 6
    quantities = [row["quantity_ordered"] for row in rows]
    assert quantities == sorted(quantities)


def test_popularity_limit(api):
    assert len(api.get("/menu/popularity?limit=3").json()) == 3


def test_reviews_filtered_by_dish_and_score(api):
    rows = api.get("/reviews/?menu_id=2&max_score=2").json()
    assert [row["score"] for row in rows] == [1, 2]
    assert all(row["menu_id"] == 2 for row in rows)
