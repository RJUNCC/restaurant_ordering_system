from datetime import datetime

from fastapi import HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..models import promotions as model


def _db_error(db: Session, e: SQLAlchemyError):
    db.rollback()
    error = str(getattr(e, "orig", e))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)


def _naive(value):
    """Store and compare promo dates as naive local time.

    MySQL DATETIME columns drop the timezone, and checkout compares against
    datetime.now(), so a timezone-aware value from the client is converted to
    local time first. Comparing aware and naive datetimes would raise a
    TypeError (HTTP 500).
    """
    if value is not None and value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


def _validate(request):
    """Reject promo dates in the past, reversed date ranges and bad discounts."""
    start_date = _naive(request.start_date)
    end_date = _naive(request.end_date)

    if end_date and end_date < datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End date cannot be before today")

    if start_date and end_date and end_date < start_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End date cannot be before start date")

    if request.discount is not None and not (0.0 < request.discount <= 100.0):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Discount must be between 0 and 100")


def create(db: Session, request):
    _validate(request)

    data = request.model_dump()
    data["start_date"] = _naive(data["start_date"])
    data["end_date"] = _naive(data["end_date"])
    new_item = model.Promotion(**data)

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except SQLAlchemyError as e:
        _db_error(db, e)

    return new_item


def read_all(db: Session):
    try:
        result = db.query(model.Promotion).all()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return result


def read_one(db: Session, item_id):
    try:
        item = db.query(model.Promotion).filter(model.Promotion.id == item_id).first()
    except SQLAlchemyError as e:
        _db_error(db, e)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
    return item


def update(db: Session, item_id, request):
    _validate(request)

    try:
        item = db.query(model.Promotion).filter(model.Promotion.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        update_data = request.model_dump(exclude_unset=True)
        for key in ("start_date", "end_date"):
            if key in update_data:
                update_data[key] = _naive(update_data[key])
        item.update(update_data, synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return item.first()


def delete(db: Session, item_id):
    try:
        item = db.query(model.Promotion).filter(model.Promotion.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        item.delete(synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
