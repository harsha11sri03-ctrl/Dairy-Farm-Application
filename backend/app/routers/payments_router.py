import hashlib
import hmac
import random
import urllib.parse
import uuid
from datetime import timedelta
from typing import Literal, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from app.auth import get_current_user
from app.config import settings
from app.database import orders_col, payments_col, users_col
from app.utils import log_activity, serialize_doc, to_object_id, utc_now, utc_now_iso

router = APIRouter(prefix="/api/payments", tags=["UPI Payments & Auto-Verification"])


class PaymentInitiateRequest(BaseModel):
    mode: Literal["single_order", "all_dues", "cart_checkout", "wallet_topup"]
    amount: float = Field(gt=0, le=50000)
    note: str = Field(default="Healthy Morning Dairy Payment", max_length=120)
    order_ids: list[str] = Field(default_factory=list)


class WalletTopupRequest(BaseModel):
    amount: float = Field(gt=0, le=50000)
    payment_reference: Optional[str] = Field(default=None, max_length=100)


class PaymentWebhookPayload(BaseModel):
    session_id: str
    status: Literal["paid", "failed"] = "paid"
    utr: Optional[str] = None
    gateway_payment_id: Optional[str] = None


def _settle_session(session_doc: dict, utr: str, actor_label: str = "UPI Webhook") -> dict:
    """Idempotently mark a payment session and its linked orders as Paid."""
    if session_doc.get("status") == "paid":
        return session_doc

    now_iso = utc_now_iso()
    final_utr = (utr or f"UTR{random.randint(100000000000, 999999999999)}").strip()

    payments_col.update_one(
        {"_id": session_doc["_id"]},
        {
            "$set": {
                "status": "paid",
                "utr": final_utr,
                "verified_by": actor_label,
                "paid_at": now_iso,
                "updated_at": now_iso,
            }
        },
    )

    # Automatically credit Dairy Wallet for wallet_topup sessions
    if session_doc.get("mode") == "wallet_topup":
        cid = session_doc.get("customer_id")
        amt = round(float(session_doc.get("amount", 0.0)), 2)
        if cid and amt > 0:
            users_col.update_one(
                {"_id": to_object_id(cid, "customer ID")},
                {"$inc": {"wallet_balance": amt}},
            )
            log_activity(
                cid,
                session_doc.get("customer_name", "Customer"),
                "customer",
                "Wallet Top-Up",
                f"Added ₹{amt:.2f} to Dairy Wallet via {actor_label} (UTR: {final_utr}).",
                "billing",
            )
        return payments_col.find_one({"_id": session_doc["_id"]})

    # Automatically mark linked existing invoices as Paid
    settled_order_numbers: list[str] = []
    for oid_str in session_doc.get("order_ids", []):
        oid = to_object_id(oid_str, "order ID")
        ord_doc = orders_col.find_one({"_id": oid})
        if ord_doc and ord_doc.get("payment_status") != "Paid":
            orders_col.update_one(
                {"_id": oid},
                {
                    "$set": {
                        "payment_status": "Paid",
                        "payment_method": "UPI / Online",
                        "payment_reference": final_utr,
                        "updated_at": now_iso,
                    }
                },
            )
            settled_order_numbers.append(ord_doc.get("order_number", oid_str))

    details = f"Auto-verified ₹{session_doc.get('amount', 0):.2f} via {actor_label} (UTR: {final_utr})"
    if settled_order_numbers:
        details += f" for {', '.join(settled_order_numbers)}"
    log_activity(
        session_doc.get("customer_id", "system"),
        session_doc.get("customer_name", "Customer"),
        "customer",
        "UPI Auto-Verified",
        details,
        "billing",
    )

    return payments_col.find_one({"_id": session_doc["_id"]})


