"""Pruebas completas de ControlFix API usando mongomock://."""
import os
import sys

os.environ["MONGO_URI"] = "mongomock://"
os.environ["MONGO_DB"] = "controlfix_test_dev"
os.environ["JWT_SECRET"] = "test-secret-key-only-for-pytest"
os.environ["SEED_PASSWORD"] = "demo1234"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from fastapi.testclient import TestClient  # noqa: E402
from db import get_db  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)


def _reset():
    db = get_db()
    db["orders"].delete_many({})
    db["services"].delete_many({})
    db["users"].delete_many({})


def _token(username: str) -> str:
    resp = client.post("/token", data={"username": username, "password": "demo1234"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_health_and_services():
    _reset()
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok"}

    r_services = client.get("/services")
    assert r_services.status_code == 200
    codes = {s["code"] for s in r_services.json()}
    assert {"DRIFT", "USBC", "BOTON", "MANT"} <= codes


def test_full_order_lifecycle_201_to_409_to_204():
    _reset()
    tok = _token("cliente@controlfix.co")
    headers = {"Authorization": f"Bearer {tok}"}

    order_1 = {
        "order_number": "ORD-101",
        "cedula": "1020304050",
        "client_name": "Andrés Restrepo",
        "console": "PS5",
        "controller_model": "DualSense Blanco",
        "problem_reported": "Drift en joystick izquierdo",
        "service_code": "DRIFT",
    }
    order_2 = {**order_1, "order_number": "ORD-102", "controller_model": "DualSense Negro"}
    order_3 = {**order_1, "order_number": "ORD-103", "controller_model": "DualSense Rojo"}

    assert client.post("/orders", json=order_1, headers=headers).status_code == 201
    assert client.post("/orders", json=order_2, headers=headers).status_code == 201

    # Regla de negocio: máximo 2 órdenes activas por cédula -> 409
    r_limit = client.post("/orders", json=order_3, headers=headers)
    assert r_limit.status_code == 409
    assert "Máximo 2 órdenes activas por cédula" in r_limit.json()["detail"]

    # Eliminar una orden -> 204 y libera el cupo
    assert client.delete("/orders/ORD-101", headers=headers).status_code == 204
    assert client.post("/orders", json=order_3, headers=headers).status_code == 201


def test_tecnico_updates_diagnosis_and_status_while_cliente_gets_403():
    _reset()
    tok_cli = _token("cliente@controlfix.co")
    tok_tec = _token("tecnico@controlfix.co")

    order = {
        "order_number": "ORD-201",
        "cedula": "99887766",
        "client_name": "Laura Gómez",
        "console": "Xbox Series",
        "controller_model": "Control Carbon Black",
        "problem_reported": "No carga por el puerto USB-C",
        "service_code": "USBC",
    }
    assert client.post("/orders", json=order, headers={"Authorization": f"Bearer {tok_cli}"}).status_code == 201

    # Cliente no puede cambiar diagnóstico/estado -> 403
    r_forbidden = client.patch(
        "/orders/ORD-201",
        json={"diagnosis": "Cambio de puerto", "status": "en_reparacion"},
        headers={"Authorization": f"Bearer {tok_cli}"},
    )
    assert r_forbidden.status_code == 403

    # Técnico sí puede actualizar diagnóstico y estado -> 200
    r_ok = client.patch(
        "/orders/ORD-201",
        json={"diagnosis": "Pines USB-C doblados, se reemplaza puerto", "status": "en_reparacion"},
        headers={"Authorization": f"Bearer {tok_tec}"},
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["status"] == "en_reparacion"
    assert "Pines USB-C" in body["diagnosis"]


def test_unauthenticated_request_is_401():
    _reset()
    assert client.get("/orders").status_code == 401
