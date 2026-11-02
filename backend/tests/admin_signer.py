"""Firma cada petición de test como lo haría `scripts/admin_request.py` (H2, auditoría 2026-11).

Uso: `await client.get(URL, auth=AdminSigner(ADMIN_KEY))`. Es un `httpx.Auth`, así que ve el cuerpo y la query de cada
petición y los firma; no hace falta calcular la firma a mano en el test.
"""

from __future__ import annotations

from collections.abc import Generator

import httpx

from app.core.admin_signing import sign_request


class AdminSigner(httpx.Auth):
    requires_request_body = True

    def __init__(self, key: str) -> None:
        self.key = key

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response, None]:
        headers = sign_request(
            self.key,
            request.method,
            request.url.path,
            query=request.url.query.decode(),
            body=request.content,
        )
        request.headers.update(headers)
        yield request
