
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.common import IdInPath
from app.db.session import get_db
from app.schemas.order import OrderCreate, OrderTrackingResponse
from app.services.order_service import (
    create_order,
    get_order_by_token,
    to_tracking_response,
)


router = APIRouter(tags=["Orders"])


@router.post(
    "/stores/{store_id}/orders",
    response_model=OrderTrackingResponse,
    status_code=201
)
def place_order(
    store_id: IdInPath,
    order_data: OrderCreate,
    db: Session = Depends(get_db)
):
    order = create_order(db, store_id, order_data)
    return to_tracking_response(get_order_by_token(db, order.tracking_token))


@router.get(
    "/orders/{tracking_token}",
    response_model=OrderTrackingResponse
)
def track_order(
    tracking_token: UUID,
    db: Session = Depends(get_db)
):
    # The tracking token is a random UUID, so customers can only see
    # an order if they were given its link.
    return to_tracking_response(get_order_by_token(db, tracking_token))
