"""Vacia la BD del e2e del nivel 2 antes de migrarla (scripts/ci_local.sh).

Por que existe (2026-10-29): la BD de WHETZY_E2E_DATABASE_URL sobrevive entre
corridas. El nivel 2 de `de6b53e3` la migro a `20261028_response_selection`
(51.5); el siguiente, de `8689b5b7` (un PR solo legal, sin esa migracion),
murio en `alembic upgrade head` con «Can't locate revision identified by
'20261028_response_selection'». Rojo ajeno al codigo, y caro: el e2e es el
ultimo paso, ~70 min despues de empezar. Cada corrida parte ahora de un
esquema vacio y migra desde cero.

Todo (tablas, enums, `alembic_version`) vive en `public`: ni `env.py` ni las
migraciones crean otros esquemas ni extensiones. Por eso basta con
`DROP SCHEMA public CASCADE; CREATE SCHEMA public;`.

Solo lee WHETZY_E2E_DATABASE_URL, nunca DATABASE_URL. Y se niega a vaciar el
puerto 5433 (el Postgres de desarrollo, CLAUDE.md) o un host que no sea local,
salvo con WHETZY_E2E_PERMITIR_RESET=1 explicito. Sale 2 si se niega, 1 si no
puede (sin variable, sin conexion) y 0 si vacio la BD.
"""

from __future__ import annotations

import asyncio
import os
import sys
from urllib.parse import urlsplit

PUERTO_DESARROLLO = 5433
HOSTS_LOCALES = {"", "localhost", "127.0.0.1", "::1"}


def motivo_rechazo(url: str, permitir: bool = False) -> str | None:
    """Por que no se puede vaciar la BD de `url`; None si se puede."""
    partes = urlsplit(url)
    esquema = partes.scheme.split("+", 1)[0]
    if esquema not in ("postgresql", "postgres"):
        return f"no es una URL de Postgres (esquema {partes.scheme!r})"
    try:
        puerto = partes.port or 5432
    except ValueError:
        return "el puerto de la URL no es un numero"
    if permitir:
        return None
    if puerto == PUERTO_DESARROLLO:
        return f"el puerto {PUERTO_DESARROLLO} es el del Postgres de desarrollo"
    host = partes.hostname or ""
    # Sin host en la URL, asyncpg usa el socket local o ?host=/ruta: tambien local.
    if host not in HOSTS_LOCALES and not host.startswith("/"):
        return f"el host {host!r} no es local"
    return None


def destino(url: str) -> str:
    """host:puerto/bd para los mensajes, sin usuario ni clave."""
    partes = urlsplit(url)
    return f"{partes.hostname or 'socket local'}:{partes.port or 5432}{partes.path}"


async def resetear(url: str) -> None:
    import asyncpg

    conexion = await asyncio.wait_for(asyncpg.connect(url.replace("+asyncpg", "", 1)), 5)
    try:
        async with conexion.transaction():
            await conexion.execute("DROP SCHEMA IF EXISTS public CASCADE")
            await conexion.execute("CREATE SCHEMA public")
    finally:
        await conexion.close()


def main() -> int:
    url = os.environ.get("WHETZY_E2E_DATABASE_URL", "")
    if not url:
        print("[e2e-bd] sin WHETZY_E2E_DATABASE_URL: no vacio nada", file=sys.stderr)
        return 1
    permitir = os.environ.get("WHETZY_E2E_PERMITIR_RESET", "") == "1"
    motivo = motivo_rechazo(url, permitir)
    if motivo:
        print(
            f"[e2e-bd] me niego a vaciar {destino(url)}: {motivo}. "
            "Si de verdad es una BD desechable, WHETZY_E2E_PERMITIR_RESET=1",
            file=sys.stderr,
        )
        return 2
    try:
        asyncio.run(resetear(url))
    except Exception as exc:  # noqa: BLE001 - el mensaje es el diagnostico
        print(f"[e2e-bd] no pude vaciar {destino(url)}: {exc!r}", file=sys.stderr)
        return 1
    print(f"[e2e-bd] {destino(url)} vaciada (esquema public nuevo); se migra desde cero")
    return 0


if __name__ == "__main__":
    sys.exit(main())
