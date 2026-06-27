from fastapi import APIRouter, HTTPException, status, Depends, Query
from datetime import datetime
from bson import ObjectId
from typing import List, Optional
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.schemas import ProductCreate, ProductUpdate

router = APIRouter(prefix="/products", tags=["Products"])


def get_stock_status(current_stock: int, reorder_threshold: int) -> str:
    if current_stock == 0:
        return "out_of_stock"
    elif current_stock <= reorder_threshold:
        return "low"
    return "in_stock"


async def enrich_product(db, product: dict) -> dict:
    product["id"] = str(product.pop("_id"))
    product["user_id"] = str(product.get("user_id", ""))
    supplier_id = product.get("supplier_id")
    product["supplier_name"] = None
    if supplier_id:
        supplier = await db.suppliers.find_one({"_id": ObjectId(str(supplier_id))})
        if supplier:
            product["supplier_name"] = supplier["name"]
        product["supplier_id"] = str(supplier_id)

    # Get stock level
    inv = await db.inventory.find_one({"product_id": ObjectId(product["id"])})
    current_stock = inv["current_stock"] if inv else 0
    product["current_stock"] = current_stock
    product["stock_status"] = get_stock_status(current_stock, product["reorder_threshold"])
    return product


@router.post("", status_code=201)
async def create_product(data: ProductCreate, user=Depends(get_current_user)):
    db = await get_db()

    # Check SKU uniqueness for this user
    existing = await db.products.find_one(
        {"user_id": user["_id"], "sku": data.sku}
    )
    if existing:
        raise HTTPException(status_code=400, detail="SKU already exists")

    supplier_oid = ObjectId(data.supplier_id) if data.supplier_id else None

    product_doc = {
        "user_id": user["_id"],
        "name": data.name,
        "category": data.category,
        "sku": data.sku,
        "unit": data.unit,
        "purchase_price": data.purchase_price,
        "selling_price": data.selling_price,
        "reorder_threshold": data.reorder_threshold,
        "supplier_id": supplier_oid,
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    result = await db.products.insert_one(product_doc)
    product_id = result.inserted_id

    # Create initial inventory record
    await db.inventory.insert_one({
        "product_id": product_id,
        "user_id": user["_id"],
        "current_stock": data.initial_stock,
        "last_updated": datetime.utcnow(),
        "stock_history": [
            {
                "date": datetime.utcnow().strftime("%Y-%m-%d"),
                "stock": data.initial_stock,
                "change": data.initial_stock,
                "reason": "initial",
            }
        ],
    })

    return {"message": "Product added successfully", "product_id": str(product_id)}


@router.get("")
async def list_products(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    user=Depends(get_current_user),
):
    db = await get_db()
    query = {"user_id": user["_id"], "is_active": True}
    if category:
        query["category"] = category
    if search:
        query["name"] = {"$regex": search, "$options": "i"}

    products = await db.products.find(query).sort("name", 1).to_list(1000)
    enriched = []
    for p in products:
        enriched.append(await enrich_product(db, p))

    return {"total": len(enriched), "products": enriched}


@router.get("/categories")
async def get_categories(user=Depends(get_current_user)):
    db = await get_db()
    categories = await db.products.distinct("category", {"user_id": user["_id"], "is_active": True})
    return {"categories": sorted(categories)}


@router.get("/{product_id}")
async def get_product(product_id: str, user=Depends(get_current_user)):
    db = await get_db()
    product = await db.products.find_one(
        {"_id": ObjectId(product_id), "user_id": user["_id"]}
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return await enrich_product(db, product)


@router.put("/{product_id}")
async def update_product(
    product_id: str, data: ProductUpdate, user=Depends(get_current_user)
):
    db = await get_db()
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    if "supplier_id" in update_data and update_data["supplier_id"]:
        update_data["supplier_id"] = ObjectId(update_data["supplier_id"])
    result = await db.products.update_one(
        {"_id": ObjectId(product_id), "user_id": user["_id"]},
        {"$set": update_data},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product updated"}


@router.delete("/{product_id}")
async def delete_product(product_id: str, user=Depends(get_current_user)):
    db = await get_db()
    await db.products.update_one(
        {"_id": ObjectId(product_id), "user_id": user["_id"]},
        {"$set": {"is_active": False}},
    )
    return {"message": "Product deactivated"}
