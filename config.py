import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-kicksstore-2026")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-kicksstore-2026")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "img", "uploads")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # Maksimal upload 2 MB
