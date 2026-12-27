from datetime import datetime, timezone
from typing import Any
from bson import ObjectId
from fastapi import HTTPException, status
from app.database import activity_logs_col, notifications_col, users_col
from app.notifier import dispatch_external_notifications


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    return utc_now().isoformat()


def today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def to_object_id(id_str: str, label: str = "ID") -> ObjectId:
    if not ObjectId.is_valid(id_str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label}: {id_str}",
        )
    return ObjectId(id_str)


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert MongoDB ObjectIds and datetimes into JSON-safe values."""
    if doc is None:
        return None
    out: dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            out["id"] = str(value)
        elif isinstance(value, ObjectId):
            out[key] = str(value)
        elif isinstance(value, datetime):
            out[key] = value.isoformat()
        elif isinstance(value, list):
            out[key] = [
                serialize_doc(item)
                if isinstance(item, dict)
                else (str(item) if isinstance(item, ObjectId) else item)
                for item in value
            ]
        elif isinstance(value, dict):
            out[key] = serialize_doc(value)
        else:
            out[key] = value
    return out


def compute_stock_status(stock_qty: float, low_stock_threshold: float = 15) -> str:
    if stock_qty <= 0:
        return "Out of Stock"
    if stock_qty <= low_stock_threshold:
        return "Limited Stock"
    return "In Stock"


def log_activity(
    actor_id: str,
    actor_name: str,
    actor_role: str,
    action: str,
    details: str,
    category: str = "general",
) -> None:
    activity_logs_col.insert_one(
        {
            "actor_id": actor_id,
            "actor_name": actor_name,
            "actor_role": actor_role,
            "action": action,
            "details": details,
            "category": category,
            "created_at": utc_now_iso(),
        }
    )


def create_notification(
    user_id: str,
    title: str,
    message: str,
    notif_type: str = "order",
    order_number: str = "",
    send_external: bool = True,
) -> None:
    """Create an in-app notification AND dispatch Email + SMS to the customer."""
    email_status = "skipped"
    sms_status = "skipped"
    if send_external and ObjectId.is_valid(user_id):
        user_doc = users_col.find_one({"_id": ObjectId(user_id)})
        if user_doc:
            result = dispatch_external_notifications(
                user_doc.get("email", ""),
                user_doc.get("phone", ""),
                title,
                message,
            )
            email_status = result["email_status"]
            sms_status = result["sms_status"]

    notifications_col.insert_one(
        {
            "user_id": user_id,
            "title": title,
            "message": message,
            "type": notif_type,
            "order_number": order_number,
            "email_status": email_status,
            "sms_status": sms_status,
            "is_read": False,
            "created_at": utc_now_iso(),
        }
    )
