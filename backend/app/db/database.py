from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import get_settings

settings = get_settings()

_client: AsyncIOMotorClient = None
_db = None


async def connect_db():
    global _client, _db
    _client = AsyncIOMotorClient(settings.mongodb_url)
    _db = _client[settings.database_name]
    # Create indexes
    await _db.users.create_index("email", unique=True)
    await _db.users.create_index("phone", unique=True)
    await _db.products.create_index([("user_id", 1), ("sku", 1)], unique=True)
    await _db.sales.create_index([("product_id", 1), ("date", 1)], unique=True)
    await _db.purchase_orders.create_index("po_number", unique=True)
    print("[OK] Connected to MongoDB")


async def close_db():
    global _client
    if _client:
        _client.close()
        print("[OK] MongoDB connection closed")


async def get_db():
    return _db
