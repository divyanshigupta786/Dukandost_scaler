from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    PROJECT_NAME: str = "DukaanDost API"
    VERSION: str = "1.0.0"
    
    # Database
    DATABASE_URL: Optional[str] = None
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    # /tmp is writable on Vercel serverless & Render free tier
    SQLITE_PATH: str = os.environ.get(
        "SQLITE_PATH",
        "/tmp/dukaandost.db" if os.environ.get("VERCEL") else "dukaandost.db"
    )
    
    # AI & Speech APIs
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.0-flash"
    SARVAM_API_KEY: Optional[str] = None
    
    # Environment
    ENV: str = "development"
    DEMO_SHOP_ID: str = "shop_kirana_001"
    
    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
