from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import require_roles
from app.database import milk_logs_col
from app.schemas import MilkLogCreateRequest, MilkLogUpdateRequest
from app.utils import log_activity, serialize_doc, to_object_id, utc_now_iso

router = APIRouter(prefix="/api/milk-logs", tags=["Milk Collection & Production Logs"])


@router.get("")
def list_milk_logs(
    date: str | None = None,
    session: str | None = None,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    query: dict = {}
    if date:
        query["date"] = date
    if session and session != "All":
        query["session"] = session
    logs = [
        serialize_doc(doc)
        for doc in milk_logs_col.find(query).sort([("date", -1), ("session", 1)])
    ]
    return {"logs": logs}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_milk_log(
    payload: MilkLogCreateRequest,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    doc = {
        "date": payload.date,
        "session": payload.session,
        "raw_milk_liters": float(payload.raw_milk_liters),
        "fat_percent": float(payload.fat_percent),
        "byproducts_made": payload.byproducts_made.model_dump(),
        "notes": payload.notes.strip(),
        "logged_by": current_user["name"],
        "logged_by_id": current_user["id"],
        "created_at": utc_now_iso(),
    }
    res = milk_logs_col.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Logged Milk Collection",
        f"Recorded {payload.raw_milk_liters} L ({payload.session}) on {payload.date}.",
        "milk_log",
    )
    return serialize_doc(doc)


@router.put("/{log_id}")
def update_milk_log(
    log_id: str,
    payload: MilkLogUpdateRequest,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    oid = to_object_id(log_id, "milk log ID")
    if not milk_logs_col.find_one({"_id": oid}):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milk log not found.")
    updates = payload.model_dump(exclude_none=True)
    if "byproducts_made" in updates and hasattr(updates["byproducts_made"], "model_dump"):
        updates["byproducts_made"] = updates["byproducts_made"].model_dump()
    if updates:
        milk_logs_col.update_one({"_id": oid}, {"$set": updates})
    return serialize_doc(milk_logs_col.find_one({"_id": oid}))


@router.delete("/{log_id}")
def delete_milk_log(
    log_id: str,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    oid = to_object_id(log_id, "milk log ID")
    existing = milk_logs_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milk log not found.")
    milk_logs_col.delete_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Deleted Milk Log",
        f"Removed {existing['session']} log from {existing['date']}.",
        "milk_log",
    )
    return {"message": "Milk log deleted."}
