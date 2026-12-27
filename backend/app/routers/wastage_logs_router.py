from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import require_roles
from app.database import products_col, wastage_logs_col
from app.schemas import WastageLogCreateRequest
from app.utils import (
    compute_stock_status,
    log_activity,
    serialize_doc,
    to_object_id,
    today_str,
    utc_now_iso,
)

router = APIRouter(prefix="/api/wastage-logs", tags=["Wastage / Spoilage Logs"])


@router.get("")
def list_wastage_logs(current_user: dict = Depends(require_roles("storekeeper", "admin"))):
    logs = [
        serialize_doc(doc)
        for doc in wastage_logs_col.find({}).sort("created_at", -1)
    ]
    return {"logs": logs}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_wastage_log(
    payload: WastageLogCreateRequest,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    p_oid = to_object_id(payload.product_id, "product ID")
    prod = products_col.find_one({"_id": p_oid})
    if not prod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    current_stock = float(prod.get("stock_qty", 0))
    deducted_qty = float(payload.qty)
    new_stock = max(0.0, current_stock - deducted_qty)
    new_status = compute_stock_status(new_stock, float(prod.get("low_stock_threshold", 15)))

    products_col.update_one(
        {"_id": p_oid},
        {"$set": {"stock_qty": new_stock, "status": new_status, "updated_at": utc_now_iso()}},
    )

    doc = {
        "product_id": str(prod["_id"]),
        "product_name": prod["name"],
        "unit_size": prod["unit_size"],
        "qty": deducted_qty,
        "reason": payload.reason,
        "date": payload.date or today_str(),
        "notes": payload.notes.strip(),
        "logged_by": current_user["name"],
        "logged_by_id": current_user["id"],
        "created_at": utc_now_iso(),
    }
    res = wastage_logs_col.insert_one(doc)
    doc["_id"] = res.inserted_id

    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Recorded Wastage",
        f"Logged {int(deducted_qty)}× {prod['name']} ({prod['unit_size']}) — {payload.reason}. Stock updated to {int(new_stock)}.",
        "wastage",
    )
    return {
        "log": serialize_doc(doc),
        "updated_stock_qty": new_stock,
        "updated_status": new_status,
    }


@router.delete("/{log_id}")
def delete_wastage_log(
    log_id: str,
    current_user: dict = Depends(require_roles("admin")),
):
    oid = to_object_id(log_id, "wastage log ID")
    existing = wastage_logs_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wastage log not found.")
    wastage_logs_col.delete_one({"_id": oid})
    return {"message": "Wastage log removed."}
