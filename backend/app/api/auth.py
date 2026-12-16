
from fastapi import APIRouter, Depends

from app.api.deps import get_staff_role


router = APIRouter(prefix="/stores/{store_id}/staff", tags=["Staff"])


@router.post("/check-pin")
def check_pin(role: str = Depends(get_staff_role)):
    """The PIN screen calls this once, to find out if the PIN is right
    and whether it belongs to the kitchen or the manager."""
    return {"role": role}
