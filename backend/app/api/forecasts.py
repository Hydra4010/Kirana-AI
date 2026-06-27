from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime
from bson import ObjectId
from typing import Optional
from app.db.database import get_db
from app.core.security import get_current_user
from app.services.ml_service import generate_forecast, calculate_reorder_qty, is_low_stock
from app.services.whatsapp_service import build_alert_message, send_whatsapp_message

router = APIRouter(prefix="/forecasts", tags=["Forecasts"])


async def run_forecast_for_product(db, product: dict, user: dict) -> dict:
    """Run forecast pipeline for a single product."""
    product_id = product["_id"]

    # Get sales history
    sales_records = await db.sales.find(
        {"product_id": product_id, "user_id": user["_id"]}
    ).sort("date", 1).to_list(365)

    # Get current stock
    inv = await db.inventory.find_one({"product_id": product_id})
    current_stock = inv["current_stock"] if inv else 0

    # Generate forecast
    result = generate_forecast(sales_records, periods=7)
    forecast_points = result["forecast"]
    model_used = result["model_used"]

    total_7day = sum(p["predicted_qty"] for p in forecast_points)
    forecast_3day = sum(p["predicted_qty"] for p in forecast_points[:3])
    recommended_qty = calculate_reorder_qty(total_7day, current_stock)
    alert = is_low_stock(current_stock, forecast_3day, product["reorder_threshold"])

    # Get supplier name
    supplier_name = "Unknown Supplier"
    supplier_lead_time = 2
    if product.get("supplier_id"):
        supplier = await db.suppliers.find_one({"_id": ObjectId(str(product["supplier_id"]))})
        if supplier:
            supplier_name = supplier["name"]
            supplier_lead_time = supplier.get("lead_time_days", 2)

    # Save forecast to DB
    forecast_doc = {
        "product_id": product_id,
        "user_id": user["_id"],
        "generated_at": datetime.utcnow(),
        "model_used": model_used,
        "data_points_used": result["data_points_used"],
        "forecast": forecast_points,
        "total_7day_forecast": round(total_7day, 1),
        "recommended_reorder_qty": recommended_qty,
        "alert_triggered": alert,
        "current_stock_at_generation": current_stock,
    }
    await db.forecasts.replace_one(
        {"product_id": product_id},
        forecast_doc,
        upsert=True,
    )

    return {
        "product_id": str(product_id),
        "product_name": product["name"],
        "model_used": model_used,
        "current_stock": current_stock,
        "total_7day_forecast": round(total_7day, 1),
        "recommended_reorder_qty": recommended_qty,
        "alert_triggered": alert,
        "forecast": forecast_points,
        "generated_at": forecast_doc["generated_at"],
        "supplier_name": supplier_name,
        "supplier_lead_time": supplier_lead_time,
    }


@router.post("/generate")
async def generate_forecast_route(
    product_id: Optional[str] = Query(None),
    send_alerts: bool = Query(False),
    user=Depends(get_current_user),
):
    """Generate forecasts for all products or a specific product."""
    db = await get_db()

    if product_id:
        product = await db.products.find_one(
            {"_id": ObjectId(product_id), "user_id": user["_id"], "is_active": True}
        )
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        products = [product]
    else:
        products = await db.products.find(
            {"user_id": user["_id"], "is_active": True}
        ).to_list(1000)

    results = []
    alerts_sent = []

    for product in products:
        forecast_result = await run_forecast_for_product(db, product, user)
        results.append(forecast_result)

        # Optionally send WhatsApp alerts
        if send_alerts and forecast_result["alert_triggered"] and forecast_result["recommended_reorder_qty"] > 0:
            # Check if alert already sent in last 24 hours
            existing_po = await db.purchase_orders.find_one({
                "product_id": product["_id"],
                "status": {"$in": ["Pending", "Confirmed"]},
                "created_at": {"$gte": datetime.utcnow().replace(hour=0, minute=0, second=0)},
            })
            if not existing_po:
                message = build_alert_message(
                    product_name=forecast_result["product_name"],
                    current_stock=forecast_result["current_stock"],
                    forecast_7day=forecast_result["total_7day_forecast"],
                    recommended_qty=forecast_result["recommended_reorder_qty"],
                    supplier_name=forecast_result["supplier_name"],
                    unit=product.get("unit", "unit"),
                )
                wa_result = await send_whatsapp_message(user["phone"], message)
                alerts_sent.append({
                    "product": forecast_result["product_name"],
                    "whatsapp_status": wa_result["status"],
                })

    if product_id:
        return results[0]

    return {
        "total_products": len(results),
        "alerts_triggered": sum(1 for r in results if r["alert_triggered"]),
        "alerts_sent": len(alerts_sent),
        "results": results,
    }


@router.get("")
async def get_forecasts(user=Depends(get_current_user)):
    """Get the latest forecast for all products."""
    db = await get_db()
    forecasts = await db.forecasts.find({"user_id": user["_id"]}).to_list(1000)
    result = []
    for f in forecasts:
        product = await db.products.find_one({"_id": f["product_id"]})
        if product and product.get("is_active"):
            inv = await db.inventory.find_one({"product_id": f["product_id"]})
            f["product_name"] = product["name"]
            f["current_stock"] = inv["current_stock"] if inv else 0
            f["id"] = str(f.pop("_id"))
            f["product_id"] = str(f["product_id"])
            f["user_id"] = str(f["user_id"])
            result.append(f)
    return {"total": len(result), "forecasts": result}


@router.get("/{product_id}")
async def get_product_forecast(product_id: str, user=Depends(get_current_user)):
    """Get latest forecast for a specific product."""
    db = await get_db()
    forecast = await db.forecasts.find_one(
        {"product_id": ObjectId(product_id), "user_id": user["_id"]}
    )
    if not forecast:
        raise HTTPException(status_code=404, detail="No forecast found. Run /forecasts/generate first.")

    product = await db.products.find_one({"_id": ObjectId(product_id)})
    inv = await db.inventory.find_one({"product_id": ObjectId(product_id)})

    forecast["id"] = str(forecast.pop("_id"))
    forecast["product_id"] = str(forecast["product_id"])
    forecast["user_id"] = str(forecast["user_id"])
    forecast["product_name"] = product["name"] if product else "Unknown"
    forecast["current_stock"] = inv["current_stock"] if inv else 0
    return forecast
