"""Authentification Google (ID Token) et gestion des JWT Kouman AI."""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import time
from typing import Any

import httpx
import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

logger = logging.getLogger("kouma")

JWT_ALGORITHM = "HS256"
JWT_TTL_SECONDS = 30 * 24 * 3600  # 30 jours
PASSWORD_SCRYPT_N = 1 << 14


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=PASSWORD_SCRYPT_N, r=8, p=1, dklen=32
    )
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = stored_hash.split("$", 2)
        if algorithm != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=PASSWORD_SCRYPT_N,
            r=8,
            p=1,
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


class AuthError(Exception):
    """Erreur d'authentification (token invalide ou expiré)."""


def create_access_token(
    user_id: str,
    secret: str,
    email: str | None = None,
    name: str | None = None,
    provider: str = "local",
) -> str:
    now = int(time.time())
    payload = {
        "sub": user_id,
        "email": email or "",
        "name": name or "",
        "provider": provider,
        "iat": now,
        "exp": now + JWT_TTL_SECONDS,
    }
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str, secret: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Session expirée, veuillez vous reconnecter.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthError("Jeton d'authentification invalide.") from exc


def verify_google_credential(credential: str, client_id: str | None = None) -> dict[str, Any]:
    """Vérifie un Google ID Token (GSI) ou un Google OAuth Access Token.

    Retourne: {"sub": ..., "email": ..., "name": ..., "picture": ...}
    """
    token = (credential or "").strip()
    if not token:
        raise AuthError("Jeton Google manquant.")

    # 1. Vérification locale cryptographique si c'est un JWT ID Token (3 segments)
    if token.count(".") == 2:
        try:
            idinfo = google_id_token.verify_oauth2_token(
                token,
                google_requests.Request(),
                audience=client_id or None,
            )
            if client_id and idinfo.get("aud") != client_id:
                raise AuthError("Client ID Google non concordant.")
            return {
                "sub": str(idinfo["sub"]),
                "email": str(idinfo.get("email") or ""),
                "name": str(idinfo.get("name") or idinfo.get("email") or "Utilisateur Google"),
                "picture": str(idinfo.get("picture") or ""),
            }
        except ValueError as exc:
            # Fallback via tokeninfo Google si la vérif locale échoue sur horloge/audience
            logger.debug("Vérification locale Google ID token échouée (%s), fallback tokeninfo", exc)
            try:
                resp = httpx.get(
                    "https://oauth2.googleapis.com/tokeninfo",
                    params={"id_token": token},
                    timeout=8.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if client_id and data.get("aud") != client_id:
                        raise AuthError("Client ID Google non concordant.")
                    return {
                        "sub": str(data["sub"]),
                        "email": str(data.get("email") or ""),
                        "name": str(data.get("name") or data.get("email") or "Utilisateur Google"),
                        "picture": str(data.get("picture") or ""),
                    }
            except AuthError:
                raise
            except Exception as http_exc:
                raise AuthError(f"Impossible de vérifier le jeton Google : {http_exc}") from http_exc
            raise AuthError(f"Jeton Google invalide : {exc}") from exc

    # 2. Si c'est un OAuth2 Access Token (ex: popup OAuth2), interroger userinfo
    try:
        resp = httpx.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {token}"},
            timeout=8.0,
        )
        if resp.status_code != 200:
            raise AuthError("Jeton d'accès Google refusé ou expiré.")
        data = resp.json()
        if not data.get("sub"):
            raise AuthError("Profil Google incomplet (sub manquant).")
        return {
            "sub": str(data["sub"]),
            "email": str(data.get("email") or ""),
            "name": str(data.get("name") or data.get("email") or "Utilisateur Google"),
            "picture": str(data.get("picture") or ""),
        }
    except AuthError:
        raise
    except Exception as exc:
        raise AuthError(f"Erreur de communication avec Google : {exc}") from exc
