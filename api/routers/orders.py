from fastapi import APIRouter, Depends, FastAPI, status, Response
from sqlalchemy.orm import Session
from ..controllers import orders as controller
from ..schemas import orders as schema
from ..dependencies.database import engine, get_db
from datetime import date
from typing import Optional
from ..models.orders import OrderStatus

router = APIRouter(
    tags=['Orders'],
    prefix="/orders"
)


@router.post("/", response_model=schema.Order)
def create(request: schema.OrderCreate, db: Session = Depends(get_db)):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.Order])
def read_all(status: Optional[OrderStatus] = None, db: Session = Depends(get_db)):
    return controller.read_all(db, order_status=status)


@router.get("/revenue")
def revenue_for_day(date: date, db: Session = Depends(get_db)):
    return controller.revenue_for_day(db, target_date=date)


@router.get("/date-range", response_model=list[schema.Order])
def read_by_date_range(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db)
):
    return controller.read_by_date_range(
        db,
        start_date=start_date,
        end_date=end_date
    )


@router.get("/{item_id}", response_model=schema.Order)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db, item_id=item_id)


@router.put("/{item_id}", response_model=schema.Order)
def update(item_id: int, request: schema.OrderUpdate, db: Session = Depends(get_db)):
    return controller.update(db=db, request=request, item_id=item_id)


@router.delete("/{item_id}")
def delete(item_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, item_id=item_id)

@router.post("/checkout", response_model=schema.Order)
def checkout(request: schema.GuestCheckout, db: Session = Depends(get_db)):
    return controller.checkout(db=db, request=request)


@router.post("/{item_id}/pay", response_model=schema.Order)
def pay(item_id: int, request: schema.CardPayment, db: Session = Depends(get_db)):
    return controller.pay(db=db, item_id=item_id, request=request)


@router.get("/track/{tracking_number}", response_model=schema.Order)
def read_by_tracking(tracking_number: str, db: Session = Depends(get_db)):
    return controller.read_by_tracking(db=db, tracking_number=tracking_number)
