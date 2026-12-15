# ControlFix API v1 · Reparación de Controles de Consolas

API REST en **FastAPI + MongoDB + JWT + Google OAuth2/OIDC** para registrar la entrada de controles de consolas (PS5, PS4, Xbox, Nintendo Switch), diagnóstico técnico, estado, número de orden y cédula del cliente.

## Arquitectura y Patrones Aplicados
- **Modelo de Madurez de Richardson · Nivel 2:**
  - **Recursos por sustantivos:** `/services`, `/orders`, `/orders/{order_number}`, `/health`.
  - **Verbos HTTP semánticos:** `GET` (consultar), `POST` (crear), `PATCH` (actualizar diagnóstico/estado), `DELETE` (cancelar).
  - **Códigos HTTP significativos:** `200`, `201`, `204`, `401` (sin token), `403` (rol sin permiso), `404` (no existe), `409` (conflicto de regla), `422` (esquema inválido).
- **MVC:**
  - **Controlador:** `src/main.py` (valida entrada HTTP/Pydantic y traduce errores a códigos `401`, `403`, `404`, `409`, `422`).
  - **Modelo:** `src/service.py` + `src/policies.py` (reglas de negocio y acceso a datos).
  - **Vista:** contratos JSON (`src/models.py` y serialización pública).
- **Singleton (`src/db.py`):** `@lru_cache` en `_client()` reutiliza una sola conexión a MongoDB entre peticiones.
- **Adapter (`src/service.py`):** `OrdersRepo` traduce las necesidades del dominio a consultas de `pymongo`.
- **Strategy (`src/policies.py`):** `POLICIES` (`RegularRepairPolicy` = máx. 2 órdenes activas por cédula; `ExpressRepairPolicy` = máx. 1 orden express activa por cédula).

## Qué endpoints se pueden tocar y cuáles NO (Seguridad)

### Públicos (se pueden consultar sin token)
| Método y Ruta | Descripción |
| :--- | :--- |
| `GET /health` | Verifica que la API está encendida (`200`). |
| `GET /services` | Lista el catálogo público de reparaciones y precios. |
| `POST /token` | Autenticación OAuth2 (usuario y clave) para obtener JWT. |
| `GET /auth/google/login` · `GET /auth/google/callback` · `POST /auth/google` | Autenticación OAuth2 / OpenID Connect con Google. |

### Protegidos (NO se pueden tocar sin JWT válido → devuelven `401`)
| Método y Ruta | Quién puede usarlo | Si no tiene permiso |
| :--- | :--- | :--- |
| `POST /orders` | Cualquier usuario autenticado (`cliente` o `tecnico`). | `401` sin token · `409` si viola límite de la estrategia. |
| `GET /orders` | `cliente` solo ve **sus** órdenes; `tecnico` ve todas. | `401` sin token. |
| `GET /orders/{order_number}` | Dueño de la orden o `tecnico`. | `401` sin token · `403` si es de otro cliente. |
| `DELETE /orders/{order_number}` | Dueño de la orden o `tecnico`. | `401` sin token · `403` si es de otro cliente. |
| `PATCH /orders/{order_number}` | **Solo `tecnico`** (diagnóstico y cambio de estado). | `401` sin token · **`403` si es `cliente`**. |

## Ejecutar en local
```powershell
python -m uvicorn main:app --app-dir src --port 8000
```

## Ejecutar pruebas
```powershell
python -m pytest -v
```
