from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    sanitize_user,
    verify_password,
)
from app.database import users_col
from app.schemas import LoginRequest, ProfileUpdateRequest, RegisterRequest
from app.utils import log_activity, to_object_id, utc_now_iso

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    user_doc = users_col.find_one({"email": email})
    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if user_doc.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Please contact the administrator.",
        )

    user = sanitize_user(user_doc)
    token = create_access_token(user["id"], user["email"], user["role"], user["name"])
    log_activity(user["id"], user["name"], user["role"], "User Login", f"{user['name']} signed in.", "auth")
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_customer(payload: RegisterRequest):
    email = payload.email.strip().lower()
    if users_col.find_one({"email": email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    new_user = {
        "name": payload.name.strip(),
        "email": email,
        "phone": payload.phone.strip(),
        "password_hash": hash_password(payload.password),
        "role": "customer",  # Public sign-up is strictly Customer only
        "address": payload.address.strip(),
        "delivery_slot": payload.delivery_slot,
        "status": "active",
        "wallet_balance": 0.0,
        "created_at": utc_now_iso(),
    }
    res = users_col.insert_one(new_user)
    new_user["_id"] = res.inserted_id
    user = sanitize_user(new_user)
    token = create_access_token(user["id"], user["email"], user["role"], user["name"])
    log_activity(
        user["id"],
        user["name"],
        user["role"],
        "Customer Registered",
        f"New customer {user['name']} ({user['email']}) signed up.",
        "auth",
    )
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    updates = {k: v.strip() if isinstance(v, str) else v for k, v in payload.model_dump(exclude_none=True).items()}
    if not updates:
        return current_user

    users_col.update_one(
        {"_id": to_object_id(current_user["id"], "user ID")},
        {"$set": updates},
    )
    updated_doc = users_col.find_one({"_id": to_object_id(current_user["id"], "user ID")})
    log_activity(
        current_user["id"],
        current_user["name"],
        current_user["role"],
        "Profile Updated",
        "Updated account contact or delivery details.",
        "auth",
    )
    return sanitize_user(updated_doc)
