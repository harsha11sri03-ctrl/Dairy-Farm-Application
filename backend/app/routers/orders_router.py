import random
from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import get_current_user, require_roles
from app.database import orders_col, products_col, users_col
from app.schemas import OrderCreateRequest, OrderPayRequest, OrderStatusUpdateRequest
from app.utils import (
    compute_stock_status,
    create_notification,
    log_activity,
    serialize_doc,
    to_object_id,
    today_str,
    utc_now_iso,
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.get("")
def list_orders(
    status_filter: str | None = None,
    slot: str | None = None,
    current_user: dict = Depends(get_current_user),
):
    query: dict = {}
    if current_user["role"] == "customer":
        query["customer_id"] = current_user["id"]
    if status_filter and status_filter != "All":
        query["status"] = status_filter
    if slot and slot != "All":
        query["delivery_slot"] = slot

    orders = [serialize_doc(doc) for doc in orders_col.find(query).sort("created_at", -1)]
    return {"orders": orders}


@router.get("/delivery-list/daily")
def get_daily_delivery_list(
    date: str | None = None,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    target_date = date or today_str()
    query = {
        "status": {"$in": ["Pending", "Packed", "Out for Delivery"]},
    }
    morning = []
    evening = []
    for doc in orders_col.find(query).sort("created_at", 1):
        s_doc = serialize_doc(doc)
        if s_doc.get("delivery_slot") == "Evening":
            evening.append(s_doc)
        else:
            morning.append(s_doc)

    return {
        "date": target_date,
        "morning_slot": morning,
        "evening_slot": evening,
        "total_orders": len(morning) + len(evening),
    }


@router.get("/{order_id}")
def get_order(order_id: str, current_user: dict = Depends(get_current_user)):
    doc = orders_col.find_one({"_id": to_object_id(order_id, "order ID")})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if current_user["role"] == "customer" and doc.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return serialize_doc(doc)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreateRequest,
    current_user: dict = Depends(require_roles("customer", "admin")),
):
    order_items = []
    subtotal = 0.0
    products_to_decrement: list[tuple] = []

    for item_in in payload.items:
        p_oid = to_object_id(item_in.product_id, "product ID")
        prod = products_col.find_one({"_id": p_oid})
        if not prod:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product not found: {item_in.product_id}",
            )
        available = float(prod.get("stock_qty", 0))
        if available < item_in.qty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for {prod['name']} ({prod['unit_size']}). Available: {int(available)}.",
            )
        line_total = round(float(prod["price"]) * item_in.qty, 2)
        subtotal += line_total
        order_items.append(
            {
                "product_id": str(prod["_id"]),
                "name": prod["name"],
                "category": prod["category"],
                "unit_size": prod["unit_size"],
                "unit_price": float(prod["price"]),
                "qty": item_in.qty,
                "line_total": line_total,
                "liter_equivalent": float(prod.get("liter_equivalent", 0.0)),
            }
        )
        products_to_decrement.append((p_oid, prod, item_in.qty))

    discount_amount = round(subtotal * 0.10, 2) if payload.order_type == "subscription" else 0.0
    total_amount = round(subtotal - discount_amount, 2)

    payment_status = "Unpaid"
    if payload.payment_method == "Wallet":
        user_doc = users_col.find_one({"_id": to_object_id(current_user["id"], "user ID")})
        balance = float(user_doc.get("wallet_balance", 0.0)) if user_doc else 0.0
        if balance >= total_amount:
            users_col.update_one(
                {"_id": to_object_id(current_user["id"], "user ID")},
                {"$inc": {"wallet_balance": -total_amount}},
            )
            payment_status = "Paid"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient wallet balance (₹{balance:.2f}). Please choose Monthly Bill, UPI, or Cash on Delivery.",
            )
    elif payload.payment_method == "UPI / Online":
        payment_status = "Paid"

    # Deduct inventory
    for p_oid, prod, qty in products_to_decrement:
        new_qty = max(0.0, float(prod.get("stock_qty", 0)) - qty)
        new_status = compute_stock_status(new_qty, float(prod.get("low_stock_threshold", 15)))
        products_col.update_one(
            {"_id": p_oid},
            {"$set": {"stock_qty": new_qty, "status": new_status, "updated_at": utc_now_iso()}},
        )

    seq = orders_col.count_documents({}) + 1001
    order_number = f"PM-2026-{seq}{random.randint(1, 9)}"
    now_iso = utc_now_iso()
    order_doc = {
        "order_number": order_number,
        "customer_id": current_user["id"],
        "customer_name": current_user["name"],
        "customer_phone": current_user["phone"],
        "delivery_address": (payload.delivery_address or current_user["address"]).strip(),
        "items": order_items,
        "order_type": payload.order_type,
        "delivery_slot": payload.delivery_slot,
        "subtotal": round(subtotal, 2),
        "discount_amount": discount_amount,
        "total_amount": total_amount,
        "payment_method": payload.payment_method,
        "payment_status": payment_status,
        "payment_reference": (payload.payment_reference or "").strip(),
        "status": "Pending",
        "notes": payload.notes.strip(),
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    res = orders_col.insert_one(order_doc)
    order_doc["_id"] = res.inserted_id

    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Placed Order",
        f"Order {order_number} (₹{total_amount:.2f}, {payload.delivery_slot} slot).",
        "order",
    )
    create_notification(
        current_user["id"],
        "🎉 Order Placed Successfully!",
        f"Order {order_number} (₹{total_amount:.2f}) is confirmed for your {payload.delivery_slot} delivery slot.",
        "order_placed",
        order_number,
    )
    return serialize_doc(order_doc)


