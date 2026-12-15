# Decisiones de diseño · ControlFix API

## 1. Arquitectura MVC + Patrones Singleton, Adapter y Strategy

- **Contexto:** La API de reparación de controles necesita ser mantenible, conectarse a MongoDB Atlas en Vercel y a `mongomock://` en pruebas, y permitir reglas distintas por tipo de orden (`regular` vs `express`) sin llenar el servicio de condicionales.
- **Opciones consideradas:**
  1. Poner toda la lógica, conexión a MongoDB y condicionales `if order_type == ...` dentro de `src/main.py`.
  2. Separar en **MVC** apoyado en **Singleton** (`src/db.py`), **Adapter** (`OrdersRepo` en `src/service.py`) y **Strategy** (`POLICIES` en `src/policies.py`).
- **Decisión y motivo:** Se eligió la opción 2.
  - **Singleton (`_client` con `@lru_cache`):** evita abrir una conexión nueva a Atlas en cada petición serverless.
  - **Adapter (`OrdersRepo`):** desacopla `RepairService` de `pymongo`.
  - **Strategy (`RegularRepairPolicy` y `ExpressRepairPolicy`):** cada estrategia define su regla (`2` vs `1` orden activa por cédula) y `RepairService` la ejecuta sin `if/elif`.
  - **Protección de endpoints:** solo `/health`, `/services`, `/token` y `/auth/google*` son públicos; todo `/orders` exige JWT (`401`) y `PATCH /orders/{order_number}` exige rol `tecnico` (`403`).
- **Cómo verificarlo:**
  - En código: `src/db.py` (Singleton), `src/service.py` (Adapter), `src/policies.py` (Strategy), `src/main.py` (Controlador MVC y permisos).
  - Con pruebas: `python -m pytest` (prueba `401`, `403`, `201 → 409 → 204`).
  - En vivo / Swagger (`/docs`): cada endpoint indica explícitamente `[PÚBLICO]`, `[PROTEGIDO · JWT]` o `[PROTEGIDO · SOLO TÉCNICO]`.
