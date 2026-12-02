from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..controllers import menu as controller
from ..schemas import menu as schema
from ..dependencies.database import get_db

router = APIRouter(
    tags=['Menu'],
    prefix="/menu"
)


@router.post("/", response_model=schema.Menu)
def create(request: schema.MenuCreate, db: Session = Depends(get_db)):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.Menu])
def read_all(
    category: Optional[str] = Query(None, description="Food category, e.g. vegetarian, low fat, kids"),
    search: Optional[str] = Query(None, description="Part of a dish name, e.g. burger"),
    db: Session = Depends(get_db),
):
    return controller.read_all(db, category=category, search=search)


@router.get("/categories", response_model=list[str])
def read_categories(db: Session = Depends(get_db)):
    return controller.read_categories(db)


@router.get("/ratings", response_model=list[schema.DishRating])
def ratings(
    max_average: Optional[float] = Query(None, ge=1, le=5, description="Only dishes averaging this score or lower"),
    db: Session = Depends(get_db),
):
    return controller.ratings(db, max_average=max_average)


@router.get("/popularity", response_model=list[schema.DishPopularity])
def popularity(
    limit: Optional[int] = Query(None, ge=1, description="Return only the N least-ordered dishes"),
    db: Session = Depends(get_db),
):
    return controller.popularity(db, limit=limit)


@router.get("/{item_id}", response_model=schema.Menu)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db, item_id=item_id)


@router.put("/{item_id}", response_model=schema.Menu)
def update(item_id: int, request: schema.MenuUpdate, db: Session = Depends(get_db)):
    return controller.update(db=db, request=request, item_id=item_id)


@router.delete("/{item_id}")
def delete(item_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, item_id=item_id)
