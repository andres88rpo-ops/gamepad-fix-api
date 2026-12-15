"""Contratos Pydantic de entrada y salida para ControlFix API."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

EstadoOrden = Literal["recibido", "en_diagnostico", "en_reparacion", "listo", "entregado"]
Consola = Literal["PS5", "PS4", "Xbox Series", "Xbox One", "Nintendo Switch", "PC Escritorio", "Portátil", "GPU"]
TipoOrden = Literal["regular", "express"]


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


class GoogleTokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(min_length=20)


class OrderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diagnosis: str | None = Field(default=None, min_length=3, max_length=400)
    status: EstadoOrden | None = None
