from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Response
from sqlalchemy import and_, case, func
from sqlalchemy.exc import SQLAlchemyError
from ..models import menu as model
from ..models import order_details as detail_model
from ..models import orders as order_model
from ..models import reviews as review_model


def _db_error(db: Session, e: SQLAlchemyError):
    db.rollback()
    error = str(getattr(e, "orig", e))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)


def create(db: Session, request):
    new_item = model.Menu(**request.model_dump())

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except SQLAlchemyError as e:
        _db_error(db, e)

    return new_item


def read_all(db: Session, category: str = None, search: str = None):
    """List menu items, optionally filtered by category and/or a name search.

    Both filters are case-insensitive: ?category=Vegetarian matches "vegetarian",
    and ?search=burger matches "Classic Burger" and "Veggie Burger".
    """
    try:
        query = db.query(model.Menu)
        if category:
            query = query.filter(func.lower(model.Menu.category) == category.strip().lower())
        if search:
            query = query.filter(func.lower(model.Menu.name).contains(search.strip().lower()))
        result = query.order_by(model.Menu.id).all()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return result


def read_categories(db: Session):
    """Distinct food categories, so customers know what they can filter by."""
    try:
        rows = (
            db.query(model.Menu.category)
            .filter(model.Menu.category.isnot(None))
            .distinct()
            .order_by(model.Menu.category)
            .all()
        )
    except SQLAlchemyError as e:
        _db_error(db, e)
    return [row[0] for row in rows]


def read_one(db: Session, item_id):
    try:
        item = db.query(model.Menu).filter(model.Menu.id == item_id).first()
    except SQLAlchemyError as e:
        _db_error(db, e)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
    return item


def update(db: Session, item_id, request):
    try:
        item = db.query(model.Menu).filter(model.Menu.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        update_data = request.model_dump(exclude_unset=True)
        item.update(update_data, synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return item.first()


def delete(db: Session, item_id):
    try:
        item = db.query(model.Menu).filter(model.Menu.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        item.delete(synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def ratings(db: Session, max_average: float = None):
    """Average review score and review count for every dish, worst-rated first.

    Pass max_average (e.g. 2.5) to keep only dishes customers rated poorly.
    Dishes with no reviews are listed last with average_score = null.
    """
    Review = review_model.Review
    average = func.avg(Review.score)
    try:
        query = (
            db.query(
                model.Menu.id,
                model.Menu.name,
                model.Menu.category,
                average.label("average_score"),
                func.count(Review.id).label("review_count"),
            )
            .outerjoin(Review, Review.menu_id == model.Menu.id)
            .group_by(model.Menu.id, model.Menu.name, model.Menu.category)
        )
        if max_average is not None:
            query = query.having(average <= max_average)
        rows = query.order_by(case((average.is_(None), 1), else_=0), average, model.Menu.id).all()
    except SQLAlchemyError as e:
        _db_error(db, e)

    return [
        {
            "menu_id": row.id,
            "name": row.name,
            "category": row.category,
            "average_score": round(float(row.average_score), 2) if row.average_score is not None else None,
            "review_count": row.review_count,
        }
        for row in rows
    ]


def popularity(db: Session, limit: int = None):
    """How often each dish is ordered, least popular first.

    Canceled orders are not counted. Dishes nobody ordered appear with 0.
    """
    Order = order_model.Order
    OrderDetail = detail_model.OrderDetail
    counted = Order.id.isnot(None)
    quantity = func.coalesce(func.sum(case((counted, OrderDetail.amount), else_=0)), 0)
    try:
        query = (
            db.query(
                model.Menu.id,
                model.Menu.name,
                model.Menu.category,
                quantity.label("quantity_ordered"),
                func.count(func.distinct(Order.id)).label("order_count"),
            )
            .outerjoin(OrderDetail, OrderDetail.menu_id == model.Menu.id)
            .outerjoin(
                Order,
                and_(Order.id == OrderDetail.order_id, Order.status != order_model.OrderStatus.canceled),
            )
            .group_by(model.Menu.id, model.Menu.name, model.Menu.category)
            .order_by(quantity, model.Menu.id)
        )
        if limit:
            query = query.limit(limit)
        rows = query.all()
    except SQLAlchemyError as e:
        _db_error(db, e)

    return [
        {
            "menu_id": row.id,
            "name": row.name,
            "category": row.category,
            "quantity_ordered": int(row.quantity_ordered),
            "order_count": row.order_count,
        }
        for row in rows
    ]
