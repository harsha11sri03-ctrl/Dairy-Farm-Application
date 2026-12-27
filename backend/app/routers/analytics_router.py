from collections import defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from app.auth import require_roles
from app.database import (
    activity_logs_col,
    milk_logs_col,
    orders_col,
    products_col,
    subscriptions_col,
    users_col,
    wastage_logs_col,
)
from app.utils import compute_stock_status, serialize_doc, today_str

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reports"])


@router.get("/admin-overview")
def get_admin_overview(current_user: dict = Depends(require_roles("admin"))):
    today = today_str()
    all_orders = [o for o in orders_col.find({}) if o.get("status") != "Cancelled"]
    all_products = list(products_col.find({}))
    all_milk_logs = list(milk_logs_col.find({}))

    daily_revenue = round(
        sum(float(o.get("total_amount", 0)) for o in all_orders if str(o.get("created_at", "")).startswith(today)),
        2,
    )
    month_prefix = today[:7]
    monthly_revenue = round(
        sum(
            float(o.get("total_amount", 0))
            for o in all_orders
            if str(o.get("created_at", "")).startswith(month_prefix)
        ),
        2,
    )
    total_revenue = round(sum(float(o.get("total_amount", 0)) for o in all_orders), 2)

    active_customers = users_col.count_documents({"role": "customer", "status": "active"})
    active_storekeepers = users_col.count_documents({"role": "storekeeper", "status": "active"})
    active_subscriptions = subscriptions_col.count_documents({"status": "active"})
    pending_orders = orders_col.count_documents({"status": {"$in": ["Pending", "Packed", "Out for Delivery"]}})

    total_liters_sold = 0.0
    category_revenue: dict[str, float] = defaultdict(float)
    for o in all_orders:
        for item in o.get("items", []):
            total_liters_sold += float(item.get("liter_equivalent", 0.0)) * float(item.get("qty", 0))
            category_revenue[item.get("category", "Other")] += float(item.get("line_total", 0.0))

    low_stock_products = []
    for p in all_products:
        st = compute_stock_status(float(p.get("stock_qty", 0)), float(p.get("low_stock_threshold", 15)))
        if st != "In Stock":
            p["status"] = st
            low_stock_products.append(serialize_doc(p))

    unpaid_dues = round(
        sum(float(o.get("total_amount", 0)) for o in all_orders if o.get("payment_status") != "Paid"),
        2,
    )

    # 7-day trend for Revenue & Milk Collection
    last_7_days = [
        (datetime.now(timezone.utc) - timedelta(days=i)).strftime("%Y-%m-%d")
        for i in range(6, -1, -1)
    ]
    rev_by_day: dict[str, float] = defaultdict(float)
    for o in all_orders:
        day = str(o.get("created_at", ""))[:10]
        if day in last_7_days:
            rev_by_day[day] += float(o.get("total_amount", 0))

    milk_by_day: dict[str, float] = defaultdict(float)
    for m in all_milk_logs:
        day = m.get("date", "")
        if day in last_7_days:
            milk_by_day[day] += float(m.get("raw_milk_liters", 0))

    recent_activity = [
        serialize_doc(doc)
        for doc in activity_logs_col.find({}).sort("created_at", -1).limit(8)
    ]

    return {
        "kpis": {
            "daily_revenue": daily_revenue,
            "monthly_revenue": monthly_revenue,
            "total_revenue": total_revenue,
            "active_customers": active_customers,
            "active_storekeepers": active_storekeepers,
            "active_subscriptions": active_subscriptions,
            "total_liters_sold": round(total_liters_sold, 1),
            "pending_orders": pending_orders,
            "low_stock_alerts": len(low_stock_products),
            "unpaid_dues": unpaid_dues,
        },
        "charts": {
            "labels": [d[5:] for d in last_7_days],
            "daily_revenue": [round(rev_by_day[d], 2) for d in last_7_days],
            "milk_collected_liters": [round(milk_by_day[d], 1) for d in last_7_days],
            "category_labels": list(category_revenue.keys()),
            "category_revenue": [round(v, 2) for v in category_revenue.values()],
        },
        "low_stock_products": low_stock_products,
        "recent_activity": recent_activity,
    }


