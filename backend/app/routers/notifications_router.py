from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import get_current_user
from app.database import notifications_col
from app.notifier import email_configured, sms_configured
from app.utils import serialize_doc, to_object_id

router = APIRouter(prefix="/api/notifications", tags=["Customer Notifications"])


@router.get("/channel-status")
def get_channel_status(current_user: dict = Depends(get_current_user)):
    return {
        "email_mode": "live_smtp" if email_configured() else "demo_log",
        "sms_mode": "live_twilio" if sms_configured() else "demo_log",
    }


@router.get("")
def list_notifications(current_user: dict = Depends(get_current_user)):
    items = [
        serialize_doc(doc)
        for doc in notifications_col.find({"user_id": current_user["id"]})
        .sort("created_at", -1)
        .limit(40)
    ]
    unread_count = notifications_col.count_documents(
        {"user_id": current_user["id"], "is_read": False}
    )
    return {"notifications": items, "unread_count": unread_count}


@router.patch("/read-all")
def mark_all_read(current_user: dict = Depends(get_current_user)):
    notifications_col.update_many(
        {"user_id": current_user["id"], "is_read": False},
        {"$set": {"is_read": True}},
    )
    return {"ok": True, "unread_count": 0}


@router.patch("/{notif_id}/read")
def mark_one_read(notif_id: str, current_user: dict = Depends(get_current_user)):
    oid = to_object_id(notif_id, "notification ID")
    doc = notifications_col.find_one({"_id": oid})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found."
        )
    if doc.get("user_id") != current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied."
        )
    notifications_col.update_one({"_id": oid}, {"$set": {"is_read": True}})
    unread_count = notifications_col.count_documents(
        {"user_id": current_user["id"], "is_read": False}
    )
    return {"ok": True, "unread_count": unread_count}
