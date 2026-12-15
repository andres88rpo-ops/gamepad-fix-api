# ControlFix API v1 · Reparación de Controles de Consolas

API REST en **FastAPI + MongoDB + JWT** para registrar la entrada de controles de consolas (PS5, PS4, Xbox, Nintendo Switch), diagnóstico técnico, estado, número de orden y cédula del cliente.

## Endpoints principales
- `GET /health` → estado de la API (`200`)
- `GET /services` → catálogo público de reparaciones (`200`)
- `POST /token` → login con JWT (`tecnico@controlfix.co` / `cliente@controlfix.co`)
- `POST /orders` → registra orden (`201`, máx. 2 órdenes activas por cédula o devuelve `409`)
- `GET /orders` / `GET /orders/{order_number}` → consulta por orden o filtro `?cedula=...`
- `PATCH /orders/{order_number}` → actualiza diagnóstico y estado (solo rol `tecnico`)
- `DELETE /orders/{order_number}` → cancela/elimina orden (`204`)

## Ejecutar en local
```powershell
python -m uvicorn main:app --app-dir src --port 8000
```

## Ejecutar pruebas
```powershell
python -m pytest -v
```
