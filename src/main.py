"""ControlFix API · Control de reparaciones de controles de consolas de videojuegos."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles

import settings
from db import get_db
from google_oauth import GoogleAuthError, build_google_login_url, exchange_code_for_user, verify_google_id_token
from models import (
    EstadoProducto,
    GoogleTokenIn,
    OrderCreate,
    OrderUpdate,
    ProductCreate,
    ProductUpdate,
    ServiceCreate,
    UserRegister,
)
from security import TokenAbsent, TokenExpired, TokenInvalid, create_access_token, decode_token, hash_password, verify_password
from seed import ensure_seed
from service import ConflictError, ForbiddenError, NotFoundError, OrdersRepo, RepairService

app = FastAPI(
    title="ControlFix API · Reparación de Controles",
    description="Registro de entrada, diagnóstico, estado, número de orden y catálogo dinámico de servicios y productos.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins(),
    allow_origin_regex=r"^https://[a-z0-9-]+\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/taller", include_in_schema=False)
def taller_page():
    return FileResponse(os.path.join(STATIC_DIR, "taller.html"))


@app.get("/robots.txt", include_in_schema=False)
def robots_txt():
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /docs\n"
        "Disallow: /redoc\n"
        "Sitemap: https://gamepad-fix-api.vercel.app/sitemap.xml\n"
    )
    return PlainTextResponse(content)


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml():
    content = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://gamepad-fix-api.vercel.app/</loc><priority>1.0</priority></url>
  <url><loc>https://gamepad-fix-api.vercel.app/taller</loc><priority>0.8</priority></url>
</urlset>"""
    return PlainTextResponse(content, media_type="application/xml")


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token", auto_error=False)


def get_service() -> RepairService:
    database = get_db()
    ensure_seed(database)
    return RepairService(OrdersRepo(database))


def get_current_user(token: str | None = Depends(oauth2_scheme)) -> dict:
    try:
        payload = decode_token(token)
    except (TokenAbsent, TokenInvalid, TokenExpired) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token ausente, inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    return {"email": payload["sub"], "role": payload.get("role", "cliente")}


@app.get("/health", summary="[PÚBLICO] Estado de la API", tags=["operación"])
def health():
    return {"status": "ok"}


@app.get("/privacidad", summary="[PÚBLICO] Aviso de Tratamiento de Datos (Ley 1581)", tags=["operación"])
def privacy_notice():
    return {
        "responsable": "ControlFix · Medellín, Colombia",
        "normativa": "Ley 1581 de 2012 y Decreto 1377 de 2013",
        "finalidad": "Gestión de órdenes de reparación, diagnóstico técnico, garantía y contacto con el titular.",
        "derechos": "Conocer, actualizar, rectificar y suprimir sus datos personales (Habeas Data).",
        "seguridad": "Almacenamiento cifrado de contraseñas, acceso restringido por JWT y control de roles.",
    }


# --- Catálogo de Servicios ---
@app.get("/services", summary="[PÚBLICO] Catálogo de reparaciones disponibles", tags=["catálogo"])
def list_services(service: RepairService = Depends(get_service)):
    return service.list_services()


