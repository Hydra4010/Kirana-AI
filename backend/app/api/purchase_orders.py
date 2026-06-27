from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime
from bson import ObjectId
from typing import Optional
import random
import string
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.schemas import PurchaseOrderCreate

router = APIRouter(prefix="/purchase-orders", tags=["Purchase Orders"])


def generate_po_number() -> str:
    year = datetime.utcnow().year
    suffix = "".join(random.choices(string.digits, k=4))
    return f"PO-{year}-{suffix}"


async def enrich_po(db, po: dict) -> dict:
    po["id"] = str(po.pop("_id"))
    po["product_id"] = str(po.get("product_id", ""))
    po["supplier_id"] = str(po.get("supplier_id", ""))
    po["user_id"] = str(po.get("user_id", ""))

    product = await db.products.find_one({"_id": ObjectId(po["product_id"])})
    po["product_name"] = product["name"] if product else "Unknown"

    supplier = await db.suppliers.find_one({"_id": ObjectId(po["supplier_id"])})
    po["supplier_name"] = supplier["name"] if supplier else "Unknown"

    return po


@router.post("", status_code=201)
async def create_purchase_order(data: PurchaseOrderCreate, user=Depends(get_current_user)):
    db = await get_db()
    product = await db.products.find_one({"_id": ObjectId(data.product_id), "user_id": user["_id"]})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    supplier = await db.suppliers.find_one({"_id": ObjectId(data.supplier_id)})
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    po_number = generate_po_number()

    po_doc = {
        "po_number": po_number,
        "user_id": user["_id"],
        "product_id": ObjectId(data.product_id),
        "supplier_id": ObjectId(data.supplier_id),
        "quantity_ordered": data.quantity_ordered,
        "status": "Pending",
        "created_at": datetime.utcnow(),
        "confirmed_at": None,
        "delivered_at": None,
        "owner_reply": None,
        "notes": data.notes or "Manually created",
        "owner_phone": user["phone"],
    }
    result = await db.purchase_orders.insert_one(po_doc)
    return {
        "message": "Purchase order created",
        "po_number": po_number,
        "id": str(result.inserted_id),
        "status": "Pending",
    }


@router.get("")
async def list_purchase_orders(
    status: Optional[str] = Query(None),
    user=Depends(get_current_user),
):
    db = await get_db()
    query = {"user_id": user["_id"]}
    if status:
        query["status"] = status

    orders = await db.purchase_orders.find(query).sort("created_at", -1).to_list(500)
    enriched = [await enrich_po(db, po) for po in orders]
    return {"total": len(enriched), "orders": enriched}


@router.get("/{po_id}")
async def get_purchase_order(po_id: str, user=Depends(get_current_user)):
    db = await get_db()
    po = await db.purchase_orders.find_one(
        {"_id": ObjectId(po_id), "user_id": user["_id"]}
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return await enrich_po(db, po)


@router.patch("/{po_id}/confirm")
async def confirm_order(po_id: str, user=Depends(get_current_user)):
    db = await get_db()
    result = await db.purchase_orders.update_one(
        {"_id": ObjectId(po_id), "user_id": user["_id"], "status": "Pending"},
        {"$set": {"status": "Confirmed", "confirmed_at": datetime.utcnow(), "owner_reply": "YES"}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Order not found or not in Pending state")
    return {"message": "Order confirmed"}


@router.patch("/{po_id}/deliver")
async def mark_delivered(po_id: str, user=Depends(get_current_user)):
    db = await get_db()
    po = await db.purchase_orders.find_one(
        {"_id": ObjectId(po_id), "user_id": user["_id"]}
    )
    if not po:
        raise HTTPException(status_code=404, detail="Order not found")
    if po["status"] == "Delivered":
        raise HTTPException(status_code=400, detail="Order already delivered")

    # Update inventory
    inv = await db.inventory.find_one({"product_id": po["product_id"]})
    if inv:
        new_stock = inv["current_stock"] + po["quantity_ordered"]
        await db.inventory.update_one(
            {"product_id": po["product_id"]},
            {
                "$set": {"current_stock": new_stock, "last_updated": datetime.utcnow()},
                "$push": {
                    "stock_history": {
                        "date": datetime.utcnow().strftime("%Y-%m-%d"),
                        "stock": new_stock,
                        "change": po["quantity_ordered"],
                        "reason": "po_delivery",
                    }
                },
            },
        )

    await db.purchase_orders.update_one(
        {"_id": ObjectId(po_id)},
        {"$set": {"status": "Delivered", "delivered_at": datetime.utcnow()}},
    )
    return {
        "message": "Order marked as delivered",
        "inventory_updated": inv is not None,
        "new_stock": new_stock if inv else None,
    }


@router.patch("/{po_id}/reject")
async def reject_order(po_id: str, user=Depends(get_current_user)):
    db = await get_db()
    result = await db.purchase_orders.update_one(
        {"_id": ObjectId(po_id), "user_id": user["_id"], "status": "Pending"},
        {"$set": {"status": "Rejected", "owner_reply": "NO"}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Order not found or not in Pending state")
    return {"message": "Order rejected"}


@router.delete("/{po_id}")
async def delete_order(po_id: str, user=Depends(get_current_user)):
    db = await get_db()
    await db.purchase_orders.delete_one(
        {"_id": ObjectId(po_id), "user_id": user["_id"]}
    )
    return {"message": "Order deleted"}
