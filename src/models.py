"""Contratos Pydantic de entrada y salida para ControlFix API."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

EstadoOrden = Literal["recibido", "en_diagnostico", "en_reparacion", "listo", "entregado"]
Consola = Literal["PS5", "PS4", "Xbox Series", "Xbox One", "Nintendo Switch", "PC Escritorio", "Portátil", "GPU"]
TipoOrden = Literal["regular", "express"]
EstadoProducto = Literal["disponible", "vendido"]


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_number: str = Field(min_length=3, max_length=30, examples=["ORD-101"])
    cedula: str = Field(min_length=5, max_length=20, examples=["1020304050"])
    client_name: str = Field(min_length=2, max_length=80, examples=["Laura Gómez"])
    console: Consola = Field(examples=["PS5"])
    controller_model: str = Field(min_length=2, max_length=60, examples=["DualSense Blanco"])
    problem_reported: str = Field(min_length=4, max_length=300, examples=["Drift en joystick izquierdo"])
    service_code: str = Field(min_length=2, max_length=20, examples=["DRIFT"])
    order_type: TipoOrden = Field(default="regular", examples=["regular"])
    data_consent: bool = Field(default=False, description="Autorización obligatoria de tratamiento de datos (Ley 1581 de 2012)")


class GoogleTokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(min_length=20)


class UserRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=120, examples=["cliente@correo.com"])
    name: str = Field(min_length=2, max_length=80, examples=["Juan Pérez"])
    password: str = Field(min_length=6, max_length=80, examples=["claveSegura123"])
    data_consent: bool = Field(description="Debe ser True para aceptar la política de datos")


class OrderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diagnosis: str | None = Field(default=None, min_length=3, max_length=400)
    status: EstadoOrden | None = None


class ServiceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=2, max_length=20, examples=["HALL_PS5"])
    name: str = Field(min_length=4, max_length=120, examples=["Instalación de joysticks Hall Effect PS5"])
    price_cop: int = Field(gt=0, examples=[95000])
    estimated_hours: int = Field(gt=0, examples=[24])


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: str = Field(min_length=2, max_length=40, examples=["ds4-azul-01"])
    title: str = Field(min_length=3, max_length=100, examples=["DualShock 4 V2 · Midnight Blue"])
    description: str = Field(min_length=5, max_length=250, examples=["Placa JDM-055 calibrada 0.000, prueba 7/7 aprobada."])
    price_cop: int = Field(gt=0, examples=[160000])
    old_price_cop: int | None = Field(default=None, gt=0, examples=[190000])
    status: EstadoProducto = Field(default="disponible", examples=["disponible"])
    image_url: str = Field(min_length=4, max_length=300, examples=["/static/img/repair_negro.jpg"])
    external_url: str | None = Field(default=None, max_length=300, examples=["https://www.facebook.com/marketplace/"])


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, min_length=5, max_length=250)
    price_cop: int | None = Field(default=None, gt=0)
    old_price_cop: int | None = Field(default=None, gt=0)
    status: EstadoProducto | None = None
    image_url: str | None = Field(default=None, min_length=4, max_length=300)
    external_url: str | None = Field(default=None, max_length=300)
