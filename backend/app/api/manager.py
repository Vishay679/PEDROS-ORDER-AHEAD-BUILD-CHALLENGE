
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.schemas.common import IdInPath
from app.api.deps import require_manager
from app.db.session import get_db
from app.schemas.manager import (
    AvailabilityUpdate,
    DaySummaryResponse,
    ManagerMenuResponse,
    MenuItemCreate,
    MenuItemUpdate,
)
from app.services.manager_service import (
    create_menu_item,
    get_day_summary,
    get_manager_menu,
    set_item_availability,
    today_in_store_timezone,
    update_menu_item,
)


# Every route here needs the MANAGER PIN for THIS store_id.
router = APIRouter(
    prefix="/stores/{store_id}/manager",
    tags=["Manager"],
    dependencies=[Depends(require_manager)]
)


@router.get("/menu", response_model=ManagerMenuResponse)
def read_manager_menu(store_id: IdInPath, db: Session = Depends(get_db)):
    return get_manager_menu(db, store_id)


@router.post("/menu-items", status_code=201)
def add_menu_item(store_id: IdInPath, data: MenuItemCreate, db: Session = Depends(get_db)):
    item = create_menu_item(db, data)
    return {"id": item.id}


@router.patch("/menu-items/{item_id}")
def edit_menu_item(
    store_id: IdInPath,
    item_id: IdInPath,
    data: MenuItemUpdate,
    db: Session = Depends(get_db)
):
    item = update_menu_item(db, item_id, data)
    return {"id": item.id}


@router.put("/menu-items/{item_id}/availability", status_code=204)
def change_availability(
    store_id: IdInPath,
    item_id: IdInPath,
    data: AvailabilityUpdate,
    db: Session = Depends(get_db)
):
    set_item_availability(db, store_id, item_id, data.is_available)


@router.get("/summary", response_model=DaySummaryResponse)
def read_day_summary(
    store_id: IdInPath,
    # A sensible range: years like 0001 or 9999 used to crash the
    # midnight-to-midnight time conversion with a 500 error.
    day: Annotated[date | None, Query(ge=date(2020, 1, 1), le=date(2100, 12, 31))] = None,
    db: Session = Depends(get_db)
):
    return get_day_summary(db, store_id, day or today_in_store_timezone())
