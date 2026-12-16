from fastapi import FastAPI
from app.api import stores
from app.api import menu

# Create the FastAPI application
app = FastAPI(
    title="Pedros Order Ahead API",
    description="Backend API for the Pedros Order Ahead application",
    version="1.0.0"
)

app.include_router(stores.router)
app.include_router(menu.router)

# Root endpoint
@app.get("/")
def root():
    return {
        "message": "Pedros Order Ahead API is running"
    }

# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

