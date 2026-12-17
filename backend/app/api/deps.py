"""
Shared FastAPI dependencies for the staff screens.

Every kitchen and manager route has {store_id} in its URL and depends on
require_kitchen or require_manager. The PIN in the X-Staff-Pin header is
checked against THAT store's PINs only, so an Umhlanga PIN can never open
a Pinetown screen. This is one half of how the two stores are kept apart;
the other half is that every query also filters on store_id.
"""

import os

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.common import IdInPath
from app.core.security import is_locked_out, record_failure, verify_pin
from app.db.session import get_db
from app.models import StaffCredential, Store


def get_client_ip(request: Request) -> str:
    """The visitor's IP address, used for the wrong-PIN lockout.

    On Vercel the app sits behind Vercel's network, so request.client is
    Vercel's address, not the visitor's. Vercel puts the real visitor IP in
    the X-Forwarded-For header and overwrites any value the visitor sent,
    so it can be trusted there. Vercel sets the VERCEL environment variable.

    Anywhere else (e.g. running locally) that header could be faked by
    whoever sends the request, so it is ignored.
    """

    if os.environ.get("VERCEL"):
        forwarded_for = request.headers.get("x-forwarded-for", "")
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip[:45]

    return request.client.host if request.client else "unknown"


def get_staff_role(
    store_id: IdInPath,
    request: Request,
    x_staff_pin: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> str:
    """Return 'KITCHEN' or 'MANAGER' if the PIN is right for this store."""

    store = db.scalar(
        select(Store).where(Store.id == store_id, Store.is_active.is_(True))
    )
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found")

    client_ip = get_client_ip(request)

    if is_locked_out(db, store_id, client_ip):
        raise HTTPException(
            status_code=429,
            detail="Too many wrong PINs. Try again in a few minutes."
        )

    # A PIN is exactly 4 digits. Reject anything else before hashing.
    if x_staff_pin is None or not (len(x_staff_pin) == 4 and x_staff_pin.isdigit()):
        record_failure(db, store_id, client_ip)
        raise HTTPException(status_code=401, detail="Enter your 4-digit store PIN")

    credentials = db.scalars(
        select(StaffCredential).where(
            StaffCredential.store_id == store_id,
            StaffCredential.is_active.is_(True)
        )
    ).all()

    for credential in credentials:
        if verify_pin(x_staff_pin, credential.pin_hash):
            return credential.role

    record_failure(db, store_id, client_ip)
    raise HTTPException(status_code=401, detail="Wrong PIN for this store")


def require_kitchen(role: str = Depends(get_staff_role)) -> str:
    # Managers can also use the kitchen screen.
    return role


def require_manager(role: str = Depends(get_staff_role)) -> str:
    if role != "MANAGER":
        raise HTTPException(status_code=403, detail="Manager PIN required")
    return role
