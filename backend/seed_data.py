"""
KiranaAI Demo Data Seeder
Run this script to populate the database with realistic demo data.

Usage:
    python seed_data.py

This will create:
- 1 demo user account
- 3 suppliers
- 15 products (across 5 categories)
- 60 days of sales history
- Inventory records
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta, date
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from motor.motor_asyncio import AsyncIOMotorClient
import bcrypt
from bson import ObjectId

MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "kiranaai"


def hash_password(password: str) -> str:
    """Hash password using bcrypt directly."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# ── Demo Data ────────────────────────────────────────────────────────────────

DEMO_USER = {
    "name": "Ramesh Kumar",
    "phone": "+919876543210",
    "email": "demo@kiranaai.com",
    "password": "demo123",
    "store_name": "Ramesh General Store",
}

SUPPLIERS = [
    {
        "name": "Gujarat Dairy Co-op",
        "contact_name": "Suresh Patel",
        "phone": "+919988776655",
        "email": "suresh@gujaratdairy.com",
        "address": "Anand, Gujarat",
        "lead_time_days": 1,
    },
    {
        "name": "National Foods Distributor",
        "contact_name": "Arun Sharma",
        "phone": "+919911223344",
        "email": "arun@nationalfoods.com",
        "address": "Delhi, India",
        "lead_time_days": 3,
    },
    {
        "name": "Local FMCG Wholesaler",
        "contact_name": "Priya Mehta",
        "phone": "+919977665544",
        "email": "priya@localfmcg.com",
        "address": "Mumbai, Maharashtra",
        "lead_time_days": 2,
    },
]

PRODUCTS = [
    # Dairy
    {"name": "Amul Milk 500ml", "category": "Dairy", "sku": "AMUL-MILK-500", "unit": "Packet", "purchase_price": 24, "selling_price": 28, "reorder_threshold": 20, "supplier_idx": 0, "base_daily_sales": 8, "initial_stock": 15},
    {"name": "Amul Butter 100g", "category": "Dairy", "sku": "AMUL-BUTT-100", "unit": "Piece", "purchase_price": 52, "selling_price": 58, "reorder_threshold": 15, "supplier_idx": 0, "base_daily_sales": 4, "initial_stock": 30},
    {"name": "Curd 200g", "category": "Dairy", "sku": "CURD-200", "unit": "Cup", "purchase_price": 18, "selling_price": 22, "reorder_threshold": 20, "supplier_idx": 0, "base_daily_sales": 6, "initial_stock": 5},
    # Snacks
    {"name": "Lays Classic 26g", "category": "Snacks", "sku": "LAYS-CLS-26", "unit": "Pack", "purchase_price": 15, "selling_price": 20, "reorder_threshold": 50, "supplier_idx": 2, "base_daily_sales": 15, "initial_stock": 80},
    {"name": "Kurkure 90g", "category": "Snacks", "sku": "KURKURE-90", "unit": "Pack", "purchase_price": 28, "selling_price": 35, "reorder_threshold": 30, "supplier_idx": 2, "base_daily_sales": 10, "initial_stock": 0},
    {"name": "Biscuit Parle-G 250g", "category": "Snacks", "sku": "PARLEG-250", "unit": "Pack", "purchase_price": 15, "selling_price": 18, "reorder_threshold": 40, "supplier_idx": 1, "base_daily_sales": 20, "initial_stock": 12},
    # Beverages
    {"name": "Maaza 250ml", "category": "Beverages", "sku": "MAAZA-250", "unit": "Bottle", "purchase_price": 18, "selling_price": 25, "reorder_threshold": 24, "supplier_idx": 2, "base_daily_sales": 12, "initial_stock": 6},
    {"name": "Sprite 500ml", "category": "Beverages", "sku": "SPRITE-500", "unit": "Bottle", "purchase_price": 30, "selling_price": 40, "reorder_threshold": 12, "supplier_idx": 2, "base_daily_sales": 7, "initial_stock": 24},
    {"name": "Red Bull 250ml", "category": "Beverages", "sku": "REDBULL-250", "unit": "Can", "purchase_price": 95, "selling_price": 115, "reorder_threshold": 10, "supplier_idx": 2, "base_daily_sales": 3, "initial_stock": 18},
    # Staples
    {"name": "Aashirvaad Atta 5kg", "category": "Staples", "sku": "AASHIRV-5KG", "unit": "Bag", "purchase_price": 220, "selling_price": 260, "reorder_threshold": 5, "supplier_idx": 1, "base_daily_sales": 2, "initial_stock": 3},
    {"name": "Toor Dal 1kg", "category": "Staples", "sku": "TOOR-DAL-1KG", "unit": "Packet", "purchase_price": 120, "selling_price": 145, "reorder_threshold": 10, "supplier_idx": 1, "base_daily_sales": 3, "initial_stock": 25},
    {"name": "Fortune Rice 5kg", "category": "Staples", "sku": "FORT-RICE-5KG", "unit": "Bag", "purchase_price": 260, "selling_price": 300, "reorder_threshold": 5, "supplier_idx": 1, "base_daily_sales": 2, "initial_stock": 8},
    # Personal Care
    {"name": "Colgate 200g", "category": "Personal Care", "sku": "COLG-200", "unit": "Tube", "purchase_price": 90, "selling_price": 105, "reorder_threshold": 10, "supplier_idx": 1, "base_daily_sales": 3, "initial_stock": 20},
    {"name": "Dove Soap 100g", "category": "Personal Care", "sku": "DOVE-SOAP-100", "unit": "Bar", "purchase_price": 38, "selling_price": 48, "reorder_threshold": 15, "supplier_idx": 1, "base_daily_sales": 4, "initial_stock": 0},
    {"name": "Dettol Handwash 200ml", "category": "Personal Care", "sku": "DETT-WASH-200", "unit": "Bottle", "purchase_price": 78, "selling_price": 95, "reorder_threshold": 8, "supplier_idx": 1, "base_daily_sales": 2, "initial_stock": 12},
]


