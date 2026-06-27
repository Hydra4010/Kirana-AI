"""
WhatsApp webhook and demo simulation endpoints.
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from datetime import datetime
from bson import ObjectId
from app.db.database import get_db
from app.core.security import get_current_user
from app.services.whatsapp_service import send_whatsapp_message, build_alert_message, build_confirmation_message
import random
import string

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


def generate_po_number() -> str:
    year = datetime.utcnow().year
    suffix = "".join(random.choices(string.digits, k=4))
    return f"PO-{year}-{suffix}"


@router.post("/webhook")
async def whatsapp_webhook(request: Request):
    """
    Twilio webhook endpoint to receive owner's YES/NO reply.
    Configure this URL in your Twilio console.
    """
    try:
        form_data = await request.form()
        incoming_msg = str(form_data.get("Body", "")).strip().upper()
        from_number = str(form_data.get("From", "")).replace("whatsapp:", "")
    except Exception:
        return PlainTextResponse("Bad request", status_code=400)

    db = await get_db()

    # Find the user by phone number
    user = await db.users.find_one({"phone": from_number})
    if not user:
        return PlainTextResponse("User not found", status_code=200)

    # Find pending purchase order
    po = await db.purchase_orders.find_one({
        "owner_phone": from_number,
        "status": "Pending",
    })

    if not po:
        return PlainTextResponse("No pending orders", status_code=200)

    product = await db.products.find_one({"_id": po["product_id"]})
    supplier = await db.suppliers.find_one({"_id": po["supplier_id"]})
    product_name = product["name"] if product else "Unknown"
    supplier_name = supplier["name"] if supplier else "Unknown"
    lead_time = supplier.get("lead_time_days", 2) if supplier else 2

    if incoming_msg == "YES":
        await db.purchase_orders.update_one(
            {"_id": po["_id"]},
            {"$set": {
                "status": "Confirmed",
                "confirmed_at": datetime.utcnow(),
                "owner_reply": "YES",
            }},
        )
        reply = build_confirmation_message(
            po_number=po["po_number"],
            product_name=product_name,
            quantity=po["quantity_ordered"],
            supplier_name=supplier_name,
            lead_time_days=lead_time,
        )
    elif incoming_msg == "NO":
        await db.purchase_orders.update_one(
            {"_id": po["_id"]},
            {"$set": {"status": "Rejected", "owner_reply": "NO"}},
        )
        reply = "❌ Reorder skipped. We'll remind you again in 24 hours if stock remains low."
    else:
        reply = "Please reply with *YES* to confirm or *NO* to skip the reorder."

    await send_whatsapp_message(from_number, reply)
    return PlainTextResponse("OK", status_code=200)


@router.post("/demo/send-alert")
async def demo_send_alert(product_id: str, user=Depends(get_current_user)):
    """
    Demo endpoint: Simulate sending a WhatsApp low-stock alert for a product.
    Creates a pending PO and returns the message that would be sent.
    """
    db = await get_db()
    product = await db.products.find_one(
        {"_id": ObjectId(product_id), "user_id": user["_id"]}
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    inv = await db.inventory.find_one({"product_id": ObjectId(product_id)})
    current_stock = inv["current_stock"] if inv else 0

    forecast = await db.forecasts.find_one({"product_id": ObjectId(product_id)})
    recommended_qty = forecast["recommended_reorder_qty"] if forecast else 30
    forecast_7day = forecast["total_7day_forecast"] if forecast else 50.0

    supplier_name = "Default Supplier"
    supplier_id = product.get("supplier_id")
    supplier_lead_time = 2
    if supplier_id:
        supplier = await db.suppliers.find_one({"_id": ObjectId(str(supplier_id))})
        if supplier:
            supplier_name = supplier["name"]
            supplier_lead_time = supplier.get("lead_time_days", 2)
            supplier_id = supplier["_id"]

    # Create pending PO
    po_number = generate_po_number()
    await db.purchase_orders.insert_one({
        "po_number": po_number,
        "user_id": user["_id"],
        "product_id": ObjectId(product_id),
        "supplier_id": supplier_id,
        "quantity_ordered": recommended_qty,
        "status": "Pending",
        "created_at": datetime.utcnow(),
        "confirmed_at": None,
        "delivered_at": None,
        "owner_reply": None,
        "notes": "Auto-generated from WhatsApp demo alert",
        "owner_phone": user["phone"],
    })

    message = build_alert_message(
        product_name=product["name"],
        current_stock=current_stock,
        forecast_7day=forecast_7day,
        recommended_qty=recommended_qty,
        supplier_name=supplier_name,
        unit=product.get("unit", "unit"),
    )

    return {
        "message": "Demo alert simulated",
        "po_number": po_number,
        "whatsapp_message": message,
        "sent_to": user["phone"],
        "instructions": "In production, the owner would receive this on WhatsApp. Use /demo/reply to simulate YES/NO response.",
    }


@router.post("/demo/reply")
async def demo_reply(po_number: str, reply: str, user=Depends(get_current_user)):
    """
    Demo endpoint: Simulate the store owner replying YES or NO to a pending order.
    """
    db = await get_db()
    po = await db.purchase_orders.find_one({
        "po_number": po_number,
        "user_id": user["_id"],
        "status": "Pending",
    })
    if not po:
        raise HTTPException(status_code=404, detail="Pending order not found with that PO number")

    reply_upper = reply.strip().upper()
    product = await db.products.find_one({"_id": po["product_id"]})
    supplier = await db.suppliers.find_one({"_id": po.get("supplier_id")})
    product_name = product["name"] if product else "Unknown"
    supplier_name = supplier["name"] if supplier else "Unknown"
    lead_time = supplier.get("lead_time_days", 2) if supplier else 2

    if reply_upper == "YES":
        await db.purchase_orders.update_one(
            {"_id": po["_id"]},
            {"$set": {
                "status": "Confirmed",
                "confirmed_at": datetime.utcnow(),
                "owner_reply": "YES",
            }},
        )
        confirmation_msg = build_confirmation_message(
            po_number=po_number,
            product_name=product_name,
            quantity=po["quantity_ordered"],
            supplier_name=supplier_name,
            lead_time_days=lead_time,
        )
        return {
            "status": "confirmed",
            "po_number": po_number,
            "confirmation_message": confirmation_msg,
        }
    elif reply_upper == "NO":
        await db.purchase_orders.update_one(
            {"_id": po["_id"]},
            {"$set": {"status": "Rejected", "owner_reply": "NO"}},
        )
        return {"status": "rejected", "po_number": po_number}
    else:
        raise HTTPException(status_code=400, detail="Reply must be YES or NO")
