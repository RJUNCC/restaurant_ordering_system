from datetime import datetime, timezone

from fastapi import HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..models import promotions as model


def _db_error(db: Session, e: SQLAlchemyError):
    db.rollback()
    error = str(getattr(e, "orig", e))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)


def create(db: Session, request):

    now = datetime.now(timezone.utc)
    if request.end_date and request.end_date < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End date cannot be before today")
        
    if request.start_date and request.end_date and request.end_date < request.start_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End date cannot be before start date")

    if request.discount and not (0.0 < request.discount <= 100.0):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Discount must be between 0 and 100")

    new_item = model.Promotion(**request.model_dump())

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
    now = datetime.now(timezone.utc)
    if request.end_date and request.end_date < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End date cannot be before today")
        
    if request.start_date and request.end_date and request.end_date < request.start_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End date cannot be before start date")

    if request.discount and not (0.0 < request.discount <= 100.0):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Discount must be between 0 and 100")
        
    try:
        item = db.query(model.Promotion).filter(model.Promotion.id == item_id)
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
        item = db.query(model.Promotion).filter(model.Promotion.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        item.delete(synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
