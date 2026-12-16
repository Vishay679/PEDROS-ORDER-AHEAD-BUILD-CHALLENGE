
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Store


def get_active_stores(db: Session) -> list[Store]:
    statement = (
        select(Store)
        .where(Store.is_active == True)
        .order_by(Store.name)
    )

    result = db.execute(statement)

    return list(result.scalars().all())
