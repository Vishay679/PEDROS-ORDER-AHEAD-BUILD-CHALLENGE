
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import IdInBody


def clean_text(value: str | None) -> str | None:
    """Trim the ends and collapse repeated spaces."""
    if value is None:
        return None
    return " ".join(value.split())


class ManagerMenuItem(BaseModel):
    id: int
    category_id: int
    category_name: str
    name: str
    description: str | None
    price: Decimal
    is_active: bool        # on the menu at all (shared by both stores)
    is_available: bool     # not sold out at THIS store


class CategoryOption(BaseModel):
    id: int
    name: str


class ManagerMenuResponse(BaseModel):
    categories: list[CategoryOption]
    items: list[ManagerMenuItem]


class MenuItemCreate(BaseModel):
    category_id: IdInBody
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    # Positive, at most 2 decimal places, and below R10 000.
    price: Decimal = Field(gt=0, le=10000, max_digits=7, decimal_places=2)

    @field_validator("name", "description")
    @classmethod
    def clean(cls, value: str | None) -> str | None:
        return clean_text(value)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("Name cannot be blank")
        return value


class MenuItemUpdate(BaseModel):
    """Only the fields that are sent get changed."""

    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    price: Decimal | None = Field(default=None, gt=0, le=10000, max_digits=7, decimal_places=2)
    is_active: bool | None = None

    @field_validator("name", "description")
    @classmethod
    def clean(cls, value: str | None) -> str | None:
        return clean_text(value)

    @model_validator(mode="after")
    def required_fields_cannot_be_null(self):
        # Sending {"price": null} must not wipe the price.
        for field in ("name", "price", "is_active"):
            if field in self.model_fields_set and getattr(self, field) in (None, ""):
                raise ValueError(f"{field} cannot be empty")
        return self


class AvailabilityUpdate(BaseModel):
    is_available: bool


class TopItem(BaseModel):
    name: str
    quantity: int
    revenue: Decimal


class DaySummaryResponse(BaseModel):
    store_name: str
    day: date
    total_orders: int
    collected_orders: int
    open_orders: int
    total_sales: Decimal
    collected_sales: Decimal
    average_order_value: Decimal
    top_items: list[TopItem]
    sold_out_items: list[str]
