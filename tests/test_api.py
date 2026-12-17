"""Pruebas unitarias (Strategy/roles) y de endpoints REST (Richardson Nivel 2) con mongomock://."""
import os
import sys

os.environ["MONGO_URI"] = "mongomock://"
os.environ["MONGO_DB"] = "controlfix_test_dev"
os.environ["JWT_SECRET"] = "test-secret-key-only-for-pytest-32chars-minimum"
os.environ["SEED_PASSWORD"] = "demo1234"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from db import get_db  # noqa: E402
from main import app  # noqa: E402
from policies import ExpressRepairPolicy, PolicyConflictError, RegularRepairPolicy  # noqa: E402
from service import ForbiddenError, authorize  # noqa: E402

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


# ---- Pruebas unitarias puras (Strategy y Autorización por rol) ----
def test_unit_strategy_policies():
    RegularRepairPolicy().validate(1, "102030")
    with pytest.raises(PolicyConflictError):
        RegularRepairPolicy().validate(2, "102030")

    ExpressRepairPolicy().validate(0, "102030")
    with pytest.raises(PolicyConflictError):
        ExpressRepairPolicy().validate(1, "102030")


def test_unit_authorize_roles():
    order = {"order_number": "ORD-1", "owner": "cliente@controlfix.co"}
    authorize({"email": "tecnico@controlfix.co", "role": "tecnico"}, order)
    authorize({"email": "cliente@controlfix.co", "role": "cliente"}, order)
    with pytest.raises(ForbiddenError):
        authorize({"email": "otro@controlfix.co", "role": "cliente"}, order)


# ---- Pruebas de endpoints REST · Richardson Nivel 2 ----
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
        "data_consent": True,
    }
    order_2 = {**order_1, "order_number": "ORD-102", "controller_model": "DualSense Negro"}
    order_3 = {**order_1, "order_number": "ORD-103", "controller_model": "DualSense Rojo"}

    assert client.post("/orders", json=order_1, headers=headers).status_code == 201
    assert client.post("/orders", json=order_2, headers=headers).status_code == 201

    # Regla de negocio: máximo 2 órdenes activas por cédula -> 409 Conflict
    r_limit = client.post("/orders", json=order_3, headers=headers)
    assert r_limit.status_code == 409
    assert "Máximo 2 órdenes activas por cédula" in r_limit.json()["detail"]

    # Eliminar una orden -> 204 No Content y libera el cupo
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
        "data_consent": True,
    }
    assert client.post("/orders", json=order, headers={"Authorization": f"Bearer {tok_cli}"}).status_code == 201

    # Cliente no puede modificar diagnóstico/estado -> 403 Forbidden
    r_forbidden = client.patch(
        "/orders/ORD-201",
        json={"diagnosis": "Cambio de puerto", "status": "en_reparacion"},
        headers={"Authorization": f"Bearer {tok_cli}"},
    )
    assert r_forbidden.status_code == 403

    # Técnico sí puede actualizar diagnóstico y estado -> 200 OK
    r_ok = client.patch(
        "/orders/ORD-201",
        json={"diagnosis": "Pines USB-C doblados, se reemplaza puerto", "status": "en_reparacion"},
        headers={"Authorization": f"Bearer {tok_tec}"},
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["status"] == "en_reparacion"
    assert "Pines USB-C" in body["diagnosis"]


def test_richardson_level_2_status_codes_401_404_422():
    _reset()
    # Sin token -> 401
    assert client.get("/orders").status_code == 401

    tok = _token("tecnico@controlfix.co")
    headers = {"Authorization": f"Bearer {tok}"}

    # Recurso inexistente -> 404
    assert client.get("/orders/ORD-NO-EXISTE", headers=headers).status_code == 404

    # Campo extra prohibido / esquema inválido -> 422
    r_422 = client.post(
        "/orders",
        json={"order_number": "ORD-999", "campo_invalido": True},
        headers=headers,
    )
    assert r_422.status_code == 422
