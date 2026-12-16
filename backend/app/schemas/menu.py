
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class MenuItemResponse(BaseModel):
    id: int
    name: str
    description: str | None
    price: Decimal
    is_available: bool

    model_config = ConfigDict(from_attributes=True)


class MenuCategoryResponse(BaseModel):
    id: int
    name: str
    items: list[MenuItemResponse]

    model_config = ConfigDict(from_attributes=True)
