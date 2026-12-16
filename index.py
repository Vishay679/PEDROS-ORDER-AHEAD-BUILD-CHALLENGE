"""
Entry point for Vercel.

Vercel looks for a FastAPI instance called `app` in a file like index.py
at the project root. The real app lives in backend/app/main.py and imports
itself as the `app` package, so add backend/ to Python's search path first.

Locally you don't need this file: run `uvicorn app.main:app` inside backend/.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app.main import app  # noqa: E402  (must come after the path change)
