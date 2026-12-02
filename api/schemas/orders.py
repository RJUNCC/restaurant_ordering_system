from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from .order_details import OrderDetail
from .payments import Payment
from ..models.orders import OrderStatus, OrderType
from ..models.payments import PaymentType


class OrderBase(BaseModel):
    customer_id: int
    order_type: OrderType = OrderType.takeout
    promotion_id: Optional[int] = None
    payment_id: Optional[int] = None
    description: Optional[str] = None


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    customer_id: Optional[int] = None
    order_type: Optional[OrderType] = None
    status: Optional[OrderStatus] = None
    promotion_id: Optional[int] = None
    payment_id: Optional[int] = None
    total_price: Optional[float] = None
    description: Optional[str] = None


class Order(OrderBase):
    id: int
    order_date: Optional[datetime] = None
    tracking_number: Optional[str] = None
    status: Optional[OrderStatus] = None
    total_price: Optional[float] = None
    order_details: list[OrderDetail] = None
    payment: Optional[Payment] = None

    class ConfigDict:
        from_attributes = True

class CheckoutItem(BaseModel):
    menu_id: int
    amount: int = Field(ge=1)

class CardPayment(BaseModel):
    """Card details sent by the customer. Only the last 4 digits are stored."""
    type: PaymentType
    card_number: str = Field(description="12-19 digit card number; spaces and dashes are allowed")

    @field_validator("card_number")
    @classmethod
    def card_number_digits(cls, value: str) -> str:
        digits = value.replace(" ", "").replace("-", "")
        if not digits.isdigit() or not 12 <= len(digits) <= 19:
            raise ValueError("card_number must be 12 to 19 digits")
        return digits


class GuestCheckout(BaseModel):
    name: str
    phone: str
    address: str 
    email: Optional[str]= None
    order_type: OrderType
    items: list[CheckoutItem] = Field(min_length=1)
    description: Optional[str] = None 
    promo_code: Optional[str] = None
    payment: Optional[CardPayment] = None
