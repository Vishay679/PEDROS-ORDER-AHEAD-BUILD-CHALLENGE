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
