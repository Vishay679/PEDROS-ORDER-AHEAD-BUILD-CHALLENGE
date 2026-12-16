
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.order import OrderItemResponse


OrderStatus = Literal["PENDING", "PREPARING", "READY", "COLLECTED"]


class KitchenOrderResponse(BaseModel):
    id: int
    order_number: str
    customer_name: str
    status: OrderStatus
    total: Decimal
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)


class AdvanceOrderRequest(BaseModel):
    # The status the button was showing when it was tapped. If the order
    # has already moved on (a double tap, or a second tablet), the server
    # refuses instead of skipping a step.
    current_status: OrderStatus


class CollectionBoardResponse(BaseModel):
    store_name: str
    preparing: list[str]
    ready: list[str]
