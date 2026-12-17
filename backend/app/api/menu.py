
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.common import IdInPath
from app.db.session import get_db
from app.schemas.menu import MenuCategoryResponse
from app.services.menu_service import get_store_menu


router = APIRouter(
    prefix="/stores",
    tags=["Menu"]
)


@router.get(
    "/{store_id}/menu",
    response_model=list[MenuCategoryResponse]
)
def read_store_menu(
    store_id: IdInPath,
    db: Session = Depends(get_db)
):
    return get_store_menu(db, store_id)
