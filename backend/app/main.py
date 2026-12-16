from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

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
# In production, `npm run build` puts the React app in frontend/dist and
# this server sends it out too, so everything runs on one HTTPS link with
# no CORS setup. In development you run Vite separately instead.

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="assets"
    )

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_react_app(full_path: str):
        # Unknown /api/... URLs should be a JSON 404, not the React page.
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")

        # Files in dist/ such as favicon.svg. resolve() + the parents check
        # stops tricks like /../../backend/.env from reading other files.
        requested = (FRONTEND_DIST / full_path).resolve()
        if full_path and requested.is_file() and FRONTEND_DIST.resolve() in requested.parents:
            return FileResponse(requested)

        # Every other path (/kitchen/1, /order/...) is a React page.
        return FileResponse(FRONTEND_DIST / "index.html")
