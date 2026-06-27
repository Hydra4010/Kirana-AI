from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any
from datetime import datetime
from bson import ObjectId


# ── Helpers ──────────────────────────────────────────────────────────────────

class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v, *args, **kwargs):
        if isinstance(v, ObjectId):
            return str(v)
        if isinstance(v, str) and ObjectId.is_valid(v):
            return v
        raise ValueError("Invalid ObjectId")

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema
        return core_schema.no_info_plain_validator_function(
            cls.validate,
            serialization=core_schema.to_string_ser_schema(),
        )


# ── Auth ─────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    name: str
    phone: str
    email: EmailStr
    password: str
    store_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    phone: str
    email: str
    store_name: str
    created_at: datetime

    class Config:
        populate_by_name = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int = 86400
    user: dict


# ── Supplier ──────────────────────────────────────────────────────────────────

class SupplierCreate(BaseModel):
    name: str
    contact_name: str
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: int = 2


class SupplierOut(BaseModel):
    id: str
    name: str
    contact_name: str
    phone: str
    email: Optional[str]
    address: Optional[str]
    lead_time_days: int
    created_at: datetime


# ── Product ───────────────────────────────────────────────────────────────────

class ProductCreate(BaseModel):
    name: str
    category: str
    sku: str
    unit: str
    purchase_price: float
    selling_price: float
    reorder_threshold: int = 20
    supplier_id: Optional[str] = None
    initial_stock: int = 0


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    unit: Optional[str] = None
    purchase_price: Optional[float] = None
    selling_price: Optional[float] = None
    reorder_threshold: Optional[int] = None
    supplier_id: Optional[str] = None
    is_active: Optional[bool] = None


class ProductOut(BaseModel):
    id: str
    name: str
    category: str
    sku: str
    unit: str
    purchase_price: float
    selling_price: float
    reorder_threshold: int
    supplier_id: Optional[str]
    supplier_name: Optional[str] = None
    is_active: bool
    current_stock: int = 0
    stock_status: str = "unknown"
    created_at: datetime


# ── Inventory ─────────────────────────────────────────────────────────────────

class InventoryUpdate(BaseModel):
    new_stock: int
    reason: str = "manual"


class InventoryItemOut(BaseModel):
    product_id: str
    product_name: str
    category: str
    current_stock: int
    reorder_threshold: int
    status: str
    last_updated: datetime
    unit: str


class InventorySummaryOut(BaseModel):
    total_products: int
    in_stock: int
    low_stock: int
    out_of_stock: int
    items: List[InventoryItemOut]


# ── Sales ─────────────────────────────────────────────────────────────────────

class SaleItem(BaseModel):
    product_id: str
    quantity_sold: int


class SalesCreate(BaseModel):
    date: str  # YYYY-MM-DD
    sales: List[SaleItem]


class SaleOut(BaseModel):
    product_id: str
    product_name: str
    date: str
    quantity_sold: int
    revenue: float


# ── Forecast ──────────────────────────────────────────────────────────────────

class ForecastPoint(BaseModel):
    date: str
    predicted_qty: float


class ForecastOut(BaseModel):
    product_id: str
    product_name: str
    model_used: str
    current_stock: int
    total_7day_forecast: float
    recommended_reorder_qty: int
    alert_triggered: bool
    forecast: List[ForecastPoint]
    generated_at: datetime


# ── Purchase Orders ───────────────────────────────────────────────────────────

class PurchaseOrderCreate(BaseModel):
    product_id: str
    supplier_id: str
    quantity_ordered: int
    notes: Optional[str] = ""


class PurchaseOrderOut(BaseModel):
    id: str
    po_number: str
    product_id: str
    product_name: str
    supplier_id: str
    supplier_name: str
    quantity_ordered: int
    status: str
    created_at: datetime
    confirmed_at: Optional[datetime]
    delivered_at: Optional[datetime]
    notes: Optional[str]


# ── Dashboard ─────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_products: int
    low_stock_count: int
    out_of_stock_count: int
    pending_orders: int
    todays_sales_revenue: float
    total_sales_today: int
