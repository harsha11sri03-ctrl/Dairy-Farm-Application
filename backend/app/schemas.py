from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field


RoleType = Literal["admin", "storekeeper", "customer"]
UserStatusType = Literal["active", "inactive"]
DeliverySlotType = Literal["Morning", "Evening"]
OrderType = Literal["one_time", "subscription"]
OrderStatusType = Literal["Pending", "Packed", "Out for Delivery", "Delivered", "Cancelled"]
SubscriptionFreqType = Literal["Daily", "Alternate-Day", "Weekly"]
SubscriptionStatusType = Literal["active", "paused", "cancelled"]
SessionType = Literal["Morning", "Evening"]


# -------- Auth --------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=6, max_length=100)
    address: str = Field(min_length=5, max_length=300)
    delivery_slot: DeliverySlotType = "Morning"


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    address: Optional[str] = Field(default=None, min_length=5, max_length=300)
    delivery_slot: Optional[DeliverySlotType] = None


# -------- Users (Admin) --------
class CreateStorekeeperRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=6, max_length=100)
    address: str = Field(default="PureMeadow Farm HQ", max_length=300)


class UpdateUserRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    address: Optional[str] = Field(default=None, max_length=300)
    status: Optional[UserStatusType] = None


class UpdateUserStatusRequest(BaseModel):
    status: UserStatusType


# -------- Products --------
class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=60)
    unit_size: str = Field(min_length=1, max_length=30)
    price: float = Field(gt=0)
    stock_qty: float = Field(ge=0)
    low_stock_threshold: float = Field(default=15, ge=0)
    expiry_date: str = Field(min_length=8, max_length=30)
    description: str = Field(default="", max_length=500)
    image_url: str = Field(default="", max_length=500)
    is_featured: bool = False
    is_liter_product: bool = False
    liter_equivalent: float = Field(default=0.0, ge=0)


class ProductUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    category: Optional[str] = Field(default=None, min_length=2, max_length=60)
    unit_size: Optional[str] = Field(default=None, min_length=1, max_length=30)
    price: Optional[float] = Field(default=None, gt=0)
    stock_qty: Optional[float] = Field(default=None, ge=0)
    low_stock_threshold: Optional[float] = Field(default=None, ge=0)
    expiry_date: Optional[str] = Field(default=None, min_length=8, max_length=30)
    description: Optional[str] = Field(default=None, max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)
    is_featured: Optional[bool] = None
    is_liter_product: Optional[bool] = None
    liter_equivalent: Optional[float] = Field(default=None, ge=0)


class StockUpdateRequest(BaseModel):
    stock_qty: float = Field(ge=0)
    expiry_date: Optional[str] = None
    low_stock_threshold: Optional[float] = Field(default=None, ge=0)


# -------- Orders --------
class OrderItemInput(BaseModel):
    product_id: str
    qty: int = Field(gt=0, le=200)


class OrderCreateRequest(BaseModel):
    items: list[OrderItemInput] = Field(min_length=1)
    order_type: OrderType = "one_time"
    delivery_slot: DeliverySlotType = "Morning"
    delivery_address: Optional[str] = None
    payment_method: Literal["Wallet", "Cash on Delivery", "UPI / Online", "Monthly Bill"] = "Monthly Bill"
    payment_reference: Optional[str] = Field(default=None, max_length=100)
    notes: str = Field(default="", max_length=300)


class OrderPayRequest(BaseModel):
    payment_method: Literal["UPI / Online", "Wallet", "Cash on Delivery", "Monthly Bill"] = "UPI / Online"
    payment_reference: Optional[str] = Field(default=None, max_length=100)


class OrderStatusUpdateRequest(BaseModel):
    status: OrderStatusType


# -------- Subscriptions --------
class SubscriptionCreateRequest(BaseModel):
    product_id: str
    qty: int = Field(gt=0, le=50)
    frequency: SubscriptionFreqType = "Daily"
    delivery_slot: DeliverySlotType = "Morning"
    start_date: Optional[str] = None
    plan_id: Optional[str] = None


class SubscriptionUpdateRequest(BaseModel):
    qty: Optional[int] = Field(default=None, gt=0, le=50)
    frequency: Optional[SubscriptionFreqType] = None
    delivery_slot: Optional[DeliverySlotType] = None
    status: Optional[SubscriptionStatusType] = None


class SubscriptionToggleRequest(BaseModel):
    status: Literal["active", "paused"]


# -------- Subscription Plans --------
class PlanCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    frequency: SubscriptionFreqType
    description: str = Field(min_length=5, max_length=400)
    discount_percent: float = Field(ge=0, le=50)
    monthly_price_estimate: float = Field(gt=0)
    highlights: list[str] = Field(default_factory=list)
    badge: str = Field(default="", max_length=40)
    is_active: bool = True


class PlanUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    frequency: Optional[SubscriptionFreqType] = None
    description: Optional[str] = Field(default=None, min_length=5, max_length=400)
    discount_percent: Optional[float] = Field(default=None, ge=0, le=50)
    monthly_price_estimate: Optional[float] = Field(default=None, gt=0)
    highlights: Optional[list[str]] = None
    badge: Optional[str] = Field(default=None, max_length=40)
    is_active: Optional[bool] = None


# -------- Milk Collection & Production Logs --------
class ByproductsMade(BaseModel):
    curd_kg: float = Field(default=0, ge=0)
    paneer_kg: float = Field(default=0, ge=0)
    ghee_l: float = Field(default=0, ge=0)
    butter_kg: float = Field(default=0, ge=0)
    buttermilk_l: float = Field(default=0, ge=0)


class MilkLogCreateRequest(BaseModel):
    date: str = Field(min_length=8, max_length=20)
    session: SessionType
    raw_milk_liters: float = Field(gt=0)
    fat_percent: float = Field(default=4.2, ge=1.0, le=12.0)
    byproducts_made: ByproductsMade = Field(default_factory=ByproductsMade)
    notes: str = Field(default="", max_length=300)


class MilkLogUpdateRequest(BaseModel):
    date: Optional[str] = None
    session: Optional[SessionType] = None
    raw_milk_liters: Optional[float] = Field(default=None, gt=0)
    fat_percent: Optional[float] = Field(default=None, ge=1.0, le=12.0)
    byproducts_made: Optional[ByproductsMade] = None
    notes: Optional[str] = Field(default=None, max_length=300)


# -------- Wastage / Spoilage Logs --------
class WastageLogCreateRequest(BaseModel):
    product_id: str
    qty: float = Field(gt=0)
    reason: Literal["Expired", "Damaged Packaging", "Spillage", "Quality Hold", "Temperature Issue", "Other"]
    date: Optional[str] = None
    notes: str = Field(default="", max_length=300)
