#!/usr/bin/env python3
"""admin_request.py — hace una petición de administración firmada con HMAC (H2, auditoría 2026-11).

Sustituye al `curl -H "X-Admin-Key: …"` que el servidor ya no acepta. Lee la clave del entorno
(`CONTENT_ADMIN_KEY`, nunca de un argumento) y firma método, ruta, query y cuerpo.

Uso:
    CONTENT_ADMIN_KEY=… python scripts/admin_request.py GET  https://api.whetzy.com/api/v1/analytics/funnel
    CONTENT_ADMIN_KEY=… python scripts/admin_request.py POST https://…/content/generate --data '{"track_id": "track01"}'
    python scripts/admin_request.py GET URL --dry-run     # imprime las cabeceras, sin enviar nada

No imprime la clave. Con `--dry-run` tampoco hace red.
"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.core.admin_signing import sign_request


def build_request(method: str, url: str, key: str, data: str | None) -> tuple[dict[str, str], bytes]:
    parts = urllib.parse.urlsplit(url)
    body = data.encode() if data is not None else b""
    headers = sign_request(key, method, parts.path, query=parts.query, body=body)
    if data is not None:
        headers["Content-Type"] = "application/json"
    return headers, body


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("method", choices=["GET", "POST", "PUT", "PATCH", "DELETE"])
    ap.add_argument("url")
    ap.add_argument("--data", help="cuerpo JSON (se firma tal cual)")
    ap.add_argument("--dry-run", action="store_true", help="imprime las cabeceras y no envía nada")
    args = ap.parse_args(argv)

    key = os.environ.get("CONTENT_ADMIN_KEY", "")
    if not key:
        print("Falta CONTENT_ADMIN_KEY en el entorno.", file=sys.stderr)
        return 2
    headers, body = build_request(args.method, args.url, key, args.data)
    if args.dry_run:
        for k, v in headers.items():
            print(f"{k}: {v}")
        return 0
    req = urllib.request.Request(args.url, data=body or None, method=args.method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print(resp.status)
            print(resp.read().decode())
        return 0
    except urllib.error.HTTPError as e:
        print(e.code, file=sys.stderr)
        print(e.read().decode(), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
