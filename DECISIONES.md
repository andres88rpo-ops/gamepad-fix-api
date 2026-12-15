# Decisiones de diseño · ControlFix API

## 1. Separación de capas y patrón Adapter (`OrdersRepo`)

- **Contexto:** La API de reparación de controles necesita conectarse a MongoDB Atlas en producción (Vercel) y a `mongomock://` en las pruebas automáticas sin duplicar lógica de negocio.
- **Opciones consideradas:**
  1. Consultar `db["orders"]` directamente dentro de cada ruta de `src/main.py`.
  2. Aislar las consultas en una clase repositorio (`OrdersRepo` en `src/service.py`) que actúa como **Adapter** entre el servicio (`RepairService`) y MongoDB.
- **Decisión y motivo:** Se eligió la opción 2 (**Adapter**). Así `RepairService` concentra las reglas de negocio (límite de 2 órdenes activas por cédula, órdenes no duplicadas, y permisos técnico vs. cliente) sin acoplarse a la sintaxis de `pymongo`.
- **Cómo verificarlo:**
  - En código: `OrdersRepo` y `RepairService` en `src/service.py`.
  - Con pruebas: `python -m pytest` (ejecuta los 4 tests contra `mongomock://`).
  - En producción:
    1. `GET /health` → `200 {"status": "ok"}`
    2. `POST /token` → obtiene JWT
    3. `POST /orders` (2 veces con la misma cédula) → `201`; al intentar una 3ra → `409 Conflict`
    4. `DELETE /orders/ORD-101` → `204 No Content`
