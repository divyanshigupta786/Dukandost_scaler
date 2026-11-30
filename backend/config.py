from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "DukaanDost API"
    VERSION: str = "1.0.0"
    
    # Database
    DATABASE_URL: Optional[str] = None # If Supabase postgres URL is provided
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SQLITE_PATH: str = "dukaandost.db"
    
    # AI & Speech APIs
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    SARVAM_API_KEY: Optional[str] = None
    
    # Environment
    ENV: str = "development"
    DEMO_SHOP_ID: str = "shop_kirana_001"
    
    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
