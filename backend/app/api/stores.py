
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.store import StoreResponse
from app.services.store_service import get_active_stores


router = APIRouter(
    prefix="/stores",
    tags=["Stores"]
)


@router.get("", response_model=list[StoreResponse])
def read_stores(db: Session = Depends(get_db)):
    return get_active_stores(db)
