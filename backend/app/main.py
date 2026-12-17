from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError

from app.api import auth, kitchen, manager, menu, orders, stores

# Create the FastAPI application
app = FastAPI(
    title="Pedros Order Ahead API",
    description="Backend API for the Pedros Order Ahead application",
    version="1.0.0"
)

# Safety net: if a value the database can't store (e.g. a number that is
# too big) ever gets past validation, answer 400 instead of crashing with
# a 500. The schemas should catch these first; this is the backup.
@app.exception_handler(DataError)
def handle_bad_database_value(request: Request, exc: DataError):
    return JSONResponse(status_code=400, content={"detail": "Invalid value in request"})


# All API routes live under /api, so the React pages (/, /kitchen, /manager)
# can be served from the same server without clashing.
app.include_router(stores.router, prefix="/api")
app.include_router(menu.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(kitchen.router, prefix="/api")
app.include_router(kitchen.board_router, prefix="/api")
app.include_router(manager.router, prefix="/api")


# Health check endpoint
@app.get("/api/health")
def health_check():
    return {
        "status": "healthy"
    }


# ---------- Serve the React app ----------
#
# On Vercel the React app is its own "web" service (see vercel.json), so
# this block is not used there. It lets you run everything from ONE local
# server: `npm run build` in frontend/, then start uvicorn. API routes are
# always checked first; any other page address (/kitchen/1, /order/...)
# gets index.html so React can show the right screen.
# For day-to-day development, run `npm run dev` (Vite) instead.

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.frontend("/", directory=FRONTEND_DIST, fallback="index.html")
