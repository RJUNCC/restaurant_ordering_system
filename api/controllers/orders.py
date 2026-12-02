from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Response, Depends
from ..models import orders as model
from ..models import customers as customer_model, menu as menu_model, order_details as detail_model, promotions as promotions_model
from ..models import payments as payment_model
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import func
from decimal import Decimal
from datetime import datetime, date as Date, time, timedelta

def create(db: Session, request):
    new_item = model.Order(
        customer_id=request.customer_id,
        order_type=request.order_type,
        promotion_id=request.promotion_id,
        payment_id=request.payment_id,
        description=request.description
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)

    return new_item


def read_all(db: Session, order_status=None):
    try:
        query = db.query(model.Order)
        if order_status is not None:
            query = query.filter(model.Order.status == order_status)
        result = query.order_by(model.Order.order_date).all()
    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return result


def read_one(db: Session, item_id):
    try:
        item = db.query(model.Order).filter(model.Order.id == item_id).first()
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return item


def update(db: Session, item_id, request):
    try:
        item = db.query(model.Order).filter(model.Order.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        update_data = request.model_dump(exclude_unset=True)
        item.update(update_data, synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return item.first()


def delete(db: Session, item_id):
    try:
        item = db.query(model.Order).filter(model.Order.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        item.delete(synchronize_session=False)
        db.commit()
    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

def checkout(db: Session, request):
    customer = db.query(customer_model.Customer).filter(customer_model.Customer.phone == request.phone).first()
    if customer is None:
        customer = customer_model.Customer(
            name=request.name,
            phone=request.phone,
            address=request.address,
            email=request.email
        )
        db.add(customer)

    subtotal = Decimal("0")
    needed = {}
    for item in request.items:
        menu_item = db.query(menu_model.Menu).filter(menu_model.Menu.id == item.menu_id).first()
        if menu_item is None:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Menu item {item.menu_id} not found")
        
        for recipe in menu_item.recipes:
            needed[recipe.resource] = needed.get(recipe.resource, 0) + recipe.amount * item.amount

        subtotal += menu_item.price * item.amount

    shortages = []
    for resource, qty in needed.items():
        if resource.amount < qty:
            shortages.append(f"{resource.ingredient}: need {qty} {resource.unit}, have {resource.amount}")

    if shortages:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not enough ingredients: " + "; ".join(shortages))

    # Validate the promo code before touching stock, so a bad code never
    # leaves ingredients deducted in the session.
    promo = None
    total = subtotal
    if request.promo_code:
        promo = db.query(promotions_model.Promotion).filter(promotions_model.Promotion.promo_code == request.promo_code).first()

        if promo is None:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid promo code")

        now = datetime.now()
        if promo.start_date and now < promo.start_date:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Promo code is not active yet")
        if promo.end_date and now > promo.end_date:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Promo code has expired")

        total = (subtotal * (100 - promo.discount) / 100).quantize(Decimal("0.01"))

    for resource, qty in needed.items():
        resource.amount = resource.amount - qty

    order = model.Order(
        customer=customer,
        order_type=request.order_type,
        description=request.description,
        total_price=total,
        promotion=promo
        )

    for item in request.items:
        order.order_details.append(detail_model.OrderDetail(menu_id=item.menu_id, amount=item.amount))

    if request.payment:
        order.payment = _card_payment(request.payment, total)

    try:
        db.add(order)
        db.commit()
        db.refresh(order)
    except SQLAlchemyError as e:
        db.rollback()
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return order

def _card_payment(card, amount):
    """Build a paid Payment row, keeping only the last 4 card digits."""
    return payment_model.Payment(
        type=card.type,
        status=payment_model.PaymentStatus.paid,
        amount=amount,
        card_number=card.card_number[-4:],
    )


def pay(db: Session, item_id, request):
    """Pay for an existing order by card; the amount is the order's total."""
    order = db.query(model.Order).filter(model.Order.id == item_id).first()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
    if order.status == model.OrderStatus.canceled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order is canceled")
    if order.payment is not None and order.payment.status == payment_model.PaymentStatus.paid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order is already paid")

    payment = _card_payment(request, order.total_price)
    try:
        db.add(payment)
        db.flush()
        order.payment_id = payment.id
        db.commit()
        db.refresh(order)
    except SQLAlchemyError as e:
        db.rollback()
        error = str(getattr(e, "orig", e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return order


def read_by_tracking(db: Session, tracking_number: str):
    try:
        item = db.query(model.Order).filter(model.Order.tracking_number == tracking_number).first()
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tracking number not found")
    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return item


def revenue_for_day(db: Session, target_date: Date):
    start = datetime.combine(target_date, time.min)
    end = start + timedelta(days=1)

    try:
        total = db.query(
            func.coalesce(func.sum(model.Order.total_price), 0)
        ).filter(
            model.Order.order_date >= start,
            model.Order.order_date < end,
            model.Order.status != model.OrderStatus.canceled,
        ).scalar()

    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )

    return {
        "date": target_date,
        "total_revenue": total
    }


def read_by_date_range(db: Session, start_date: Date, end_date: Date):
    if end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End date cannot be before start date"
        )

    start = datetime.combine(start_date, time.min)
    end = datetime.combine(end_date + timedelta(days=1), time.min)

    try:
        result = db.query(model.Order).filter(
            model.Order.order_date >= start,
            model.Order.order_date < end
        ).all()

    except SQLAlchemyError as e:
        error = str(e.__dict__['orig'])
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error
        )

    return result
