from fastapi import APIRouter, HTTPException, status, Depends
from datetime import datetime
from bson import ObjectId
from typing import List
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.schemas import SupplierCreate, SupplierOut

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


def doc_to_supplier(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    doc["user_id"] = str(doc.get("user_id", ""))
    return doc


@router.post("", status_code=201)
async def create_supplier(data: SupplierCreate, user=Depends(get_current_user)):
    db = await get_db()
    supplier_doc = {
        "user_id": user["_id"],
        "name": data.name,
        "contact_name": data.contact_name,
        "phone": data.phone,
        "email": data.email,
        "address": data.address,
        "lead_time_days": data.lead_time_days,
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    result = await db.suppliers.insert_one(supplier_doc)
    return {"message": "Supplier created", "supplier_id": str(result.inserted_id)}


@router.get("", response_model=List[dict])
async def list_suppliers(user=Depends(get_current_user)):
    db = await get_db()
    suppliers = await db.suppliers.find(
        {"user_id": user["_id"], "is_active": True}
    ).to_list(500)
    return [doc_to_supplier(s) for s in suppliers]


@router.get("/{supplier_id}")
async def get_supplier(supplier_id: str, user=Depends(get_current_user)):
    db = await get_db()
    supplier = await db.suppliers.find_one(
        {"_id": ObjectId(supplier_id), "user_id": user["_id"]}
    )
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return doc_to_supplier(supplier)


@router.put("/{supplier_id}")
async def update_supplier(
    supplier_id: str, data: SupplierCreate, user=Depends(get_current_user)
):
    db = await get_db()
    result = await db.suppliers.update_one(
        {"_id": ObjectId(supplier_id), "user_id": user["_id"]},
        {"$set": data.model_dump()},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return {"message": "Supplier updated"}


@router.delete("/{supplier_id}")
async def delete_supplier(supplier_id: str, user=Depends(get_current_user)):
    db = await get_db()
    await db.suppliers.update_one(
        {"_id": ObjectId(supplier_id), "user_id": user["_id"]},
        {"$set": {"is_active": False}},
    )
    return {"message": "Supplier deactivated"}
