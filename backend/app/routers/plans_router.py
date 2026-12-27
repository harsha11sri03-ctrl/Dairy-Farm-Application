from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import require_roles
from app.database import plans_col
from app.schemas import PlanCreateRequest, PlanUpdateRequest
from app.utils import log_activity, serialize_doc, to_object_id, utc_now_iso

router = APIRouter(prefix="/api/plans", tags=["Subscription Plans"])


@router.get("")
def list_plans(include_inactive: bool = False):
    query = {} if include_inactive else {"is_active": True}
    plans = [serialize_doc(doc) for doc in plans_col.find(query).sort("discount_percent", 1)]
    return {"plans": plans}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreateRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    data = payload.model_dump()
    data["created_at"] = utc_now_iso()
    res = plans_col.insert_one(data)
    data["_id"] = res.inserted_id
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Created Subscription Plan",
        f"Added plan '{data['name']}' ({data['discount_percent']}% discount).",
        "plan",
    )
    return serialize_doc(data)


@router.put("/{plan_id}")
def update_plan(
    plan_id: str,
    payload: PlanUpdateRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    oid = to_object_id(plan_id, "plan ID")
    if not plans_col.find_one({"_id": oid}):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    updates = payload.model_dump(exclude_none=True)
    if updates:
        plans_col.update_one({"_id": oid}, {"$set": updates})
    updated = plans_col.find_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Updated Subscription Plan",
        f"Updated plan '{updated['name']}'.",
        "plan",
    )
    return serialize_doc(updated)


@router.delete("/{plan_id}")
def delete_plan(
    plan_id: str,
    current_user: dict = Depends(require_roles("admin")),
):
    oid = to_object_id(plan_id, "plan ID")
    existing = plans_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    plans_col.delete_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Deleted Subscription Plan",
        f"Removed plan '{existing['name']}'.",
        "plan",
    )
    return {"message": "Subscription plan deleted."}
