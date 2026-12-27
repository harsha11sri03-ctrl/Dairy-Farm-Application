from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import get_current_user, require_roles
from app.database import plans_col, products_col, subscriptions_col
from app.schemas import (
    SubscriptionCreateRequest,
    SubscriptionToggleRequest,
    SubscriptionUpdateRequest,
)
from app.utils import log_activity, serialize_doc, to_object_id, today_str, utc_now_iso

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions"])


@router.get("")
def list_subscriptions(current_user: dict = Depends(get_current_user)):
    query: dict = {}
    if current_user["role"] == "customer":
        query["customer_id"] = current_user["id"]
    subs = [serialize_doc(doc) for doc in subscriptions_col.find(query).sort("created_at", -1)]
    return {"subscriptions": subs}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_subscription(
    payload: SubscriptionCreateRequest,
    current_user: dict = Depends(require_roles("customer", "admin")),
):
    prod = products_col.find_one({"_id": to_object_id(payload.product_id, "product ID")})
    if not prod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    discount_map = {"Daily": 10.0, "Alternate-Day": 7.0, "Weekly": 15.0}
    plan_name = f"{payload.frequency} Plan"
    discount = discount_map.get(payload.frequency, 5.0)

    if payload.plan_id:
        plan_doc = plans_col.find_one({"_id": to_object_id(payload.plan_id, "plan ID")})
        if plan_doc:
            plan_name = plan_doc["name"]
            discount = float(plan_doc.get("discount_percent", discount))

    sub_doc = {
        "customer_id": current_user["id"],
        "customer_name": current_user["name"],
        "product_id": str(prod["_id"]),
        "product_name": prod["name"],
        "unit_size": prod["unit_size"],
        "unit_price": float(prod["price"]),
        "qty": payload.qty,
        "frequency": payload.frequency,
        "delivery_slot": payload.delivery_slot,
        "plan_id": payload.plan_id,
        "plan_name": plan_name,
        "discount_percent": discount,
        "status": "active",
        "start_date": payload.start_date or today_str(),
        "created_at": utc_now_iso(),
    }
    res = subscriptions_col.insert_one(sub_doc)
    sub_doc["_id"] = res.inserted_id
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Started Subscription",
        f"{payload.frequency} subscription for {payload.qty}× {prod['name']} ({prod['unit_size']}).",
        "subscription",
    )
    return serialize_doc(sub_doc)


@router.put("/{sub_id}")
def update_subscription(
    sub_id: str,
    payload: SubscriptionUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    oid = to_object_id(sub_id, "subscription ID")
    existing = subscriptions_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found.")
    if current_user["role"] == "customer" and existing.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    updates = payload.model_dump(exclude_none=True)
    if "frequency" in updates:
        discount_map = {"Daily": 10.0, "Alternate-Day": 7.0, "Weekly": 15.0}
        updates["discount_percent"] = discount_map.get(updates["frequency"], 5.0)
    if updates:
        subscriptions_col.update_one({"_id": oid}, {"$set": updates})
    updated = subscriptions_col.find_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Updated Subscription",
        f"Updated subscription for {updated.get('product_name')}.",
        "subscription",
    )
    return serialize_doc(updated)


@router.patch("/{sub_id}/toggle")
def toggle_subscription(
    sub_id: str,
    payload: SubscriptionToggleRequest,
    current_user: dict = Depends(get_current_user),
):
    oid = to_object_id(sub_id, "subscription ID")
    existing = subscriptions_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found.")
    if current_user["role"] == "customer" and existing.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    subscriptions_col.update_one({"_id": oid}, {"$set": {"status": payload.status}})
    updated = subscriptions_col.find_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Subscription Status Changed",
        f"{updated.get('product_name')} subscription set to {payload.status}.",
        "subscription",
    )
    return serialize_doc(updated)


@router.delete("/{sub_id}")
def delete_subscription(
    sub_id: str,
    current_user: dict = Depends(get_current_user),
):
    oid = to_object_id(sub_id, "subscription ID")
    existing = subscriptions_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found.")
    if current_user["role"] == "customer" and existing.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    subscriptions_col.delete_one({"_id": oid})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Cancelled Subscription",
        f"Cancelled subscription for {existing.get('product_name')}.",
        "subscription",
    )
    return {"message": "Subscription cancelled successfully."}
