from typing import Optional
from pydantic import BaseModel


class MenuBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    calories: Optional[int] = None
    category: Optional[str] = None


class MenuCreate(MenuBase):
    pass


class MenuUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    calories: Optional[int] = None
    category: Optional[str] = None


class Menu(MenuBase):
    id: int

    class ConfigDict:
        from_attributes = True


class DishRating(BaseModel):
    menu_id: int
    name: str
    category: Optional[str] = None
    average_score: Optional[float] = None
    review_count: int


class DishPopularity(BaseModel):
    menu_id: int
    name: str
    category: Optional[str] = None
    quantity_ordered: int
    order_count: int