@router.get("/storekeeper-overview")
def get_storekeeper_overview(current_user: dict = Depends(require_roles("storekeeper", "admin"))):
    today = today_str()
    today_logs = list(milk_logs_col.find({"date": today}))
    today_milk_liters = round(sum(float(m.get("raw_milk_liters", 0)) for m in today_logs), 1)
    morning_milk = round(
        sum(float(m.get("raw_milk_liters", 0)) for m in today_logs if m.get("session") == "Morning"), 1
    )
    evening_milk = round(
        sum(float(m.get("raw_milk_liters", 0)) for m in today_logs if m.get("session") == "Evening"), 1
    )

    low_stock_items = []
    expiring_soon = []
    cutoff = (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d")

    for p in products_col.find({}):
        st = compute_stock_status(float(p.get("stock_qty", 0)), float(p.get("low_stock_threshold", 15)))
        p["status"] = st
        if st != "In Stock":
            low_stock_items.append(serialize_doc(p))
        if p.get("expiry_date") and str(p.get("expiry_date")) <= cutoff:
            expiring_soon.append(serialize_doc(p))

    pending_count = orders_col.count_documents({"status": "Pending"})
    packed_count = orders_col.count_documents({"status": "Packed"})
    out_count = orders_col.count_documents({"status": "Out for Delivery"})
    today_wastage = round(
        sum(float(w.get("qty", 0)) for w in wastage_logs_col.find({"date": today})), 1
    )

    return {
        "today": today,
        "today_milk_liters": today_milk_liters,
        "morning_milk_liters": morning_milk,
        "evening_milk_liters": evening_milk,
        "pending_orders": pending_count,
        "packed_orders": packed_count,
        "out_for_delivery": out_count,
        "low_stock_count": len(low_stock_items),
        "expiring_soon_count": len(expiring_soon),
        "today_wastage_units": today_wastage,
        "low_stock_items": low_stock_items,
        "expiring_soon_items": expiring_soon,
    }


@router.get("/customer-billing")
def get_customer_billing(current_user: dict = Depends(require_roles("customer", "admin"))):
    my_orders = [
        serialize_doc(o)
        for o in orders_col.find({"customer_id": current_user["id"], "status": {"$ne": "Cancelled"}}).sort(
            "created_at", -1
        )
    ]
    month_prefix = today_str()[:7]
    monthly_total = round(
        sum(float(o.get("total_amount", 0)) for o in my_orders if str(o.get("created_at", "")).startswith(month_prefix)),
        2,
    )
    total_paid = round(
        sum(float(o.get("total_amount", 0)) for o in my_orders if o.get("payment_status") == "Paid"),
        2,
    )
    pending_dues = round(
        sum(float(o.get("total_amount", 0)) for o in my_orders if o.get("payment_status") != "Paid"),
        2,
    )
    active_subs = subscriptions_col.count_documents({"customer_id": current_user["id"], "status": "active"})
    unpaid_orders = [o for o in my_orders if o.get("payment_status") != "Paid"]

    return {
        "month": month_prefix,
        "monthly_total": monthly_total,
        "total_paid": total_paid,
        "pending_dues": pending_dues,
        "wallet_balance": float(current_user.get("wallet_balance", 0.0)),
        "active_subscriptions": active_subs,
        "total_orders": len(my_orders),
        "unpaid_orders": unpaid_orders,
        "recent_invoices": my_orders[:10],
    }


@router.get("/reports")
def get_admin_reports(current_user: dict = Depends(require_roles("admin"))):
    all_orders = [
        serialize_doc(o)
        for o in orders_col.find({"status": {"$ne": "Cancelled"}}).sort("created_at", -1)
    ]

    # Group customer unpaid dues
    dues_by_customer: dict[str, dict] = {}
    for o in all_orders:
        if o.get("payment_status") != "Paid":
            cid = o["customer_id"]
            if cid not in dues_by_customer:
                dues_by_customer[cid] = {
                    "customer_id": cid,
                    "customer_name": o.get("customer_name", "Customer"),
                    "customer_phone": o.get("customer_phone", ""),
                    "unpaid_orders_count": 0,
                    "total_due": 0.0,
                    "order_ids": [],
                }
            dues_by_customer[cid]["unpaid_orders_count"] += 1
            dues_by_customer[cid]["total_due"] = round(
                dues_by_customer[cid]["total_due"] + float(o.get("total_amount", 0)), 2
            )
            dues_by_customer[cid]["order_ids"].append(o["id"])

    # Daily sales summary
    daily_sales_map: dict[str, dict] = {}
    for o in all_orders:
        day = str(o.get("created_at", ""))[:10]
        if day not in daily_sales_map:
            daily_sales_map[day] = {"date": day, "orders": 0, "revenue": 0.0, "paid": 0.0, "unpaid": 0.0}
        daily_sales_map[day]["orders"] += 1
        amt = float(o.get("total_amount", 0))
        daily_sales_map[day]["revenue"] = round(daily_sales_map[day]["revenue"] + amt, 2)
        if o.get("payment_status") == "Paid":
            daily_sales_map[day]["paid"] = round(daily_sales_map[day]["paid"] + amt, 2)
        else:
            daily_sales_map[day]["unpaid"] = round(daily_sales_map[day]["unpaid"] + amt, 2)

    stock_movements = [
        serialize_doc(doc)
        for doc in activity_logs_col.find({"category": {"$in": ["inventory", "wastage", "milk_log", "order"]}})
        .sort("created_at", -1)
        .limit(25)
    ]

    return {
        "daily_sales": sorted(daily_sales_map.values(), key=lambda x: x["date"], reverse=True),
        "unpaid_customer_dues": sorted(dues_by_customer.values(), key=lambda x: x["total_due"], reverse=True),
        "stock_movements": stock_movements,
    }
