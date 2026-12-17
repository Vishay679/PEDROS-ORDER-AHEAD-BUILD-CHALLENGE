
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class MenuItemResponse(BaseModel):
    id: int
    name: str
    description: str | None
    price: Decimal
    is_available: bool
    # e.g. "Basting" and ["Lemon & Herb", "Mild", "Hot", "Extra Hot"];
    # None and [] for items without choices.
    choice_label: str | None
    choices: list[str]

    model_config = ConfigDict(from_attributes=True)


class MenuCategoryResponse(BaseModel):
    id: int
    name: str
    items: list[MenuItemResponse]

    model_config = ConfigDict(from_attributes=True)
