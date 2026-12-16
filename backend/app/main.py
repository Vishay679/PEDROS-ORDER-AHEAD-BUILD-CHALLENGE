from pathlib import Path

from fastapi import FastAPI

from app.api import auth, kitchen, manager, menu, orders, stores

# Create the FastAPI application
app = FastAPI(
    title="Pedros Order Ahead API",
    description="Backend API for the Pedros Order Ahead application",
    version="1.0.0"
)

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
# `npm run build` puts the React app in frontend/dist. FastAPI serves it
# with app.frontend(): API routes are always checked first, and any other
# page address (/kitchen/1, /order/...) gets index.html so React can show
# the right screen. On Vercel these files are served from its CDN.
# In development you run Vite separately instead.

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.frontend("/", directory=FRONTEND_DIST, fallback="index.html")
