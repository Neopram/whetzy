"""Firma HMAC-SHA256 de las peticiones de administración por script (H2, auditoría 2026-11).

Sin dependencias del resto de la app (ni `settings`): lo importan el servidor (`admin_auth`), el script
`scripts/admin_request.py` y los tests, y las tres puntas tienen que firmar y comprobar **exactamente** lo mismo.

Cabeceras:

    X-Admin-Timestamp: <segundos unix>
    X-Admin-Nonce:     <hex aleatorio, >= 16 caracteres>
    X-Admin-Signature: hex(HMAC-SHA256(clave, mensaje))

Mensaje: ``timestamp.nonce.METODO.ruta.query.sha256(cuerpo)``. A diferencia de la versión anterior (22.15, que
firmaba solo método y ruta), la firma cubre la **query** y el **cuerpo**: cambiar `?credits=10` por `?credits=9999` o
tocar el JSON invalida la firma.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time

TIMESTAMP_HEADER = "X-Admin-Timestamp"
NONCE_HEADER = "X-Admin-Nonce"
SIGNATURE_HEADER = "X-Admin-Signature"
MIN_NONCE_LENGTH = 16
MAX_NONCE_LENGTH = 128


def canonical_message(timestamp: str, nonce: str, method: str, path: str, query: str, body: bytes) -> str:
    body_hash = hashlib.sha256(body).hexdigest()
    return f"{timestamp}.{nonce}.{method.upper()}.{path}.{query}.{body_hash}"


def compute_signature(key: str, timestamp: str, nonce: str, method: str, path: str, query: str, body: bytes) -> str:
    message = canonical_message(timestamp, nonce, method, path, query, body)
    return hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest()


def sign_request(
    key: str,
    method: str,
    path: str,
    *,
    query: str = "",
    body: bytes = b"",
    timestamp: int | None = None,
    nonce: str | None = None,
) -> dict[str, str]:
    """Las tres cabeceras que autentican una petición de administración."""
    ts = str(int(time.time()) if timestamp is None else timestamp)
    n = nonce or secrets.token_hex(16)
    return {
        TIMESTAMP_HEADER: ts,
        NONCE_HEADER: n,
        SIGNATURE_HEADER: compute_signature(key, ts, n, method, path, query, body),
    }