@app.post("/services", status_code=status.HTTP_201_CREATED, summary="[PROTEGIDO · SOLO TÉCNICO] Crear o actualizar servicio", tags=["catálogo"])
def create_or_update_service(
    data: ServiceCreate,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        return service.save_service(data, user=user)
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.delete("/services/{code}", status_code=status.HTTP_204_NO_CONTENT, summary="[PROTEGIDO · SOLO TÉCNICO] Eliminar servicio", tags=["catálogo"])
def delete_service(
    code: str,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        service.delete_service(code, user=user)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


# --- Catálogo de Productos (Vitrina) ---
@app.get("/products", summary="[PÚBLICO] Listar productos en venta y vendidos", tags=["productos"])
def list_products(
    status_filter: EstadoProducto | None = Query(default=None, alias="status", description="Filtrar por disponible o vendido"),
    service: RepairService = Depends(get_service),
):
    return service.list_products(status=status_filter)


@app.post("/products", status_code=status.HTTP_201_CREATED, summary="[PROTEGIDO · SOLO TÉCNICO] Agregar nuevo producto a vitrina", tags=["productos"])
def create_product(
    data: ProductCreate,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        return service.create_product(data, user=user)
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.patch("/products/{product_id}", summary="[PROTEGIDO · SOLO TÉCNICO] Actualizar producto (precio, estado, foto)", tags=["productos"])
def update_product(
    product_id: str,
    data: ProductUpdate,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        return service.update_product(product_id, data, user=user)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="[PROTEGIDO · SOLO TÉCNICO] Eliminar producto", tags=["productos"])
def delete_product(
    product_id: str,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        service.delete_product(product_id, user=user)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


# --- Autenticación ---
@app.post("/auth/register", status_code=status.HTTP_201_CREATED, summary="[PÚBLICO] Registrar nuevo usuario cliente", tags=["auth"])
def register_user(data: UserRegister):
    if not data.data_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes aceptar el aviso de tratamiento de datos personales (Ley 1581 de 2012).",
        )
    database = get_db()
    ensure_seed(database)
    email = data.email.strip().lower()
    if database["users"].find_one({"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe una cuenta con ese correo.")
    database["users"].insert_one({
        "email": email,
        "name": data.name.strip(),
        "role": "cliente",
        "password_hash": hash_password(data.password),
        "data_consent": True,
    })
    token = create_access_token(email=email, role="cliente")
    return {"access_token": token, "token_type": "bearer", "email": email, "role": "cliente"}


@app.post("/token", summary="[PÚBLICO] Iniciar sesión y obtener JWT", tags=["auth"])
def login(form: OAuth2PasswordRequestForm = Depends()):
    database = get_db()
    ensure_seed(database)
    user = database["users"].find_one({"email": form.username.strip().lower()})
    if not user or not verify_password(form.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas")
    token = create_access_token(email=user["email"], role=user["role"])
    return {"access_token": token, "token_type": "bearer", "email": user["email"], "role": user["role"]}


@app.get("/auth/me", summary="[PROTEGIDO · JWT] Datos de la sesión actual", tags=["auth"])
def auth_me(user: dict = Depends(get_current_user)):
    return user


def _upsert_google_user_and_issue_jwt(google_user: dict) -> dict:
    database = get_db()
    ensure_seed(database)
    existing = database["users"].find_one({"email": google_user["email"]})
    if not existing:
        database["users"].insert_one({
            "email": google_user["email"],
            "name": google_user["name"],
            "role": "cliente",
            "provider": "google_oidc",
            "data_consent": True,
        })
        role = "cliente"
    else:
        role = existing.get("role", "cliente")
    token = create_access_token(email=google_user["email"], role=role)
    return {"access_token": token, "token_type": "bearer", "email": google_user["email"], "role": role}


@app.get("/auth/google/login", summary="[PÚBLICO] Iniciar sesión con Google (OAuth2 + OpenID Connect)", tags=["auth"])
def google_login(request: Request):
    callback_url = str(request.url_for("google_callback"))
    try:
        url = build_google_login_url(redirect_uri=callback_url)
    except GoogleAuthError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return RedirectResponse(url)


@app.get("/auth/google/callback", summary="[PÚBLICO] Callback OAuth2/OIDC de Google", tags=["auth"])
def google_callback(code: str, request: Request):
    callback_url = str(request.url_for("google_callback"))
    try:
        google_user = exchange_code_for_user(code=code, redirect_uri=callback_url)
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return _upsert_google_user_and_issue_jwt(google_user)


@app.post("/auth/google", summary="[PÚBLICO] Validar id_token OpenID Connect de Google", tags=["auth"])
def google_id_token_login(data: GoogleTokenIn):
    try:
        google_user = verify_google_id_token(data.id_token)
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return _upsert_google_user_and_issue_jwt(google_user)


# --- Órdenes ---
@app.post("/orders", status_code=status.HTTP_201_CREATED, summary="[PROTEGIDO · JWT] Registrar entrada de control", tags=["órdenes"])
def create_order(
    data: OrderCreate,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    if not data.data_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes aceptar el aviso de tratamiento de datos personales (Ley 1581 de 2012).",
        )
    try:
        return service.create_order(data, owner=user["email"])
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/orders", summary="[PROTEGIDO · JWT] Listar órdenes (cliente solo ve las suyas; técnico ve todas)", tags=["órdenes"])
def list_orders(
    cedula: str | None = Query(default=None, description="Filtrar por número de cédula"),
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    return service.list_orders(user=user, cedula=cedula)


@app.get("/orders/{order_number}", summary="[PROTEGIDO · JWT] Consultar orden por número de orden", tags=["órdenes"])
def get_order(
    order_number: str,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        return service.get_order(order_number, user=user)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.patch("/orders/{order_number}", summary="[PROTEGIDO · SOLO TÉCNICO] Actualizar diagnóstico y estado", tags=["órdenes"])
def update_order(
    order_number: str,
    data: OrderUpdate,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        return service.update_order(order_number, data, user=user)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.delete("/orders/{order_number}", status_code=status.HTTP_204_NO_CONTENT, summary="[PROTEGIDO · JWT] Cancelar / eliminar orden", tags=["órdenes"])
def delete_order(
    order_number: str,
    user: dict = Depends(get_current_user),
    service: RepairService = Depends(get_service),
):
    try:
        service.delete_order(order_number, user=user)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
