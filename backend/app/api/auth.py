from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from bson import ObjectId
from app.db.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.models.schemas import UserRegister, UserLogin, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


def serialize_user(user: dict) -> dict:
    user["id"] = str(user.pop("_id"))
    return user


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: UserRegister):
    db = await get_db()

    # Check if email already exists
    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    existing_phone = await db.users.find_one({"phone": data.phone})
    if existing_phone:
        raise HTTPException(status_code=400, detail="Phone number already registered")

    user_doc = {
        "name": data.name,
        "phone": data.phone,
        "email": data.email,
        "password_hash": get_password_hash(data.password),
        "store_name": data.store_name,
        "created_at": datetime.utcnow(),
        "is_active": True,
    }
    result = await db.users.insert_one(user_doc)
    return {"message": "Registration successful", "user_id": str(result.inserted_id)}


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin):
    db = await get_db()
    user = await db.users.find_one({"email": data.email})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": str(user["_id"])})
    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": 86400,
        "user": {
            "id": str(user["_id"]),
            "name": user["name"],
            "store_name": user["store_name"],
            "email": user["email"],
            "phone": user["phone"],
        },
    }


@router.get("/me")
async def get_me(current_user: dict = None):
    from app.core.security import get_current_user
    from fastapi import Depends
    # This route uses dependency injection in main registration
    return {"message": "Use /auth/me with proper dependency"}
