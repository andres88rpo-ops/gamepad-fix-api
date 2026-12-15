"""Autenticación OAuth2 + OpenID Connect (Google Sign-In) sin dependencias externas."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"


class GoogleAuthError(Exception):
    """Error al validar credenciales o configuración de Google OAuth/OIDC."""


def google_config() -> tuple[str, str, str]:
    client_id = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    redirect_uri = os.environ.get("GOOGLE_REDIRECT_URI", "").strip()
    if not client_id:
        raise GoogleAuthError("Falta GOOGLE_CLIENT_ID en variables de entorno")
    return client_id, client_secret, redirect_uri


def build_google_login_url(redirect_uri: str | None = None) -> str:
    client_id, _, cfg_redirect = google_config()
    final_redirect = redirect_uri or cfg_redirect
    if not final_redirect:
        raise GoogleAuthError("Falta GOOGLE_REDIRECT_URI para el flujo web de Google")
    params = urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": final_redirect,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online",
        "prompt": "select_account",
    })
    return f"{GOOGLE_AUTH_URL}?{params}"


def verify_google_id_token(id_token: str) -> dict:
    client_id, _, _ = google_config()
    url = f"{GOOGLE_TOKENINFO_URL}?{urllib.parse.urlencode({'id_token': id_token})}"
    try:
        with urllib.request.urlopen(url, timeout=6) as resp:
            info = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise GoogleAuthError("Token de Google inválido o no verificable") from exc

    if info.get("aud") != client_id:
        raise GoogleAuthError("El id_token no pertenece a este GOOGLE_CLIENT_ID")
    if info.get("email_verified") not in ("true", True):
        raise GoogleAuthError("El correo de Google no está verificado")
    return {
        "email": info["email"],
        "name": info.get("name") or info["email"].split("@")[0],
    }


def exchange_code_for_user(code: str, redirect_uri: str | None = None) -> dict:
    client_id, client_secret, cfg_redirect = google_config()
    final_redirect = redirect_uri or cfg_redirect
    if not client_secret or not final_redirect:
        raise GoogleAuthError("Faltan GOOGLE_CLIENT_SECRET o GOOGLE_REDIRECT_URI")

    data = urllib.parse.urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": final_redirect,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    req = urllib.request.Request(GOOGLE_TOKEN_URL, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            tokens = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise GoogleAuthError("No se pudo intercambiar el código OAuth con Google") from exc

    id_token = tokens.get("id_token")
    if not id_token:
        raise GoogleAuthError("Google no devolvió id_token OpenID Connect")
    return verify_google_id_token(id_token)
