
import re
import unicodedata
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import IdInBody


# South African mobile numbers: 10 digits starting 06, 07 or 08
# (or the same number written as +27 / 27 followed by 9 digits).
# [0-9], not \d: in Python \d also matches digits from other scripts, so
# "08٢١٢٣٤٥٦٧" (Arabic-Indic digits) used to be accepted and stored.
SA_MOBILE_PATTERN = re.compile(r"^0[678][0-9]{8}$")


class OrderItemCreate(BaseModel):
    menu_item_id: IdInBody
    # strict: a real whole number only, not "3", 2.0 or true.
    quantity: int = Field(gt=0, le=20, strict=True)
    # The picked choice, e.g. "Hot", for items that have choices.
    # The server checks it against the item's real choices.
    choice: str | None = Field(default=None, max_length=50)

    @field_validator("choice")
    @classmethod
    def clean_choice(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        return value or None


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
        # Phones can type "ë" as "e" + a separate accent mark. NFC joins
        # them into one letter, so "Zoë" is accepted however it was typed.
        value = unicodedata.normalize("NFC", value)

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

        # ...and it must contain at least one letter, so "---" is refused.
        if not any(char.isalpha() for char in value):
            raise ValueError("Please enter your first name")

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
        # The same item may appear twice only with different choices,
        # e.g. one 1/4 Chicken "Hot" and one "Mild". The same item with the
        # same choice must be one line with a bigger quantity.
        lines = [(item.menu_item_id, item.choice) for item in self.items]

        if len(lines) != len(set(lines)):
            raise ValueError("Each menu item (and choice) may only appear once in an order")

        return self


class OrderItemResponse(BaseModel):
    item_name: str
    choice: str | None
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