@router.post("/initiate", status_code=status.HTTP_201_CREATED)
def initiate_upi_payment(
    payload: PaymentInitiateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Create a tracked UPI payment session for automatic status polling & webhook verification."""
    # Validate ownership of any linked orders
    verified_amount = round(float(payload.amount), 2)
    if payload.order_ids:
        total_from_db = 0.0
        for oid_str in payload.order_ids:
            ord_doc = orders_col.find_one({"_id": to_object_id(oid_str, "order ID")})
            if not ord_doc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
            if current_user["role"] == "customer" and ord_doc.get("customer_id") != current_user["id"]:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
            if ord_doc.get("payment_status") != "Paid":
                total_from_db += float(ord_doc.get("total_amount", 0.0))
        if total_from_db <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected invoice(s) are already paid.")
        verified_amount = round(total_from_db, 2)

    session_id = f"PAY-{uuid.uuid4().hex[:12].upper()}"
    now = utc_now()
    expires_at = (now + timedelta(minutes=10)).isoformat()

    upi_params = urllib.parse.urlencode(
        {
            "pa": settings.UPI_ID,
            "pn": settings.UPI_MERCHANT_NAME,
            "am": f"{verified_amount:.2f}",
            "cu": "INR",
            "tr": session_id,
            "tn": payload.note[:60],
        }
    )
    upi_uri = f"upi://pay?{upi_params}"

    doc = {
        "session_id": session_id,
        "customer_id": current_user["id"],
        "customer_name": current_user["name"],
        "mode": payload.mode,
        "order_ids": payload.order_ids,
        "amount": verified_amount,
        "note": payload.note,
        "upi_id": settings.UPI_ID,
        "merchant_name": settings.UPI_MERCHANT_NAME,
        "upi_uri": upi_uri,
        "status": "pending",
        "utr": "",
        "verified_by": "",
        "simulation_enabled": settings.ENABLE_PAYMENT_SIMULATION,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "expires_at": expires_at,
    }
    res = payments_col.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_doc(doc)


@router.get("/status/{session_id}")
def get_payment_status(
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Frontend polls this endpoint every 2.5s to auto-detect webhook confirmation."""
    doc = payments_col.find_one({"session_id": session_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment session not found.")
    if current_user["role"] == "customer" and doc.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    # Auto-expire pending sessions past expires_at
    if doc.get("status") == "pending" and doc.get("expires_at"):
        if utc_now_iso() > doc["expires_at"]:
            payments_col.update_one(
                {"_id": doc["_id"]},
                {"$set": {"status": "expired", "updated_at": utc_now_iso()}},
            )
            doc = payments_col.find_one({"_id": doc["_id"]})

    return {
        "session_id": doc["session_id"],
        "status": doc["status"],
        "amount": doc["amount"],
        "utr": doc.get("utr", ""),
        "verified_by": doc.get("verified_by", ""),
        "paid_at": doc.get("paid_at"),
        "expires_at": doc.get("expires_at"),
    }


@router.post("/webhook")
def payment_gateway_webhook(
    payload: PaymentWebhookPayload,
    x_webhook_signature: Optional[str] = Header(default=None),
):
    """
    Production webhook endpoint called by your UPI Payment Gateway
    (Razorpay / Cashfree / PhonePe PG / Paytm) after bank confirmation.
    Validates HMAC-SHA256 signature if X-Webhook-Signature header is provided.
    """
    doc = payments_col.find_one({"session_id": payload.session_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment session not found.")

    if x_webhook_signature:
        expected = hmac.new(
            settings.PAYMENT_WEBHOOK_SECRET.encode("utf-8"),
            payload.session_id.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, x_webhook_signature):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")

    if payload.status == "failed":
        payments_col.update_one(
            {"_id": doc["_id"]},
            {"$set": {"status": "failed", "updated_at": utc_now_iso()}},
        )
        return {"ok": True, "status": "failed"}

    utr = payload.utr or payload.gateway_payment_id or f"UTR{random.randint(100000000000, 999999999999)}"
    updated = _settle_session(doc, utr, actor_label="Payment Gateway Webhook")
    return {"ok": True, "status": updated["status"], "utr": updated["utr"]}


@router.post("/simulate-webhook/{session_id}")
def simulate_bank_confirmation(
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Demo/local helper that simulates a bank/gateway webhook firing after scanning the QR.
    Allows testing the full automatic polling verification flow without live bank credentials.
    Disable in production by setting ENABLE_PAYMENT_SIMULATION=false in backend/.env.
    """
    if not settings.ENABLE_PAYMENT_SIMULATION:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Payment simulation is disabled in this environment.",
        )

    doc = payments_col.find_one({"session_id": session_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment session not found.")
    if current_user["role"] == "customer" and doc.get("customer_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    utr = f"UPI{random.randint(100000000000, 999999999999)}"
    updated = _settle_session(doc, utr, actor_label="Simulated Bank Webhook")
    return {
        "ok": True,
        "session_id": updated["session_id"],
        "status": updated["status"],
        "utr": updated["utr"],
    }


@router.post("/wallet/topup")
def manual_wallet_topup(
    payload: WalletTopupRequest,
    current_user: dict = Depends(get_current_user),
):
    """Credit customer Dairy Wallet directly (used for manual static-UPI UTR fallback)."""
    amt = round(float(payload.amount), 2)
    ref = (payload.payment_reference or f"UPI{random.randint(100000000000, 999999999999)}").strip()
    oid = to_object_id(current_user["id"], "user ID")
    users_col.update_one({"_id": oid}, {"$inc": {"wallet_balance": amt}})
    updated = users_col.find_one({"_id": oid})
    new_balance = round(float(updated.get("wallet_balance", 0.0)), 2) if updated else amt

    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Wallet Top-Up",
        f"Added ₹{amt:.2f} to Dairy Wallet (Ref: {ref}). New balance: ₹{new_balance:.2f}.",
        "billing",
    )
    return {
        "ok": True,
        "added_amount": amt,
        "wallet_balance": new_balance,
        "payment_reference": ref,
    }
