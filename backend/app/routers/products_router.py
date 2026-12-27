from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import require_roles
from app.database import products_col
from app.schemas import ProductCreateRequest, ProductUpdateRequest, StockUpdateRequest
from app.utils import compute_stock_status, log_activity, serialize_doc, to_object_id, utc_now_iso

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("")
def list_products(category: str | None = None, search: str | None = None, low_stock_only: bool = False):
    query: dict = {}
    if category and category != "All":
        query["category"] = category
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"category": {"$regex": search, "$options": "i"}},
            {"unit_size": {"$regex": search, "$options": "i"}},
        ]

    items = []
    for doc in products_col.find(query).sort([("category", 1), ("name", 1), ("unit_size", 1)]):
        stock_status = compute_stock_status(
            float(doc.get("stock_qty", 0)), float(doc.get("low_stock_threshold", 15))
        )
        doc["status"] = stock_status
        if low_stock_only and stock_status == "In Stock":
            continue
        items.append(serialize_doc(doc))
    return {"products": items, "categories": sorted(products_col.distinct("category"))}


@router.get("/{product_id}")
def get_product(product_id: str):
    doc = products_col.find_one({"_id": to_object_id(product_id, "product ID")})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    doc["status"] = compute_stock_status(
        float(doc.get("stock_qty", 0)), float(doc.get("low_stock_threshold", 15))
    )
    return serialize_doc(doc)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreateRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    data = payload.model_dump()
    data["status"] = compute_stock_status(data["stock_qty"], data["low_stock_threshold"])
    data["created_at"] = utc_now_iso()
    data["updated_at"] = utc_now_iso()
    if not data["image_url"]:
        cat_map = {
            "Cow Milk": "/images/cow-milk.jpg",
            "Buffalo Milk": "/images/buffalo-milk.jpg",
            "Curd": "/images/curd.jpg",
            "Ghee": "/images/ghee.jpg",
            "Butter": "/images/butter.jpg",
            "Paneer": "/images/paneer.jpg",
            "Buttermilk": "/images/buttermilk.jpg",
        }
        data["image_url"] = cat_map.get(data["category"], "/images/cow-milk.jpg")

    res = products_col.insert_one(data)
    data["_id"] = res.inserted_id
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Created Product",
        f"Added {data['name']} ({data['unit_size']}) at ₹{data['price']}.",
        "product",
    )
    return serialize_doc(data)


@router.put("/{product_id}")
def update_product(
    product_id: str,
    payload: ProductUpdateRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    oid = to_object_id(product_id, "product ID")
    existing = products_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    updates = payload.model_dump(exclude_none=True)
    new_qty = float(updates.get("stock_qty", existing.get("stock_qty", 0)))
    new_thresh = float(updates.get("low_stock_threshold", existing.get("low_stock_threshold", 15)))
    updates["status"] = compute_stock_status(new_qty, new_thresh)
    updates["updated_at"] = utc_now_iso()

    products_col.update_one({"_id": oid}, {"$set": updates})
    updated = products_col.find_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Updated Product",
        f"Updated {updated['name']} ({updated['unit_size']}).",
        "product",
    )
    return serialize_doc(updated)


@router.patch("/{product_id}/stock")
def update_product_stock(
    product_id: str,
    payload: StockUpdateRequest,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    oid = to_object_id(product_id, "product ID")
    existing = products_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    thresh = (
        payload.low_stock_threshold
        if payload.low_stock_threshold is not None
        else float(existing.get("low_stock_threshold", 15))
    )
    updates = {
        "stock_qty": float(payload.stock_qty),
        "low_stock_threshold": float(thresh),
        "status": compute_stock_status(float(payload.stock_qty), float(thresh)),
        "updated_at": utc_now_iso(),
    }
    if payload.expiry_date:
        updates["expiry_date"] = payload.expiry_date

    products_col.update_one({"_id": oid}, {"$set": updates})
    updated = products_col.find_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Updated Stock",
        f"Set {updated['name']} ({updated['unit_size']}) stock to {int(payload.stock_qty)} units.",
        "inventory",
    )
    return serialize_doc(updated)


@router.delete("/{product_id}")
def delete_product(
    product_id: str,
    current_user: dict = Depends(require_roles("admin")),
):
    oid = to_object_id(product_id, "product ID")
    existing = products_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    products_col.delete_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Deleted Product",
        f"Removed {existing['name']} ({existing['unit_size']}).",
        "product",
    )
    return {"message": "Product deleted successfully."}
