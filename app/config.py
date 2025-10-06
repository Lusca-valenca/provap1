import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(dotenv_path=ROOT.parent / ".env")

class Settings:
    MONGO_URL: str = os.getenv("MONGO_URL", "")
    MONGO_DB: str = os.getenv("MONGO_DB", "chatdb")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    APP_TITLE: str = "FastAPI Chat + Redis + MongoDB"
    APP_VERSION: str = "2.0.0"
    RECENT_MESSAGES_LIMIT: int = 50
    ONLINE_USERS_TTL: int = 300
    RATE_LIMIT_WINDOW: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 100
    MAX_USERNAME_LENGTH: int = 50
    MAX_CONTENT_LENGTH: int = 1000
    MESSAGES_LIMIT_MIN: int = 1
    MESSAGES_LIMIT_MAX: int = 100

settings = Settings()