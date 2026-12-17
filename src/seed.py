"""Siembra inicial de servicios, productos de vitrina y usuarios demo en MongoDB."""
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

PRODUCTS = [
    {
        "product_id": "ds4-v1-coleccionista",
        "title": "DualShock 4 V1 Coleccionistas (CUH-ZCT1E)",
        "description": "Placa JDM-001 (sep 2013). Estético y funcional 10/10, cero drift (0.000) y prueba 7/7 aprobada.",
        "price_cop": 180000,
        "old_price_cop": 220000,
        "status": "disponible",
        "image_url": "/static/img/repair_negro.jpg",
        "external_url": "https://www.facebook.com/marketplace/item/4492586284288937",
    },
    {
        "product_id": "ds4-v2-crystal-red",
        "title": "PS4 V2 · Crystal Red",
        "description": "Edición rojo translúcido V2 restaurada y calibrada sin drift.",
        "price_cop": 150000,
        "old_price_cop": None,
        "status": "vendido",
        "image_url": "/static/img/repair_rojo.jpg",
        "external_url": "https://www.facebook.com/marketplace/item/1191988176611641",
    },
    {
        "product_id": "ds4-v2-berry-blue",
        "title": "PS4 V2 · Berry Blue",
        "description": "Placa JDM-055, mantenimiento completo y calibración 0.000.",
        "price_cop": 150000,
        "old_price_cop": None,
        "status": "vendido",
        "image_url": "/static/img/hero_berry.jpg",
        "external_url": "https://www.facebook.com/marketplace/item/1784028565838854",
    },
    {
        "product_id": "ds4-v2-jet-black-1",
        "title": "PS4 V2 · Jet Black",
        "description": "Placa JDM-055 revisada en banco y prueba 7/7 aprobada.",
        "price_cop": 140000,
        "old_price_cop": None,
        "status": "vendido",
        "image_url": "/static/img/sold_tlou.jpg",
        "external_url": "https://www.facebook.com/marketplace/item/2637996646659850",
    },
    {
        "product_id": "ds4-v1-glacier-white",
        "title": "PS4 V1 · Glacier White",
        "description": "Blanco original V1 restaurado con limpieza profunda y batería.",
        "price_cop": 95000,
        "old_price_cop": None,
        "status": "vendido",
        "image_url": "/static/img/sold_glacier.jpg",
        "external_url": "https://www.facebook.com/marketplace/item/1390820003234297",
    },
    {
        "product_id": "ds4-v2-jet-black-2",
        "title": "PS4 V2 · Jet Black #2",
        "description": "Segunda unidad JDM-055 calibrada y entregada con garantía.",
        "price_cop": 120000,
        "old_price_cop": None,
        "status": "vendido",
        "image_url": "/static/img/sold_uncharted.jpg",
        "external_url": "https://www.facebook.com/marketplace/item/4842259372659723",
    },
]


def ensure_seed(db=None) -> dict:
    database = db if db is not None else get_db()
    for s in SERVICES:
        database["services"].update_one({"code": s["code"]}, {"$set": dict(s)}, upsert=True)

    # Limpia cualquier duplicado previo en products y asegura 1 solo documento por product_id
    seen = set()
    for doc in database["products"].find({}, {"_id": 1, "product_id": 1}):
        pid = doc.get("product_id")
        if pid in seen:
            database["products"].delete_one({"_id": doc["_id"]})
        else:
            seen.add(pid)

    for p in PRODUCTS:
        database["products"].update_one(
            {"product_id": p["product_id"]},
            {"$set": dict(p)},
            upsert=True,
        )

    if database["users"].count_documents({}) == 0:
        pw = os.environ.get("SEED_PASSWORD") or "demo1234"
        pw_hash = hash_password(pw)
        database["users"].insert_many([
            {"email": "tecnico@controlfix.co", "name": "Técnico Principal", "role": "tecnico", "password_hash": pw_hash},
            {"email": "cliente@controlfix.co", "name": "Cliente Demo", "role": "cliente", "password_hash": pw_hash},
        ])
    return {
        "services": database["services"].count_documents({}),
        "products": database["products"].count_documents({}),
        "users": database["users"].count_documents({}),
    }
        "services": database["services"].count_documents({}),
        "products": database["products"].count_documents({}),
        "users": database["users"].count_documents({}),
    }


if __name__ == "__main__":
    res = ensure_seed()
    print("Seed completado:", res)
