"""Hash Argon2 para contraseñas y JWT HS256 con expiración explícita."""
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
import settings

ALGORITHM = "HS256"
hasher = PasswordHash.recommended()


class TokenAbsent(Exception):
    """No llegó token."""


class TokenInvalid(Exception):
    """Firma mala, algoritmo inválido o token corrupto."""


class TokenExpired(Exception):
    """Token expirado."""


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return hasher.verify(password, password_hash)


def create_access_token(email: str, role: str, expires_delta: timedelta | None = None) -> str:
    now = datetime.now(timezone.utc)
    delta = expires_delta if expires_delta is not None else timedelta(minutes=settings.jwt_expire_minutes())
    payload = {"sub": email, "role": role, "iat": now, "exp": now + delta}
    return jwt.encode(payload, settings.jwt_secret(), algorithm=ALGORITHM)


def decode_token(token: str | None) -> dict:
    if not token:
        raise TokenAbsent()
    try:
        return jwt.decode(
            token,
            settings.jwt_secret(),
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenExpired() from exc
    except jwt.InvalidTokenError as exc:
        raise TokenInvalid() from exc
