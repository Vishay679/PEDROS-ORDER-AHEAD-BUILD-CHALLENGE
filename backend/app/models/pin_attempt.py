
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PinAttempt(Base):
    """One row per WRONG staff PIN.

    Kept in the database (not in server memory) because on Vercel several
    copies of the app can run at once, and they all need to see the same
    count of wrong guesses. Old rows are deleted as new ones are added.
    """

    __tablename__ = "pin_attempts"

    __table_args__ = (
        # The lockout check asks: "how many wrong PINs for this store,
        # from this IP, since X?" This index makes that query fast.
        Index("ix_pin_attempts_lookup", "store_id", "client_ip", "attempted_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    store_id: Mapped[int] = mapped_column(
        ForeignKey("stores.id"),
        nullable=False
    )

    # Long enough for an IPv6 address.
    client_ip: Mapped[str] = mapped_column(String(45), nullable=False)

    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
