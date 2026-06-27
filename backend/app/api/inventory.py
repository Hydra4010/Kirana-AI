from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
from bson import ObjectId
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.schemas import InventoryUpdate

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def get_stock_status(current_stock: int, reorder_threshold: int) -> str:
    if current_stock == 0:
        return "out_of_stock"
    elif current_stock <= reorder_threshold:
        return "low"
    return "in_stock"


@router.get("")
async def get_inventory(user=Depends(get_current_user)):
    db = await get_db()
    products = await db.products.find(
        {"user_id": user["_id"], "is_active": True}
    ).to_list(1000)

    items = []
    in_stock = low = out_of_stock = 0

    for product in products:
        inv = await db.inventory.find_one({"product_id": product["_id"]})
        current_stock = inv["current_stock"] if inv else 0
        last_updated = inv["last_updated"] if inv else product["created_at"]
        status = get_stock_status(current_stock, product["reorder_threshold"])

        if status == "in_stock":
            in_stock += 1
        elif status == "low":
            low += 1
        else:
            out_of_stock += 1

        items.append({
            "product_id": str(product["_id"]),
            "product_name": product["name"],
            "category": product["category"],
            "sku": product["sku"],
            "unit": product["unit"],
            "current_stock": current_stock,
            "reorder_threshold": product["reorder_threshold"],
            "status": status,
            "last_updated": last_updated,
        })

    return {
        "summary": {
            "total_products": len(items),
            "in_stock": in_stock,
            "low_stock": low,
            "out_of_stock": out_of_stock,
        },
        "items": sorted(items, key=lambda x: x["status"] != "out_of_stock"),
    }


@router.patch("/{product_id}")
async def update_stock(
    product_id: str, data: InventoryUpdate, user=Depends(get_current_user)
):
    db = await get_db()
    product = await db.products.find_one(
        {"_id": ObjectId(product_id), "user_id": user["_id"]}
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    inv = await db.inventory.find_one({"product_id": ObjectId(product_id)})
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory record not found")

    previous_stock = inv["current_stock"]
    change = data.new_stock - previous_stock

    await db.inventory.update_one(
        {"product_id": ObjectId(product_id)},
        {
            "$set": {
                "current_stock": data.new_stock,
                "last_updated": datetime.utcnow(),
            },
            "$push": {
                "stock_history": {
                    "date": datetime.utcnow().strftime("%Y-%m-%d"),
                    "stock": data.new_stock,
                    "change": change,
                    "reason": data.reason,
                }
            },
        },
    )

    return {
        "message": "Stock updated",
        "previous_stock": previous_stock,
        "new_stock": data.new_stock,
    }


@router.get("/{product_id}/history")
async def get_stock_history(product_id: str, user=Depends(get_current_user)):
    db = await get_db()
    product = await db.products.find_one(
        {"_id": ObjectId(product_id), "user_id": user["_id"]}
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    inv = await db.inventory.find_one({"product_id": ObjectId(product_id)})
    history = inv.get("stock_history", []) if inv else []
    return {
        "product_name": product["name"],
        "current_stock": inv["current_stock"] if inv else 0,
        "history": list(reversed(history[-30:])),  # Last 30 entries, newest first
    }
