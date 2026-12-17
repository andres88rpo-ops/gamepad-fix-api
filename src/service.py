"""Capa de repositorio (Adapter) y servicio de negocio para ControlFix API."""
from datetime import datetime, timezone
from policies import POLICIES, PolicyConflictError


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class ForbiddenError(Exception):
    pass


MAX_ACTIVE_ORDERS_PER_CEDULA = 2
ACTIVE_STATUSES = {"recibido", "en_diagnostico", "en_reparacion"}


def _public_order(doc: dict) -> dict:
    return {
        "order_number": doc["order_number"],
        "cedula": doc["cedula"],
        "client_name": doc["client_name"],
        "console": doc["console"],
        "controller_model": doc["controller_model"],
        "problem_reported": doc["problem_reported"],
        "service_code": doc["service_code"],
        "diagnosis": doc.get("diagnosis", "Pendiente de revisión técnica"),
        "status": doc["status"],
        "owner": doc.get("owner"),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


class OrdersRepo:
    """Adapter hacia las colecciones de MongoDB."""

    def __init__(self, db):
        self.col = db["orders"]
        self.services = db["services"]
        self.products = db["products"]

    # --- Servicios ---
    def list_services(self) -> list[dict]:
        return list(self.services.find({}, {"_id": 0}))

    def find_service(self, code: str) -> dict | None:
        return self.services.find_one({"code": code}, {"_id": 0})

    def upsert_service(self, doc: dict) -> dict:
        self.services.update_one({"code": doc["code"]}, {"$set": dict(doc)}, upsert=True)
        return self.find_service(doc["code"])

    def delete_service(self, code: str) -> bool:
        return self.services.delete_one({"code": code}).deleted_count > 0

    # --- Productos (Vitrina) ---
    def list_products(self, status: str | None = None) -> list[dict]:
        query = {"status": status} if status else {}
        return list(self.products.find(query, {"_id": 0}))

    def find_product(self, product_id: str) -> dict | None:
        return self.products.find_one({"product_id": product_id}, {"_id": 0})

    def insert_product(self, doc: dict) -> dict:
        self.products.insert_one(dict(doc))
        return self.find_product(doc["product_id"])

    def update_product(self, product_id: str, fields: dict) -> dict | None:
        self.products.update_one({"product_id": product_id}, {"$set": fields})
        return self.find_product(product_id)

    def delete_product(self, product_id: str) -> bool:
        return self.products.delete_one({"product_id": product_id}).deleted_count > 0

    # --- Órdenes ---
    def find_by_order_number(self, order_number: str) -> dict | None:
        return self.col.find_one({"order_number": order_number}, {"_id": 0})

    def count_active_by_cedula(self, cedula: str) -> int:
        return self.col.count_documents({"cedula": cedula, "status": {"$in": list(ACTIVE_STATUSES)}})

    def list_orders(self, cedula: str | None = None, owner: str | None = None) -> list[dict]:
        query = {}
        if cedula:
            query["cedula"] = cedula
        if owner:
            query["owner"] = owner
        return list(self.col.find(query, {"_id": 0}))

    def insert(self, doc: dict) -> dict:
        self.col.insert_one(dict(doc))
        return doc

    def update(self, order_number: str, fields: dict) -> dict | None:
        self.col.update_one({"order_number": order_number}, {"$set": fields})
        return self.find_by_order_number(order_number)

    def delete(self, order_number: str) -> bool:
        res = self.col.delete_one({"order_number": order_number})
        return res.deleted_count > 0


def is_tecnico(user: dict) -> bool:
    return user.get("role") == "tecnico"


def authorize(user: dict, order: dict) -> None:
    if is_tecnico(user) or order.get("owner") == user.get("email"):
        return
    raise ForbiddenError("No tienes permiso para acceder a esta orden")


class RepairService:
    def __init__(self, repo: OrdersRepo):
        self.repo = repo

    # --- Catálogo de Servicios ---
    def list_services(self) -> list[dict]:
        return self.repo.list_services()

    def save_service(self, data, user: dict) -> dict:
        if not is_tecnico(user):
            raise ForbiddenError("Solo el técnico puede crear o editar servicios")
        doc = data.model_dump()
        doc["code"] = doc["code"].upper().strip()
        return self.repo.upsert_service(doc)

    def delete_service(self, code: str, user: dict) -> None:
        if not is_tecnico(user):
            raise ForbiddenError("Solo el técnico puede eliminar servicios")
        if not self.repo.delete_service(code.upper().strip()):
            raise NotFoundError(f"No existe el servicio '{code}'")

    # --- Catálogo de Productos ---
    def list_products(self, status: str | None = None) -> list[dict]:
        return self.repo.list_products(status=status)

    def create_product(self, data, user: dict) -> dict:
        if not is_tecnico(user):
            raise ForbiddenError("Solo el técnico puede agregar productos a la vitrina")
        if self.repo.find_product(data.product_id) is not None:
            raise ConflictError(f"Ya existe el producto '{data.product_id}'")
        return self.repo.insert_product(data.model_dump())

    def update_product(self, product_id: str, data, user: dict) -> dict:
        if not is_tecnico(user):
            raise ForbiddenError("Solo el técnico puede modificar productos")
        existing = self.repo.find_product(product_id)
        if existing is None:
            raise NotFoundError(f"No existe el producto '{product_id}'")
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        if not updates:
            return existing
        return self.repo.update_product(product_id, updates)

    def delete_product(self, product_id: str, user: dict) -> None:
        if not is_tecnico(user):
            raise ForbiddenError("Solo el técnico puede eliminar productos")
        if not self.repo.delete_product(product_id):
            raise NotFoundError(f"No existe el producto '{product_id}'")

    # --- Órdenes ---
    def create_order(self, data, owner: str) -> dict:
        if self.repo.find_service(data.service_code) is None:
            raise NotFoundError(f"No existe el servicio '{data.service_code}'")
        if self.repo.find_by_order_number(data.order_number) is not None:
            raise ConflictError(f"Ya existe la orden '{data.order_number}'")
        policy = POLICIES[getattr(data, "order_type", "regular")]
        active_count = self.repo.count_active_by_cedula(data.cedula)
        try:
            policy.validate(active_count, data.cedula)
        except PolicyConflictError as exc:
            raise ConflictError(str(exc)) from exc

        now = datetime.now(timezone.utc).isoformat()
        doc = {
            **data.model_dump(),
            "diagnosis": "Pendiente de revisión técnica",
            "status": "recibido",
            "owner": owner,
            "created_at": now,
            "updated_at": now,
        }
        return _public_order(self.repo.insert(doc))

    def get_order(self, order_number: str, user: dict) -> dict:
        order = self.repo.find_by_order_number(order_number)
        if order is None:
            raise NotFoundError(f"No existe la orden '{order_number}'")
        authorize(user, order)
        return _public_order(order)

    def list_orders(self, user: dict, cedula: str | None = None) -> list[dict]:
        owner_filter = None if is_tecnico(user) else user["email"]
        return [_public_order(o) for o in self.repo.list_orders(cedula=cedula, owner=owner_filter)]

    def update_order(self, order_number: str, data, user: dict) -> dict:
        if not is_tecnico(user):
            raise ForbiddenError("Solo el técnico puede actualizar el diagnóstico o estado")
        order = self.repo.find_by_order_number(order_number)
        if order is None:
            raise NotFoundError(f"No existe la orden '{order_number}'")

        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        if not updates:
            return _public_order(order)
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        return _public_order(self.repo.update(order_number, updates))

    def delete_order(self, order_number: str, user: dict) -> None:
        order = self.repo.find_by_order_number(order_number)
        if order is None:
            raise NotFoundError(f"No existe la orden '{order_number}'")
        authorize(user, order)
        self.repo.delete(order_number)
