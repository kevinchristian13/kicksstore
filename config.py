import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-kicksstore-2026-secure-session")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-kicksstore-2026-secure-hmac")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)

    IS_VERCEL = bool(os.environ.get("VERCEL"))
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER",
        "/tmp/kicksstore_uploads" if IS_VERCEL else os.path.join(BASE_DIR, "static", "img", "uploads"),
    )
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # Maksimal upload 2 MB

    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "kicksstore_db")
