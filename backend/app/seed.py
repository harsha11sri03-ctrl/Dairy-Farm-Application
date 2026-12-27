from datetime import datetime, timedelta, timezone
from app.auth import hash_password
from app.database import (
    users_col,
    products_col,
    orders_col,
    subscriptions_col,
    milk_logs_col,
    wastage_logs_col,
    plans_col,
    activity_logs_col,
    ensure_indexes,
)
from app.utils import compute_stock_status


def _date_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%d")


def _iso_offset(days: int, hour: int = 7, minute: int = 30) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.replace(hour=hour, minute=minute, second=0, microsecond=0).isoformat()


def seed_database() -> None:
    """Idempotently seed demo users, products, plans, orders, subscriptions, and logs."""
    ensure_indexes()

    # 1. Users (3 primary demo roles + 2 extra customers for realistic analytics)
    demo_users = [
        {
            "name": "Aarav Mehta",
            "email": "admin@puremeadow.com",
            "phone": "+91 98765 00001",
            "password_hash": hash_password("Admin@123"),
            "role": "admin",
            "address": "PureMeadow Dairy Farm HQ, Green Valley Road",
            "delivery_slot": "Morning",
            "status": "active",
            "wallet_balance": 0.0,
            "created_at": _iso_offset(-45, 9, 0),
        },
        {
            "name": "Rohan Kulkarni",
            "email": "storekeeper@puremeadow.com",
            "phone": "+91 98765 00002",
            "password_hash": hash_password("Store@123"),
            "role": "storekeeper",
            "address": "Cold Storage Unit B, PureMeadow Farm",
            "delivery_slot": "Morning",
            "status": "active",
            "wallet_balance": 0.0,
            "created_at": _iso_offset(-40, 6, 30),
        },
        {
            "name": "Priya Sharma",
            "email": "customer@puremeadow.com",
            "phone": "+91 98765 10010",
            "password_hash": hash_password("Customer@123"),
            "role": "customer",
            "address": "Flat 402, Clover Heights, Indiranagar",
            "delivery_slot": "Morning",
            "status": "active",
            "wallet_balance": 1250.0,
            "created_at": _iso_offset(-30, 8, 15),
        },
        {
            "name": "Vikram Nair",
            "email": "vikram.nair@example.com",
            "phone": "+91 98765 20020",
            "password_hash": hash_password("Customer@123"),
            "role": "customer",
            "address": "18 Maple Lane, Koramangala 4th Block",
            "delivery_slot": "Evening",
            "status": "active",
            "wallet_balance": 640.0,
            "created_at": _iso_offset(-24, 17, 10),
        },
        {
            "name": "Ananya Iyer",
            "email": "ananya.iyer@example.com",
            "phone": "+91 98765 30030",
            "password_hash": hash_password("Customer@123"),
            "role": "customer",
            "address": "Villa 7, Meadow View Enclave, Whitefield",
            "delivery_slot": "Morning",
            "status": "active",
            "wallet_balance": 420.0,
            "created_at": _iso_offset(-18, 7, 45),
        },
    ]

    for u in demo_users:
        if not users_col.find_one({"email": u["email"]}):
            users_col.insert_one(u)

    admin = users_col.find_one({"email": "admin@puremeadow.com"})
    storekeeper = users_col.find_one({"email": "storekeeper@puremeadow.com"})
    customer1 = users_col.find_one({"email": "customer@puremeadow.com"})
    customer2 = users_col.find_one({"email": "vikram.nair@example.com"})
    customer3 = users_col.find_one({"email": "ananya.iyer@example.com"})

    # 2. Subscription Plans
    if plans_col.count_documents({}) == 0:
        plans_col.insert_many(
            [
                {
                    "name": "Daily 1L Milk Plan",
                    "frequency": "Daily",
                    "description": "Fresh A2 cow or buffalo milk chilled and dropped at your doorstep every single morning before 7 AM.",
                    "discount_percent": 10.0,
                    "monthly_price_estimate": 1944.0,
                    "highlights": [
                        "Guaranteed morning slot (5:30 – 7:00 AM)",
                        "Save 10% vs one-time daily orders",
                        "Pause or resume any day with 1 tap",
                        "Zero plastic — sanitized glass bottles",
                    ],
                    "badge": "Most Popular",
                    "is_active": True,
                    "created_at": _iso_offset(-35, 10, 0),
                },
                {
                    "name": "Alternate-Day Plan",
                    "frequency": "Alternate-Day",
                    "description": "Ideal for small households who want farm-fresh milk delivered every other day with flexible slot timing.",
                    "discount_percent": 7.0,
                    "monthly_price_estimate": 1005.0,
                    "highlights": [
                        "Morning or evening delivery slot",
                        "Save 7% on every delivery",
                        "Switch between Cow & Buffalo milk",
                        "No minimum lock-in period",
                    ],
                    "badge": "Flexible",
                    "is_active": True,
                    "created_at": _iso_offset(-35, 10, 5),
                },
                {
                    "name": "Weekly Dairy Box",
                    "frequency": "Weekly",
                    "description": "Curated weekend family bundle featuring fresh milk, creamy curd, artisan paneer, and cultured butter.",
                    "discount_percent": 15.0,
                    "monthly_price_estimate": 2380.0,
                    "highlights": [
                        "Save 15% bulk family discount",
                        "Includes Milk, Curd, Paneer & Butter",
                        "Priority cold-chain morning dispatch",
                        "Free reusable insulated porch bag",
                    ],
                    "badge": "Best Value",
                    "is_active": True,
                    "created_at": _iso_offset(-35, 10, 10),
                },
            ]
        )

    plan_daily = plans_col.find_one({"name": "Daily 1L Milk Plan"})
    plan_alt = plans_col.find_one({"name": "Alternate-Day Plan"})

    # 3. Products (All 7 requested types with varied unit sizes & stock levels)
    if products_col.count_documents({}) == 0:
        sample_products = [
            {
                "name": "Fresh A2 Cow Milk",
                "category": "Cow Milk",
                "unit_size": "1L",
                "price": 72.0,
                "stock_qty": 84,
                "low_stock_threshold": 20,
                "expiry_date": _date_offset(2),
                "description": "Unprocessed, single-origin A2 Gir cow milk chilled within 2 hours of milking. Naturally light and easy to digest.",
                "image_url": "/images/cow-milk.jpg",
                "is_featured": True,
                "is_liter_product": True,
                "liter_equivalent": 1.0,
            },
            {
                "name": "Fresh A2 Cow Milk",
                "category": "Cow Milk",
                "unit_size": "500ml",
                "price": 38.0,
                "stock_qty": 62,
                "low_stock_threshold": 18,
                "expiry_date": _date_offset(2),
                "description": "Convenient half-liter glass bottle of pure pasture-raised cow milk for daily tea, coffee, and smoothies.",
                "image_url": "/images/cow-milk.jpg",
                "is_featured": False,
                "is_liter_product": True,
                "liter_equivalent": 0.5,
            },
            {
                "name": "Rich Buffalo Milk",
                "category": "Buffalo Milk",
                "unit_size": "1L",
                "price": 84.0,
                "stock_qty": 54,
                "low_stock_threshold": 15,
                "expiry_date": _date_offset(2),
                "description": "Thick, naturally creamy full-fat Murrah buffalo milk (6.5%+ fat). Perfect for thick homemade curd, paneer, and desserts.",
                "image_url": "/images/buffalo-milk.jpg",
                "is_featured": True,
                "is_liter_product": True,
                "liter_equivalent": 1.0,
            },
            {
                "name": "Rich Buffalo Milk",
                "category": "Buffalo Milk",
                "unit_size": "500ml",
                "price": 44.0,
                "stock_qty": 11,
                "low_stock_threshold": 15,
                "expiry_date": _date_offset(1),
                "description": "Half-liter pack of velvety high-fat buffalo milk delivered chilled directly from our morning herd.",
                "image_url": "/images/buffalo-milk.jpg",
                "is_featured": False,
                "is_liter_product": True,
                "liter_equivalent": 0.5,
            },
            {
                "name": "Farmhouse Malai Curd",
                "category": "Curd",
                "unit_size": "500g",
                "price": 55.0,
                "stock_qty": 46,
                "low_stock_threshold": 12,
                "expiry_date": _date_offset(3),
                "description": "Slow-set probiotic curd cultured in clay pots with a rich malai layer and mild, fresh creaminess.",
                "image_url": "/images/curd.jpg",
                "is_featured": True,
                "is_liter_product": False,
                "liter_equivalent": 0.5,
            },
            {
                "name": "Family Bucket Curd",
                "category": "Curd",
                "unit_size": "1kg",
                "price": 102.0,
                "stock_qty": 10,
                "low_stock_threshold": 12,
                "expiry_date": _date_offset(3),
                "description": "Thick, natural zero-preservative family curd pack ideal for raitas, lassi, and everyday meals.",
                "image_url": "/images/curd.jpg",
                "is_featured": False,
                "is_liter_product": False,
                "liter_equivalent": 1.0,
            },
            {
                "name": "Artisan Bilona Ghee",
                "category": "Ghee",
                "unit_size": "500ml",
                "price": 760.0,
                "stock_qty": 26,
                "low_stock_threshold": 8,
                "expiry_date": _date_offset(160),
                "description": "Traditional wood-churned cultured A2 cow ghee slow-simmered for rich nutty aroma and golden granular texture.",
                "image_url": "/images/ghee.jpg",
                "is_featured": True,
                "is_liter_product": True,
                "liter_equivalent": 0.5,
            },
            {
                "name": "Cultured Table Butter",
                "category": "Butter",
                "unit_size": "500g",
                "price": 295.0,
                "stock_qty": 9,
                "low_stock_threshold": 10,
                "expiry_date": _date_offset(14),
                "description": "Hand-churned unsalted farmhouse butter made from fresh cultured cream. Soft, fragrant, and additive-free.",
                "image_url": "/images/butter.jpg",
                "is_featured": True,
                "is_liter_product": False,
                "liter_equivalent": 0.0,
            },
            {
                "name": "Soft Malai Paneer",
                "category": "Paneer",
                "unit_size": "500g",
                "price": 240.0,
                "stock_qty": 32,
                "low_stock_threshold": 10,
                "expiry_date": _date_offset(4),
                "description": "Ultra-soft cottage cheese freshly coagulated with natural lemon whey every morning — melts gently in curries.",
                "image_url": "/images/paneer.jpg",
                "is_featured": True,
                "is_liter_product": False,
                "liter_equivalent": 0.0,
            },
            {
                "name": "Spiced Chaas Buttermilk",
                "category": "Buttermilk",
                "unit_size": "500ml",
                "price": 32.0,
                "stock_qty": 0,
                "low_stock_threshold": 15,
                "expiry_date": _date_offset(1),
                "description": "Cooling churned buttermilk lightly infused with roasted cumin, fresh ginger, and mint leaves.",
                "image_url": "/images/buttermilk.jpg",
                "is_featured": True,
                "is_liter_product": True,
                "liter_equivalent": 0.5,
            },
        ]

        for p in sample_products:
            p["status"] = compute_stock_status(p["stock_qty"], p["low_stock_threshold"])
            p["updated_at"] = _iso_offset(0, 6, 0)
            p["created_at"] = _iso_offset(-35, 6, 0)
        products_col.insert_many(sample_products)

    all_products = list(products_col.find({}))
    by_key = {(p["name"], p["unit_size"]): p for p in all_products}

    def _item(name: str, unit: str, qty: int) -> dict:
        prod = by_key[(name, unit)]
        line_total = round(prod["price"] * qty, 2)
        return {
            "product_id": str(prod["_id"]),
            "name": prod["name"],
            "category": prod["category"],
            "unit_size": prod["unit_size"],
            "unit_price": prod["price"],
            "qty": qty,
            "line_total": line_total,
            "liter_equivalent": prod.get("liter_equivalent", 0.0),
        }

    # 4. Orders across statuses & past 7 days for rich Analytics and Fulfillment Queue
    if orders_col.count_documents({}) == 0 and customer1 and customer2 and customer3:
        seed_orders = [
            {
                "order_number": "PM-2026-1001",
                "customer_id": str(customer1["_id"]),
                "customer_name": customer1["name"],
                "customer_phone": customer1["phone"],
                "delivery_address": customer1["address"],
                "items": [_item("Fresh A2 Cow Milk", "1L", 2), _item("Farmhouse Malai Curd", "500g", 1)],
                "order_type": "subscription",
                "delivery_slot": "Morning",
                "subtotal": 199.0,
                "discount_amount": 19.9,
                "total_amount": 179.1,
                "payment_method": "Monthly Bill",
                "payment_status": "Paid",
                "status": "Delivered",
                "notes": "Leave in the insulated porch bag.",
                "created_at": _iso_offset(-6, 6, 15),
                "updated_at": _iso_offset(-6, 7, 10),
            },
            {
                "order_number": "PM-2026-1002",
                "customer_id": str(customer2["_id"]),
                "customer_name": customer2["name"],
                "customer_phone": customer2["phone"],
                "delivery_address": customer2["address"],
                "items": [_item("Rich Buffalo Milk", "1L", 2), _item("Artisan Bilona Ghee", "500ml", 1)],
                "order_type": "one_time",
                "delivery_slot": "Evening",
                "subtotal": 928.0,
                "discount_amount": 0.0,
                "total_amount": 928.0,
                "payment_method": "UPI / Online",
                "payment_status": "Paid",
                "status": "Delivered",
                "notes": "Ring doorbell once.",
                "created_at": _iso_offset(-5, 16, 40),
                "updated_at": _iso_offset(-5, 18, 25),
            },
            {
                "order_number": "PM-2026-1003",
                "customer_id": str(customer3["_id"]),
                "customer_name": customer3["name"],
                "customer_phone": customer3["phone"],
                "delivery_address": customer3["address"],
                "items": [_item("Fresh A2 Cow Milk", "1L", 3), _item("Soft Malai Paneer", "500g", 1)],
                "order_type": "one_time",
                "delivery_slot": "Morning",
                "subtotal": 456.0,
                "discount_amount": 0.0,
                "total_amount": 456.0,
                "payment_method": "Monthly Bill",
                "payment_status": "Unpaid",
                "status": "Delivered",
                "notes": "",
                "created_at": _iso_offset(-4, 6, 30),
                "updated_at": _iso_offset(-4, 7, 45),
            },
            {
                "order_number": "PM-2026-1004",
                "customer_id": str(customer1["_id"]),
                "customer_name": customer1["name"],
                "customer_phone": customer1["phone"],
                "delivery_address": customer1["address"],
                "items": [_item("Rich Buffalo Milk", "1L", 1), _item("Cultured Table Butter", "500g", 1)],
                "order_type": "one_time",
                "delivery_slot": "Morning",
                "subtotal": 379.0,
                "discount_amount": 0.0,
                "total_amount": 379.0,
                "payment_method": "Monthly Bill",
                "payment_status": "Unpaid",
                "status": "Delivered",
                "notes": "",
                "created_at": _iso_offset(-3, 7, 5),
                "updated_at": _iso_offset(-3, 8, 15),
            },
            {
                "order_number": "PM-2026-1005",
                "customer_id": str(customer2["_id"]),
                "customer_name": customer2["name"],
                "customer_phone": customer2["phone"],
                "delivery_address": customer2["address"],
                "items": [_item("Fresh A2 Cow Milk", "1L", 4), _item("Family Bucket Curd", "1kg", 1)],
                "order_type": "one_time",
                "delivery_slot": "Evening",
                "subtotal": 390.0,
                "discount_amount": 0.0,
                "total_amount": 390.0,
                "payment_method": "Cash on Delivery",
                "payment_status": "Unpaid",
                "status": "Delivered",
                "notes": "Call if gate is locked.",
                "created_at": _iso_offset(-2, 16, 15),
                "updated_at": _iso_offset(-2, 18, 0),
            },
            {
                "order_number": "PM-2026-1006",
                "customer_id": str(customer3["_id"]),
                "customer_name": customer3["name"],
                "customer_phone": customer3["phone"],
                "delivery_address": customer3["address"],
                "items": [_item("Fresh A2 Cow Milk", "1L", 2), _item("Farmhouse Malai Curd", "500g", 2)],
                "order_type": "subscription",
                "delivery_slot": "Morning",
                "subtotal": 254.0,
                "discount_amount": 25.4,
                "total_amount": 228.6,
                "payment_method": "Wallet",
                "payment_status": "Paid",
                "status": "Out for Delivery",
                "notes": "",
                "created_at": _iso_offset(-1, 6, 10),
                "updated_at": _iso_offset(0, 6, 20),
            },
            {
                "order_number": "PM-2026-1007",
                "customer_id": str(customer1["_id"]),
                "customer_name": customer1["name"],
                "customer_phone": customer1["phone"],
                "delivery_address": customer1["address"],
                "items": [_item("Fresh A2 Cow Milk", "1L", 2), _item("Soft Malai Paneer", "500g", 1)],
                "order_type": "one_time",
                "delivery_slot": "Morning",
                "subtotal": 384.0,
                "discount_amount": 0.0,
                "total_amount": 384.0,
                "payment_method": "Monthly Bill",
                "payment_status": "Unpaid",
                "status": "Packed",
                "notes": "Need fresh batch paneer.",
                "created_at": _iso_offset(0, 5, 30),
                "updated_at": _iso_offset(0, 6, 0),
            },
            {
                "order_number": "PM-2026-1008",
                "customer_id": str(customer2["_id"]),
                "customer_name": customer2["name"],
                "customer_phone": customer2["phone"],
                "delivery_address": customer2["address"],
                "items": [_item("Rich Buffalo Milk", "1L", 2), _item("Farmhouse Malai Curd", "500g", 1)],
                "order_type": "one_time",
                "delivery_slot": "Evening",
                "subtotal": 223.0,
                "discount_amount": 0.0,
                "total_amount": 223.0,
                "payment_method": "Monthly Bill",
                "payment_status": "Unpaid",
                "status": "Pending",
                "notes": "Evening slot after 5:30 PM.",
                "created_at": _iso_offset(0, 8, 10),
                "updated_at": _iso_offset(0, 8, 10),
            },
        ]
        orders_col.insert_many(seed_orders)

    # 5. Subscriptions
    if subscriptions_col.count_documents({}) == 0 and customer1 and customer3:
        cow_1l = by_key[("Fresh A2 Cow Milk", "1L")]
        buff_1l = by_key[("Rich Buffalo Milk", "1L")]
        curd_500 = by_key[("Farmhouse Malai Curd", "500g")]
        subscriptions_col.insert_many(
            [
                {
                    "customer_id": str(customer1["_id"]),
                    "customer_name": customer1["name"],
                    "product_id": str(cow_1l["_id"]),
                    "product_name": cow_1l["name"],
                    "unit_size": cow_1l["unit_size"],
                    "unit_price": cow_1l["price"],
                    "qty": 2,
                    "frequency": "Daily",
                    "delivery_slot": "Morning",
                    "plan_id": str(plan_daily["_id"]) if plan_daily else None,
                    "plan_name": plan_daily["name"] if plan_daily else "Daily Plan",
                    "discount_percent": 10.0,
                    "status": "active",
                    "start_date": _date_offset(-20),
                    "created_at": _iso_offset(-20, 9, 0),
                },
                {
                    "customer_id": str(customer1["_id"]),
                    "customer_name": customer1["name"],
                    "product_id": str(curd_500["_id"]),
                    "product_name": curd_500["name"],
                    "unit_size": curd_500["unit_size"],
                    "unit_price": curd_500["price"],
                    "qty": 1,
                    "frequency": "Alternate-Day",
                    "delivery_slot": "Morning",
                    "plan_id": str(plan_alt["_id"]) if plan_alt else None,
                    "plan_name": plan_alt["name"] if plan_alt else "Alternate-Day Plan",
                    "discount_percent": 7.0,
                    "status": "paused",
                    "start_date": _date_offset(-14),
                    "created_at": _iso_offset(-14, 11, 20),
                },
                {
                    "customer_id": str(customer3["_id"]),
                    "customer_name": customer3["name"],
                    "product_id": str(buff_1l["_id"]),
                    "product_name": buff_1l["name"],
                    "unit_size": buff_1l["unit_size"],
                    "unit_price": buff_1l["price"],
                    "qty": 1,
                    "frequency": "Daily",
                    "delivery_slot": "Morning",
                    "plan_id": str(plan_daily["_id"]) if plan_daily else None,
                    "plan_name": plan_daily["name"] if plan_daily else "Daily Plan",
                    "discount_percent": 10.0,
                    "status": "active",
                    "start_date": _date_offset(-12),
                    "created_at": _iso_offset(-12, 8, 30),
                },
            ]
        )

    # 6. Milk Collection & Production Logs (past 7 days)
    if milk_logs_col.count_documents({}) == 0 and storekeeper:
        logs = []
        pattern = [
            (225, 160),
            (238, 172),
            (242, 168),
            (230, 175),
            (250, 180),
            (248, 176),
            (262, 188),
        ]
        for idx, (m_liters, e_liters) in enumerate(pattern):
            d = _date_offset(idx - 6)
            logs.append(
                {
                    "date": d,
                    "session": "Morning",
                    "raw_milk_liters": float(m_liters),
                    "fat_percent": 4.5,
                    "byproducts_made": {
                        "curd_kg": round(m_liters * 0.12, 1),
                        "paneer_kg": round(m_liters * 0.04, 1),
                        "ghee_l": round(m_liters * 0.015, 1),
                        "butter_kg": round(m_liters * 0.02, 1),
                        "buttermilk_l": round(m_liters * 0.08, 1),
                    },
                    "notes": "Morning pasture herd collection passed lactometer check.",
                    "logged_by": storekeeper["name"],
                    "logged_by_id": str(storekeeper["_id"]),
                    "created_at": _iso_offset(idx - 6, 7, 0),
                }
            )
            logs.append(
                {
                    "date": d,
                    "session": "Evening",
                    "raw_milk_liters": float(e_liters),
                    "fat_percent": 4.7,
                    "byproducts_made": {
                        "curd_kg": round(e_liters * 0.10, 1),
                        "paneer_kg": round(e_liters * 0.03, 1),
                        "ghee_l": round(e_liters * 0.01, 1),
                        "butter_kg": round(e_liters * 0.015, 1),
                        "buttermilk_l": round(e_liters * 0.05, 1),
                    },
                    "notes": "Evening milking chilled at 3.8°C.",
                    "logged_by": storekeeper["name"],
                    "logged_by_id": str(storekeeper["_id"]),
                    "created_at": _iso_offset(idx - 6, 18, 0),
                }
            )
        milk_logs_col.insert_many(logs)

    # 7. Wastage / Spoilage Logs
    if wastage_logs_col.count_documents({}) == 0 and storekeeper:
        curd_500 = by_key[("Farmhouse Malai Curd", "500g")]
        chaas = by_key[("Spiced Chaas Buttermilk", "500ml")]
        buff_500 = by_key[("Rich Buffalo Milk", "500ml")]
        wastage_logs_col.insert_many(
            [
                {
                    "product_id": str(chaas["_id"]),
                    "product_name": chaas["name"],
                    "unit_size": chaas["unit_size"],
                    "qty": 4,
                    "reason": "Expired",
                    "date": _date_offset(-2),
                    "notes": "Batch reached end of shelf life overnight.",
                    "logged_by": storekeeper["name"],
                    "logged_by_id": str(storekeeper["_id"]),
                    "created_at": _iso_offset(-2, 9, 0),
                },
                {
                    "product_id": str(buff_500["_id"]),
                    "product_name": buff_500["name"],
                    "unit_size": buff_500["unit_size"],
                    "qty": 2,
                    "reason": "Damaged Packaging",
                    "date": _date_offset(-1),
                    "notes": "Glass bottle cap seal cracked during crate transfer.",
                    "logged_by": storekeeper["name"],
                    "logged_by_id": str(storekeeper["_id"]),
                    "created_at": _iso_offset(-1, 6, 45),
                },
                {
                    "product_id": str(curd_500["_id"]),
                    "product_name": curd_500["name"],
                    "unit_size": curd_500["unit_size"],
                    "qty": 3,
                    "reason": "Quality Hold",
                    "date": _date_offset(0),
                    "notes": "Mild acidity check failed routine tasting.",
                    "logged_by": storekeeper["name"],
                    "logged_by_id": str(storekeeper["_id"]),
                    "created_at": _iso_offset(0, 7, 15),
                },
            ]
        )

    # 8. Activity Logs
    if activity_logs_col.count_documents({}) == 0 and admin and storekeeper:
        activity_logs_col.insert_many(
            [
                {
                    "actor_id": str(storekeeper["_id"]),
                    "actor_name": storekeeper["name"],
                    "actor_role": "storekeeper",
                    "action": "Logged Morning Milk",
                    "details": "Recorded 262 L raw milk collection and daily byproduct conversion.",
                    "category": "milk_log",
                    "created_at": _iso_offset(0, 7, 5),
                },
                {
                    "actor_id": str(storekeeper["_id"]),
                    "actor_name": storekeeper["name"],
                    "actor_role": "storekeeper",
                    "action": "Packed Order",
                    "details": "Order PM-2026-1007 marked Packed for Morning slot.",
                    "category": "order",
                    "created_at": _iso_offset(0, 6, 15),
                },
                {
                    "actor_id": str(storekeeper["_id"]),
                    "actor_name": storekeeper["name"],
                    "actor_role": "storekeeper",
                    "action": "Recorded Wastage",
                    "details": "Logged 3 units of Farmhouse Malai Curd (Quality Hold).",
                    "category": "wastage",
                    "created_at": _iso_offset(0, 7, 15),
                },
                {
                    "actor_id": str(admin["_id"]),
                    "actor_name": admin["name"],
                    "actor_role": "admin",
                    "action": "System Seeded",
                    "details": "Initialized PureMeadow Dairy demo accounts, catalog, and analytics.",
                    "category": "system",
                    "created_at": _iso_offset(-1, 10, 0),
                },
            ]
        )