@router.post("/{order_id}/cancel")
def cancel_order_by_customer(
    order_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Allow a customer (or admin) to cancel an order ONLY before it is Packed."""
    oid = to_object_id(order_id, "order ID")
    existing = orders_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if current_user["role"] == "customer" and existing.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    if existing.get("status") == "Cancelled":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order is already cancelled.")
    if existing.get("status") != "Pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Orders can only be cancelled before they are packed.",
        )

    # Restore stock quantities
    for item in existing.get("items", []):
        p_oid = to_object_id(item["product_id"], "product ID")
        prod = products_col.find_one({"_id": p_oid})
        if prod:
            new_qty = float(prod.get("stock_qty", 0)) + float(item["qty"])
            products_col.update_one(
                {"_id": p_oid},
                {
                    "$set": {
                        "stock_qty": new_qty,
                        "status": compute_stock_status(
                            new_qty, float(prod.get("low_stock_threshold", 15))
                        ),
                        "updated_at": utc_now_iso(),
                    }
                },
            )

    refunded_amount = 0.0
    if existing.get("payment_status") == "Paid":
        refunded_amount = round(float(existing.get("total_amount", 0.0)), 2)
        users_col.update_one(
            {"_id": to_object_id(existing["customer_id"], "customer ID")},
            {"$inc": {"wallet_balance": refunded_amount}},
        )

    orders_col.update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "Cancelled",
                "updated_at": utc_now_iso(),
                "refund_amount": refunded_amount,
            }
        },
    )
    updated = orders_col.find_one({"_id": oid})
    order_no = updated.get("order_number", order_id)
    refund_note = (
        f" ₹{refunded_amount:.2f} has been refunded to your Dairy Wallet."
        if refunded_amount > 0
        else ""
    )
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Cancelled Order",
        f"Order {order_no} cancelled before packing.{refund_note}",
        "order",
    )
    create_notification(
        existing["customer_id"],
        "❌ Order Cancelled",
        f"Order {order_no} was cancelled before packing.{refund_note}",
        "order_cancelled",
        order_no,
    )
    return serialize_doc(updated)


@router.patch("/{order_id}/status")
def update_order_status(
    order_id: str,
    payload: OrderStatusUpdateRequest,
    current_user: dict = Depends(require_roles("storekeeper", "admin")),
):
    oid = to_object_id(order_id, "order ID")
    existing = orders_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    # Restore stock when cancelling a non-cancelled order
    if payload.status == "Cancelled" and existing.get("status") != "Cancelled":
        for item in existing.get("items", []):
            p_oid = to_object_id(item["product_id"], "product ID")
            prod = products_col.find_one({"_id": p_oid})
            if prod:
                new_qty = float(prod.get("stock_qty", 0)) + float(item["qty"])
                products_col.update_one(
                    {"_id": p_oid},
                    {
                        "$set": {
                            "stock_qty": new_qty,
                            "status": compute_stock_status(
                                new_qty, float(prod.get("low_stock_threshold", 15))
                            ),
                            "updated_at": utc_now_iso(),
                        }
                    },
                )

    orders_col.update_one(
        {"_id": oid},
        {"$set": {"status": payload.status, "updated_at": utc_now_iso()}},
    )
    updated = orders_col.find_one({"_id": oid})
    order_no = updated.get("order_number", order_id)
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Updated Order Status",
        f"Order {order_no} marked as {payload.status}.",
        "order",
    )

    notif_map = {
        "Packed": (
            "📦 Order Packed & Ready!",
            f"Order {order_no} is freshly packed in cold storage for your {updated.get('delivery_slot')} slot.",
            "order_packed",
        ),
        "Out for Delivery": (
            "🚚 About to Reach You!",
            f"Our delivery partner is on the way with order {order_no}. Please keep your porch bag ready!",
            "order_dispatched",
        ),
        "Delivered": (
            "✅ Order Delivered!",
            f"Order {order_no} has been delivered. Enjoy your fresh dairy from Healthy Morning!",
            "order_delivered",
        ),
        "Cancelled": (
            "❌ Order Cancelled",
            f"Order {order_no} was cancelled by the store. Stock has been restored.",
            "order_cancelled",
        ),
    }
    if payload.status in notif_map:
        title, msg, ntype = notif_map[payload.status]
        create_notification(updated["customer_id"], title, msg, ntype, order_no)

    return serialize_doc(updated)


@router.patch("/{order_id}/pay")
def mark_order_paid(
    order_id: str,
    payload: OrderPayRequest | None = None,
    current_user: dict = Depends(get_current_user),
):
    oid = to_object_id(order_id, "order ID")
    existing = orders_col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if current_user["role"] == "customer" and existing.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    if existing.get("payment_status") == "Paid":
        return serialize_doc(existing)

    pay_method = payload.payment_method if payload else existing.get("payment_method", "UPI / Online")
    pay_ref = (payload.payment_reference or "").strip() if payload else ""
    total_amt = float(existing.get("total_amount", 0.0))

    if pay_method == "Wallet":
        user_doc = users_col.find_one({"_id": to_object_id(existing["customer_id"], "customer ID")})
        balance = float(user_doc.get("wallet_balance", 0.0)) if user_doc else 0.0
        if balance < total_amt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient wallet balance (₹{balance:.2f}). Please pay via UPI QR.",
            )
        users_col.update_one(
            {"_id": to_object_id(existing["customer_id"], "customer ID")},
            {"$inc": {"wallet_balance": -total_amt}},
        )
        if not pay_ref:
            pay_ref = "WALLET-SETTLED"

    orders_col.update_one(
        {"_id": oid},
        {
            "$set": {
                "payment_status": "Paid",
                "payment_method": pay_method,
                "payment_reference": pay_ref,
                "updated_at": utc_now_iso(),
            }
        },
    )
    updated = orders_col.find_one({"_id": oid})
    ref_note = f" (Ref: {pay_ref})" if pay_ref else ""
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Settled Invoice",
        f"Marked order {updated.get('order_number')} (₹{total_amt:.2f}) as Paid via {pay_method}{ref_note}.",
        "billing",
    )
    return serialize_doc(updated)