async def seed():
    print("[KiranaAI] Starting data seeding...")
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]

    # Drop existing data for clean seed
    await db.users.drop()
    await db.suppliers.drop()
    await db.products.drop()
    await db.inventory.drop()
    await db.sales.drop()
    await db.forecasts.drop()
    await db.purchase_orders.drop()
    print("[OK] Cleared existing data")

    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.users.create_index("phone", unique=True)
    await db.products.create_index([("user_id", 1), ("sku", 1)], unique=True)
    await db.sales.create_index([("product_id", 1), ("date", 1)], unique=True)
    await db.purchase_orders.create_index("po_number", unique=True)

    # Create user
    user_doc = {
        **DEMO_USER,
        "password_hash": hash_password(DEMO_USER["password"]),
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    del user_doc["password"]
    user_result = await db.users.insert_one(user_doc)
    user_id = user_result.inserted_id
    print("[OK] Created user: " + DEMO_USER['email'] + " / " + DEMO_USER['password'])

    # Create suppliers
    supplier_ids = []
    for supplier in SUPPLIERS:
        s_doc = {
            **supplier,
            "user_id": user_id,
            "is_active": True,
            "products_supplied": [],
            "created_at": datetime.utcnow(),
        }
        result = await db.suppliers.insert_one(s_doc)
        supplier_ids.append(result.inserted_id)
    print("[OK] Created " + str(len(supplier_ids)) + " suppliers")

    # Create products and inventory
    product_ids = []
    for product_data in PRODUCTS:
        supplier_idx = product_data.pop("supplier_idx")
        initial_stock = product_data.pop("initial_stock")
        base_daily = product_data.pop("base_daily_sales")

        p_doc = {
            **product_data,
            "user_id": user_id,
            "supplier_id": supplier_ids[supplier_idx],
            "is_active": True,
            "created_at": datetime.utcnow() - timedelta(days=90),
        }
        p_result = await db.products.insert_one(p_doc)
        product_id = p_result.inserted_id
        product_ids.append((product_id, base_daily))

        # Initial inventory
        await db.inventory.insert_one({
            "product_id": product_id,
            "user_id": user_id,
            "current_stock": initial_stock,
            "last_updated": datetime.utcnow(),
            "stock_history": [{
                "date": (datetime.utcnow() - timedelta(days=90)).strftime("%Y-%m-%d"),
                "stock": initial_stock,
                "change": initial_stock,
                "reason": "initial",
            }],
        })
        product_data["supplier_idx"] = supplier_idx
        product_data["initial_stock"] = initial_stock
        product_data["base_daily_sales"] = base_daily

    print("[OK] Created " + str(len(product_ids)) + " products with inventory")

    # Generate 60 days of sales history
    sales_docs = []
    today = date.today()
    for days_ago in range(60, 0, -1):
        sale_date = (today - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        day_of_week = (today - timedelta(days=days_ago)).weekday()
        weekend_boost = 1.3 if day_of_week >= 5 else 1.0

        for product_id, base_daily in product_ids:
            # Random variation ±40% + weekend boost
            variation = random.uniform(0.6, 1.4) * weekend_boost
            qty = max(0, round(base_daily * variation))
            if qty == 0:
                continue

            # Get product for price
            product = await db.products.find_one({"_id": product_id})
            revenue = qty * product["selling_price"]

            sales_docs.append({
                "product_id": product_id,
                "user_id": user_id,
                "date": sale_date,
                "quantity_sold": qty,
                "revenue": revenue,
                "recorded_at": datetime.utcnow() - timedelta(days=days_ago),
            })

    if sales_docs:
        await db.sales.insert_many(sales_docs)
    print("[OK] Created " + str(len(sales_docs)) + " sales records (60 days)")

    # Create a couple of demo purchase orders
    pos = [
        {
            "po_number": "PO-2024-0001",
            "user_id": user_id,
            "product_id": product_ids[0][0],
            "supplier_id": supplier_ids[0],
            "quantity_ordered": 50,
            "status": "Delivered",
            "created_at": datetime.utcnow() - timedelta(days=5),
            "confirmed_at": datetime.utcnow() - timedelta(days=5),
            "delivered_at": datetime.utcnow() - timedelta(days=3),
            "owner_reply": "YES",
            "notes": "Demo order",
            "owner_phone": DEMO_USER["phone"],
        },
        {
            "po_number": "PO-2024-0002",
            "user_id": user_id,
            "product_id": product_ids[4][0],
            "supplier_id": supplier_ids[2],
            "quantity_ordered": 30,
            "status": "Pending",
            "created_at": datetime.utcnow() - timedelta(hours=2),
            "confirmed_at": None,
            "delivered_at": None,
            "owner_reply": None,
            "notes": "Auto-generated from low-stock alert",
            "owner_phone": DEMO_USER["phone"],
        },
    ]
    await db.purchase_orders.insert_many(pos)
    print("[OK] Created 2 demo purchase orders")

    print("\n" + "="*50)
    print("[DONE] KiranaAI demo data seeded!")
    print("="*50)
    print("Login Email : " + DEMO_USER['email'])
    print("Password    : " + DEMO_USER['password'])
    print("Store       : " + DEMO_USER['store_name'])
    print("="*50)
    print("Start backend: uvicorn app.main:app --reload")
    print("API docs     : http://localhost:8000/docs")
    print("="*50)

    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
