
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.common import IdInPath
from app.api.deps import require_kitchen
from app.db.session import get_db
from app.schemas.kitchen import (
    AdvanceOrderRequest,
    CollectionBoardResponse,
    KitchenOrderResponse,
)
from app.services.kitchen_service import (
    advance_order,
    get_collection_board,
    get_open_orders,
)


# Every route here needs a kitchen (or manager) PIN for THIS store_id.
router = APIRouter(
    prefix="/stores/{store_id}/kitchen",
    tags=["Kitchen"],
    dependencies=[Depends(require_kitchen)]
)


@router.get("/orders", response_model=list[KitchenOrderResponse])
def read_open_orders(store_id: IdInPath, db: Session = Depends(get_db)):
    return get_open_orders(db, store_id)


@router.post("/orders/{order_id}/advance", response_model=KitchenOrderResponse)
def move_order_along(
    store_id: IdInPath,
    order_id: IdInPath,
    body: AdvanceOrderRequest,
    db: Session = Depends(get_db)
):
    return advance_order(db, store_id, order_id, body.current_status)


# The counter TV board is public: it only shows order numbers.
board_router = APIRouter(tags=["Collection board"])


@board_router.get("/stores/{store_id}/board", response_model=CollectionBoardResponse)
def read_collection_board(store_id: IdInPath, db: Session = Depends(get_db)):
    return get_collection_board(db, store_id)
