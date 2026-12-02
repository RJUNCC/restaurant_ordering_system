from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Response
from sqlalchemy.exc import SQLAlchemyError
from ..models import reviews as model


def _db_error(db: Session, e: SQLAlchemyError):
    db.rollback()
    error = str(getattr(e, "orig", e))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)


def create(db: Session, request):
    new_item = model.Review(**request.model_dump())

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except SQLAlchemyError as e:
        _db_error(db, e)

    return new_item


def read_all(db: Session, menu_id: int = None, max_score: int = None):
    """List reviews, optionally only for one dish and/or at or below a score."""
    try:
        query = db.query(model.Review)
        if menu_id is not None:
            query = query.filter(model.Review.menu_id == menu_id)
        if max_score is not None:
            query = query.filter(model.Review.score <= max_score)
        result = query.order_by(model.Review.score, model.Review.id).all()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return result


def read_one(db: Session, item_id):
    try:
        item = db.query(model.Review).filter(model.Review.id == item_id).first()
    except SQLAlchemyError as e:
        _db_error(db, e)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
    return item


def update(db: Session, item_id, request):
    try:
        item = db.query(model.Review).filter(model.Review.id == item_id)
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
        item = db.query(model.Review).filter(model.Review.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        item.delete(synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        _db_error(db, e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
