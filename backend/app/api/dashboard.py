"""Dashboard aggregate stats endpoint."""
from fastapi import APIRouter, Depends
from datetime import datetime, date
from app.db.database import get_db
from app.core.security import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
async def get_dashboard_stats(user=Depends(get_current_user)):
    db = await get_db()
    user_id = user["_id"]

    # Products
    total_products = await db.products.count_documents({"user_id": user_id, "is_active": True})

    # Inventory stats
    products = await db.products.find({"user_id": user_id, "is_active": True}).to_list(1000)
    low_stock = 0
    out_of_stock = 0

    for product in products:
        inv = await db.inventory.find_one({"product_id": product["_id"]})
        current_stock = inv["current_stock"] if inv else 0
        if current_stock == 0:
            out_of_stock += 1
        elif current_stock <= product["reorder_threshold"]:
            low_stock += 1

    # Today's sales
    today = date.today().strftime("%Y-%m-%d")
    today_sales = await db.sales.find(
        {"user_id": user_id, "date": today}
    ).to_list(1000)
    today_revenue = sum(s["revenue"] for s in today_sales)
    today_items = sum(s["quantity_sold"] for s in today_sales)

    # Pending POs
    pending_pos = await db.purchase_orders.count_documents(
        {"user_id": user_id, "status": "Pending"}
    )

    # Recent alerts
    alerts = await db.forecasts.find(
        {"user_id": user_id, "alert_triggered": True}
    ).sort("generated_at", -1).to_list(5)

    alert_list = []
    for alert in alerts:
        product = await db.products.find_one({"_id": alert["product_id"]})
        if product:
            inv = await db.inventory.find_one({"product_id": alert["product_id"]})
            alert_list.append({
                "product_name": product["name"],
                "current_stock": inv["current_stock"] if inv else 0,
                "recommended_reorder": alert["recommended_reorder_qty"],
                "forecast_7day": alert["total_7day_forecast"],
            })

    # Low stock products for dashboard
    low_stock_products = []
    for product in products:
        inv = await db.inventory.find_one({"product_id": product["_id"]})
        current_stock = inv["current_stock"] if inv else 0
        if current_stock <= product["reorder_threshold"]:
            low_stock_products.append({
                "product_id": str(product["_id"]),
                "name": product["name"],
                "category": product["category"],
                "current_stock": current_stock,
                "reorder_threshold": product["reorder_threshold"],
                "status": "out_of_stock" if current_stock == 0 else "low",
            })

    return {
        "stats": {
            "total_products": total_products,
            "low_stock_count": low_stock,
            "out_of_stock_count": out_of_stock,
            "pending_orders": pending_pos,
            "todays_sales_revenue": round(today_revenue, 2),
            "total_items_sold_today": today_items,
        },
        "recent_alerts": alert_list,
        "low_stock_products": low_stock_products[:10],
    }
