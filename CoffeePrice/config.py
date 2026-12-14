import os
import secrets
from dotenv import load_dotenv

load_dotenv()

_configured_secret = os.getenv("SECRET_KEY", "").strip()

class Config:
    # Use a fresh local-only secret when .env is not configured. Set SECRET_KEY
    # explicitly for deployments so signed sessions remain stable across restarts.
    SECRET_KEY = _configured_secret if len(_configured_secret) >= 32 else secrets.token_hex(32)
    DEBUG = os.getenv("FLASK_DEBUG", "false").strip().lower() in ("1", "true", "yes")
    MAX_CONTENT_LENGTH = 16 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").strip().lower() in ("1", "true", "yes")
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "coffeeprice")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
