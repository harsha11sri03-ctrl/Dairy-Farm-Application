from fastapi import APIRouter
from app.config import settings
from app.database import products_col, plans_col, users_col
from app.utils import compute_stock_status, serialize_doc

router = APIRouter(prefix="/api/public", tags=["Public"])


@router.get("/catalog")
def get_public_catalog(category: str | None = None, search: str | None = None):
    query: dict = {}
    if category and category != "All":
        query["category"] = category
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"category": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
        ]

    products = []
    for doc in products_col.find(query).sort([("is_featured", -1), ("category", 1), ("name", 1)]):
        doc["status"] = compute_stock_status(
            float(doc.get("stock_qty", 0)), float(doc.get("low_stock_threshold", 15))
        )
        products.append(serialize_doc(doc))

    categories = sorted(products_col.distinct("category"))
    return {"products": products, "categories": categories}


@router.get("/plans")
def get_public_plans():
    plans = [
        serialize_doc(doc)
        for doc in plans_col.find({"is_active": True}).sort("discount_percent", 1)
    ]
    return {"plans": plans}


@router.get("/farm-info")
def get_farm_info():
    customer_count = users_col.count_documents({"role": "customer", "status": "active"})
    product_count = products_col.count_documents({})
    return {
        "brand_name": "PureMeadow Dairy Farm",
        "tagline": "Chilled straight from morning pastures to your doorstep.",
        "upi_payment": {
            "upi_id": settings.UPI_ID,
            "merchant_name": settings.UPI_MERCHANT_NAME,
        },
        "delivery_timings": {
            "morning": "5:30 AM – 7:30 AM",
            "evening": "5:00 PM – 7:30 PM",
        },
        "service_areas": [
            "Indiranagar",
            "Koramangala",
            "Whitefield",
            "Jayanagar",
            "HSR Layout",
            "Green Valley",
        ],
        "stats": {
            "happy_families": max(customer_count * 120, 450),
            "products_count": product_count,
            "freshness_hours": 4,
            "lab_purity_score": 99.8,
        },
    }
