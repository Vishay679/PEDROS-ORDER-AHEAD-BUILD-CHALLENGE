"""
Shared limits for IDs.

Every table's id column is a Postgres INTEGER, which can hold at most
2 147 483 647. Without a limit, a request like /api/stores/99999999999/menu
reached the database and crashed with a 500 error ("integer out of range").
With these types FastAPI refuses such values up front with a clear 422.
"""

from typing import Annotated

from fastapi import Path
from pydantic import Field


MAX_DB_ID = 2_147_483_647  # the largest value a Postgres INTEGER can hold

# An id in the URL, e.g. /api/stores/{store_id}/menu
IdInPath = Annotated[int, Path(gt=0, le=MAX_DB_ID)]

# An id in a JSON body, e.g. {"menu_item_id": 12}.
# strict=True: only a real JSON whole number is accepted, not "12", 12.0 or true.
IdInBody = Annotated[int, Field(gt=0, le=MAX_DB_ID, strict=True)]
