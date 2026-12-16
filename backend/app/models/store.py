from typing import TYPE_CHECKING

from sqlalchemy import String, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.menu import StoreItemAvailability
    from app.models.staff_credential import StaffCredential

class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    location: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    
    # Counter used to give each store its own short order numbers
    # (U-001, U-002 ...). It is only ever changed while the store row is
    # locked, so two orders can never get the same number.
    next_order_seq: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="store"
    )
    
    staff_credentials: Mapped[list["StaffCredential"]] = relationship(
    back_populates="store",
    cascade="all, delete-orphan"
)

