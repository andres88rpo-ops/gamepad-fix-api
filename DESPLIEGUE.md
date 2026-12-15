# Registro de Despliegue · ControlFix API (`gamepad-fix-api`)

## Entorno en la nube
- **Plataforma API:** Vercel (Hobby · Python 3.12)
- **Base de datos:** MongoDB Atlas (Cluster `M0` gratuito)
- **URL pública (Production):** *(completar al terminar el deploy en Vercel, ej. `https://gamepad-fix-api.vercel.app`)*
- **Documentación interactiva:** `<URL>/docs`

## Variables de entorno configuradas en Vercel (sin secretos en el repo)
- `MONGO_URI` *(connection string `mongodb+srv://...` de Atlas)*
- `MONGO_DB` (`controlfix_prod` en Production / `controlfix_preview` en Preview)
- `JWT_SECRET` *(clave aleatoria única por entorno)*
- `SEED_PASSWORD` *(opcional, solo si se personaliza la clave demo inicial)*
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` *(opcional, para Google OAuth2 / OIDC)*

## Verificación de los 4 criterios
1. **Salud y catálogo público:**
   - `GET <URL>/health` → `200 {"status": "ok"}`
   - `GET <URL>/services` → `200` (catálogo de reparaciones)
2. **Tarea completa con JWT (`201 → 409 → 204`):**
   - `POST <URL>/token` (`cliente@controlfix.co`) → obtiene JWT
   - `POST <URL>/orders` (2 órdenes con la misma cédula) → `201 Created`
   - `POST <URL>/orders` (3ra orden activa con la misma cédula) → `409 Conflict`
   - `DELETE <URL>/orders/ORD-101` → `204 No Content`
3. **Sin secretos en Git:** `.env` excluido en `.gitignore` y `.vercelignore`.
4. **Decisión documentada:** ver [DECISIONES.md](DECISIONES.md).
