from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import DB_FALLBACK_REASON, DB_MODE, client
from app.seed import seed_database
from app.routers import (
    analytics_router,
    auth_router,
    milk_logs_router,
    notifications_router,
    orders_router,
    payments_router,
    plans_router,
    products_router,
    public_router,
    subscriptions_router,
    users_router,
    wastage_logs_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure MongoDB is reachable and seed demo data idempotently
    client.admin.command("ping")
    seed_database()
    yield


app = FastAPI(
    title="PureMeadow Dairy Farm Management API",
    description="Full-stack REST API for Milk Dairy Farm Management (Admin, Storekeeper, Customer).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(public_router.router)
app.include_router(products_router.router)
app.include_router(orders_router.router)
app.include_router(notifications_router.router)
app.include_router(payments_router.router)
app.include_router(subscriptions_router.router)
app.include_router(plans_router.router)
app.include_router(milk_logs_router.router)
app.include_router(wastage_logs_router.router)
app.include_router(users_router.router)
app.include_router(analytics_router.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "Healthy Morning Dairy API",
        "status": "ok",
        "health": "/api/health",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
def health_check():
    try:
        client.admin.command("ping")
        return {
            "status": "ok",
            "database": "connected",
            "database_mode": DB_MODE,
            "fallback_note": DB_FALLBACK_REASON if DB_MODE != "mongodb" else "",
            "service": "Healthy Morning Dairy API",
        }
    except Exception as exc:
        return {"status": "degraded", "database": str(exc), "database_mode": DB_MODE}
