"""
Staff PIN hashing and a guard against PIN guessing.

There are no user accounts. Each store has one kitchen PIN and one manager
PIN (table: staff_credentials). The PINs are stored as Argon2 hashes, never
as plain text.
"""

from datetime import datetime, timedelta, timezone

from pwdlib import PasswordHash
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import PinAttempt


password_hash = PasswordHash.recommended()  # Argon2


def hash_pin(pin: str) -> str:
    return password_hash.hash(pin)


def verify_pin(pin: str, pin_hash: str) -> bool:
    return password_hash.verify(pin, pin_hash)


# ---------- Failed-attempt lockout ----------
#
# A 4-digit PIN only has 10 000 options, so without a limit someone could
# just try them all. After MAX_FAILURES wrong PINs from the same IP address
# for the same store within WINDOW_MINUTES, that IP is blocked until the
# oldest of those failures is older than the window.
#
# Wrong attempts are saved in the pin_attempts table, so the limit holds
# even when several copies of the app are running (as on Vercel) and
# survives restarts.

MAX_FAILURES = 5
WINDOW_MINUTES = 5


def _window_start() -> datetime:
    return datetime.now(timezone.utc) - timedelta(minutes=WINDOW_MINUTES)


def is_locked_out(db: Session, store_id: int, client_ip: str) -> bool:
    recent_failures = db.scalar(
        select(func.count(PinAttempt.id)).where(
            PinAttempt.store_id == store_id,
            PinAttempt.client_ip == client_ip,
            PinAttempt.attempted_at >= _window_start()
        )
    )
    return recent_failures >= MAX_FAILURES


def record_failure(db: Session, store_id: int, client_ip: str) -> None:
    # Tidy up: old attempts no longer count, so don't keep them.
    db.execute(
        delete(PinAttempt).where(PinAttempt.attempted_at < _window_start())
    )
    db.add(PinAttempt(store_id=store_id, client_ip=client_ip))
    db.commit()
