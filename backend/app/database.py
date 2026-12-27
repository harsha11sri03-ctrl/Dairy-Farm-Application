from pymongo import ASCENDING, DESCENDING, MongoClient
from app.config import settings

DB_MODE = "mongodb"
DB_FALLBACK_REASON = ""


def _create_client():
    global DB_MODE, DB_FALLBACK_REASON
    try:
        mongo_client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)
        mongo_client.admin.command("ping")
        DB_MODE = "mongodb"
        DB_FALLBACK_REASON = ""
        return mongo_client
    except Exception as exc:
        try:
            import mongomock
        except ImportError:
            raise RuntimeError(
                f"MongoDB is not reachable at {settings.MONGO_URI} ({exc}), "
                "and 'mongomock' is not installed. Run: pip install mongomock"
            ) from exc
        DB_MODE = "embedded_fallback"
        DB_FALLBACK_REASON = str(exc)
        print(
            "\n[INFO] MongoDB not reachable — running in ZERO-INSTALL fallback mode (mongomock)."
        )
        print(
            "[INFO] All demo data is auto-seeded in memory. Connect MongoDB or set MONGO_URI in .env for permanent storage.\n"
        )
        return mongomock.MongoClient()


client = _create_client()
db = client[settings.DB_NAME]

# Core collections
users_col = db["users"]
products_col = db["products"]
orders_col = db["orders"]
subscriptions_col = db["subscriptions"]
milk_logs_col = db["milk_logs"]
wastage_logs_col = db["wastage_logs"]
plans_col = db["subscription_plans"]
activity_logs_col = db["activity_logs"]
payments_col = db["payment_sessions"]
notifications_col = db["notifications"]


def ensure_indexes() -> None:
    """Create helpful MongoDB indexes idempotently (works on MongoDB & mongomock)."""
    users_col.create_index([("email", ASCENDING)], unique=True)
    users_col.create_index([("role", ASCENDING)])
    products_col.create_index([("category", ASCENDING)])
    products_col.create_index([("name", ASCENDING), ("unit_size", ASCENDING)])
    orders_col.create_index([("customer_id", ASCENDING), ("created_at", DESCENDING)])
    orders_col.create_index([("status", ASCENDING)])
    subscriptions_col.create_index([("customer_id", ASCENDING)])
    milk_logs_col.create_index([("date", DESCENDING), ("session", ASCENDING)])
    wastage_logs_col.create_index([("date", DESCENDING)])
    activity_logs_col.create_index([("created_at", DESCENDING)])
    payments_col.create_index([("session_id", ASCENDING)], unique=True)
    payments_col.create_index([("customer_id", ASCENDING), ("created_at", DESCENDING)])
    notifications_col.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
