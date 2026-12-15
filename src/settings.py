"""Configuración desde variables de entorno (.env en local, panel de Vercel en la nube)."""
import os
from dotenv import load_dotenv

load_dotenv()

DEFAULT_ORIGINS = "http://127.0.0.1:5500,http://localhost:5500"


def mongo_uri() -> str:
    return os.environ.get("MONGO_URI") or os.environ.get("MONGODB_URI") or "mongodb://localhost:27017"


def mongo_db() -> str:
    return os.environ.get("MONGO_DB") or "controlfix_dev"


def jwt_secret() -> str:
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise RuntimeError("Falta JWT_SECRET: defínela en tu .env o en las variables de Vercel")
    return secret


def jwt_expire_minutes() -> int:
    return int(os.environ.get("JWT_EXPIRE_MINUTES") or 60)


def allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS") or DEFAULT_ORIGINS
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
