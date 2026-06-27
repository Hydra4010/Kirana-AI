from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime, date
from bson import ObjectId
from typing import Optional
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.schemas import SalesCreate

router = APIRouter(prefix="/sales", tags=["Sales"])


@router.post("", status_code=201)
async def record_sales(data: SalesCreate, user=Depends(get_current_user)):
    db = await get_db()
    records_saved = 0
    errors = []

    for item in data.sales:
        try:
            product_id = ObjectId(item.product_id)
            product = await db.products.find_one(
                {"_id": product_id, "user_id": user["_id"]}
            )
            if not product:
                errors.append(f"Product {item.product_id} not found")
                continue

            # Upsert sales record (accumulate if already recorded today)
            existing_sale = await db.sales.find_one(
                {"product_id": product_id, "date": data.date}
            )
            revenue = item.quantity_sold * product["selling_price"]

            if existing_sale:
                await db.sales.update_one(
                    {"_id": existing_sale["_id"]},
                    {
                        "$inc": {
                            "quantity_sold": item.quantity_sold,
                            "revenue": revenue,
                        }
                    },
                )
            else:
                await db.sales.insert_one({
                    "product_id": product_id,
                    "user_id": user["_id"],
                    "date": data.date,
                    "quantity_sold": item.quantity_sold,
                    "revenue": revenue,
                    "recorded_at": datetime.utcnow(),
                })

            # Reduce inventory
            inv = await db.inventory.find_one({"product_id": product_id})
            if inv:
                new_stock = max(0, inv["current_stock"] - item.quantity_sold)
                await db.inventory.update_one(
                    {"product_id": product_id},
                    {
                        "$set": {
                            "current_stock": new_stock,
                            "last_updated": datetime.utcnow(),
                        },
                        "$push": {
                            "stock_history": {
                                "date": data.date,
                                "stock": new_stock,
                                "change": -item.quantity_sold,
                                "reason": "sale",
                            }
                        },
                    },
                )
            records_saved += 1

        except Exception as e:
            errors.append(str(e))

    return {
        "message": "Sales recorded",
        "records_saved": records_saved,
        "inventory_updated": True,
        "errors": errors,
    }


@router.get("")
async def get_sales(
    product_id: Optional[str] = Query(None),
    days: int = Query(30),
    user=Depends(get_current_user),
):
    db = await get_db()
    query = {"user_id": user["_id"]}
    if product_id:
        query["product_id"] = ObjectId(product_id)

    sales = await db.sales.find(query).sort("date", -1).to_list(days * 50)

    # Enrich with product names
    result = []
    for sale in sales:
        product = await db.products.find_one({"_id": sale["product_id"]})
        result.append({
            "id": str(sale["_id"]),
            "product_id": str(sale["product_id"]),
            "product_name": product["name"] if product else "Unknown",
            "date": sale["date"],
            "quantity_sold": sale["quantity_sold"],
            "revenue": sale["revenue"],
        })

    return {"total": len(result), "sales": result}


@router.get("/today")
async def get_todays_sales(user=Depends(get_current_user)):
    db = await get_db()
    today = date.today().strftime("%Y-%m-%d")
    sales = await db.sales.find({"user_id": user["_id"], "date": today}).to_list(1000)
    total_revenue = sum(s["revenue"] for s in sales)
    total_items = sum(s["quantity_sold"] for s in sales)
    return {
        "date": today,
        "total_revenue": total_revenue,
        "total_items_sold": total_items,
        "transactions": len(sales),
    }


@router.get("/chart/{product_id}")
async def get_sales_chart(
    product_id: str,
    days: int = Query(30),
    user=Depends(get_current_user),
):
    db = await get_db()
    sales = (
        await db.sales.find(
            {"product_id": ObjectId(product_id), "user_id": user["_id"]}
        )
        .sort("date", -1)
        .to_list(days)
    )
    product = await db.products.find_one({"_id": ObjectId(product_id)})
    return {
        "product_name": product["name"] if product else "Unknown",
        "daily_sales": [
            {"date": s["date"], "quantity_sold": s["quantity_sold"], "revenue": s["revenue"]}
            for s in reversed(sales)
        ],
    }
