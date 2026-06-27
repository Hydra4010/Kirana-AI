from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "kiranaai"
    secret_key: str = "kiranaai-super-secret-key-2024"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    app_name: str = "KiranaAI"
    debug: bool = True
    frontend_url: str = "http://localhost:5173"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    return Settings()
