"""Siembra inicial de servicios de reparación y usuarios demo en MongoDB."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import get_db
from security import hash_password

SERVICES = [
    {"code": "DRIFT", "name": "Cambio de potenciómetro / módulo anti-drift", "price_cop": 55000, "estimated_hours": 24},
    {"code": "USBC", "name": "Cambio de puerto de carga USB-C", "price_cop": 65000, "estimated_hours": 24},
    {"code": "BOTON", "name": "Reparación de gatillos R2/L2 o botones", "price_cop": 50000, "estimated_hours": 12},
    {"code": "MANT", "name": "Limpieza interna y mantenimiento de control", "price_cop": 35000, "estimated_hours": 12},
    {"code": "PC_MANT", "name": "Mantenimiento PC Escritorio / Portátil + pasta térmica", "price_cop": 140000, "estimated_hours": 24},
    {"code": "GPU_MANT", "name": "Mantenimiento y cambio de pasta térmica GPU", "price_cop": 150000, "estimated_hours": 24},
]


def ensure_seed(db=None) -> dict:
    database = db if db is not None else get_db()
    existing_codes = {s["code"] for s in database["services"].find({}, {"code": 1, "_id": 0})}
    missing = [dict(s) for s in SERVICES if s["code"] not in existing_codes]
    if missing:
        database["services"].insert_many(missing)

    if database["users"].count_documents({}) == 0:
        pw = os.environ.get("SEED_PASSWORD") or "demo1234"
        pw_hash = hash_password(pw)
        database["users"].insert_many([
            {"email": "tecnico@controlfix.co", "name": "Técnico Principal", "role": "tecnico", "password_hash": pw_hash},
            {"email": "cliente@controlfix.co", "name": "Cliente Demo", "role": "cliente", "password_hash": pw_hash},
        ])
    return {
        "services": database["services"].count_documents({}),
        "users": database["users"].count_documents({}),
    }


if __name__ == "__main__":
    res = ensure_seed()
    print("Seed completado:", res)
