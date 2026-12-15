"""Patrón Strategy: reglas de negocio intercambiables según el tipo de orden."""
from dataclasses import dataclass


class PolicyConflictError(Exception):
    """Violación de una regla de negocio de la estrategia."""


@dataclass(frozen=True)
class RegularRepairPolicy:
    max_active_per_cedula: int = 2

    def validate(self, active_count: int, cedula: str) -> None:
        if active_count >= self.max_active_per_cedula:
            raise PolicyConflictError(
                f"Máximo {self.max_active_per_cedula} órdenes activas por cédula ({cedula})"
            )


@dataclass(frozen=True)
class ExpressRepairPolicy:
    max_active_per_cedula: int = 1

    def validate(self, active_count: int, cedula: str) -> None:
        if active_count >= self.max_active_per_cedula:
            raise PolicyConflictError(
                f"Máximo {self.max_active_per_cedula} orden activa para prioridad express ({cedula})"
            )


POLICIES = {
    "regular": RegularRepairPolicy(),
    "express": ExpressRepairPolicy(),
}
