
import re
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# South African mobile numbers: 10 digits starting 06, 07 or 08
# (or the same number written as +27 / 27 followed by 9 digits).
SA_MOBILE_PATTERN = re.compile(r"^0[678]\d{8}$")


class OrderItemCreate(BaseModel):
    menu_item_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=20)


class OrderCreate(BaseModel):
    # Only a first name is asked for, so keep it short. There is no
    # min_length here on purpose: the validators below give a friendlier
    # message than Pydantic's "String should have at least 10 characters".
    customer_name: str = Field(max_length=50)
    mobile_number: str = Field(max_length=20)

    # Generated once by the browser when the checkout page opens.
    # If "Place order" is tapped twice, both requests carry the same key,
    # and the server returns the first order instead of making a second one.
    idempotency_key: UUID

    items: list[OrderItemCreate] = Field(min_length=1, max_length=30)

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, value: str) -> str:
        # Collapse repeated spaces and trim the ends.
        value = " ".join(value.split())

        if not value:
            raise ValueError("Please enter your first name")

        # Letters (any language, e.g. é), spaces, hyphens and apostrophes only.
        # This blocks things like "<script>" or "1234" as a name.
        allowed_symbols = {" ", "-", "'"}
        if not all(char.isalpha() or char in allowed_symbols for char in value):
            raise ValueError(
                "Name may only contain letters, spaces, hyphens and apostrophes"
            )

        return value

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile_number(cls, value: str) -> str:
        # Allow people to type spaces or dashes: "082 123 4567".
        digits = re.sub(r"[\s\-()]", "", value)

        # Convert +27821234567 / 27821234567 to 0821234567
        if digits.startswith("+27"):
            digits = "0" + digits[3:]
        elif digits.startswith("27") and len(digits) == 11:
            digits = "0" + digits[2:]

        if not SA_MOBILE_PATTERN.match(digits):
            raise ValueError(
                "Enter a valid South African mobile number, e.g. 082 123 4567"
            )

        # Always store the same format.
        return digits

    @model_validator(mode="after")
    def check_duplicate_items(self):
        item_ids = [item.menu_item_id for item in self.items]

        if len(item_ids) != len(set(item_ids)):
            raise ValueError("Each menu item may only appear once in an order")

        return self


class OrderItemResponse(BaseModel):
    item_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderTrackingResponse(BaseModel):
    """What the customer sees. Never includes the mobile number."""

    order_number: str
    tracking_token: UUID
    store_id: int
    store_name: str
    customer_name: str
    status: str
    total: Decimal
    created_at: datetime
    items: list[OrderItemResponse]
