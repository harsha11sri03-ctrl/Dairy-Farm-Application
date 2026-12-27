from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import hash_password, require_roles, sanitize_user
from app.database import activity_logs_col, users_col
from app.schemas import CreateStorekeeperRequest, UpdateUserRequest, UpdateUserStatusRequest
from app.utils import log_activity, serialize_doc, to_object_id, utc_now_iso

router = APIRouter(prefix="/api/users", tags=["User Management (Admin)"])


@router.get("")
def list_users(
    role: str | None = None,
    current_user: dict = Depends(require_roles("admin")),
):
    query = {}
    if role and role != "all":
        query["role"] = role
    users = [sanitize_user(doc) for doc in users_col.find(query).sort("created_at", -1)]
    return {"users": users}


@router.post("/storekeeper", status_code=status.HTTP_201_CREATED)
def create_storekeeper(
    payload: CreateStorekeeperRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    email = payload.email.strip().lower()
    if users_col.find_one({"email": email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    doc = {
        "name": payload.name.strip(),
        "email": email,
        "phone": payload.phone.strip(),
        "password_hash": hash_password(payload.password),
        "role": "storekeeper",
        "address": payload.address.strip(),
        "delivery_slot": "Morning",
        "status": "active",
        "wallet_balance": 0.0,
        "created_at": utc_now_iso(),
    }
    res = users_col.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Created Storekeeper",
        f"Created storekeeper account for {doc['name']} ({email}).",
        "user",
    )
    return sanitize_user(doc)


@router.patch("/{user_id}/status")
def update_user_status(
    user_id: str,
    payload: UpdateUserStatusRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    if user_id == current_user["id"] and payload.status == "inactive":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own admin account.",
        )
    oid = to_object_id(user_id, "user ID")
    existing = users_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    users_col.update_one({"_id": oid}, {"$set": {"status": payload.status}})
    updated = users_col.find_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "User Status Updated",
        f"Set {updated['name']} ({updated['role']}) to {payload.status}.",
        "user",
    )
    return sanitize_user(updated)


@router.put("/{user_id}")
def update_user(
    user_id: str,
    payload: UpdateUserRequest,
    current_user: dict = Depends(require_roles("admin")),
):
    oid = to_object_id(user_id, "user ID")
    if not users_col.find_one({"_id": oid}):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    updates = payload.model_dump(exclude_none=True)
    if updates:
        users_col.update_one({"_id": oid}, {"$set": updates})
    return sanitize_user(users_col.find_one({"_id": oid}))


@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    current_user: dict = Depends(require_roles("admin")),
):
    if user_id == current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own admin account.",
        )
    oid = to_object_id(user_id, "user ID")
    existing = users_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    users_col.delete_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Deleted User",
        f"Removed {existing['role']} account {existing['name']}.",
        "user",
    )
    return {"message": "User removed."}


@router.get("/activity-logs")
def get_activity_logs(
    limit: int = 40,
    current_user: dict = Depends(require_roles("admin")),
):
    logs = [
        serialize_doc(doc)
        for doc in activity_logs_col.find({}).sort("created_at", -1).limit(min(limit, 100))
    ]
    return {"logs": logs}
