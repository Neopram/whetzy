"""El e2e del nivel 2 vacía su BD antes de migrar, y nunca la de desarrollo.

El 2026-10-29 el nivel 2 de `8689b5b7` (un PR solo legal) corrió justo después
del de `de6b53e3`, que traía la migración `20261028_response_selection`. La BD
de WHETZY_E2E_DATABASE_URL sobrevive entre corridas, así que `alembic upgrade
head` murió con «Can't locate revision»: rojo ajeno al código, ~70 min tirados.
`scripts/e2e_bd_reset.py` vacía el esquema antes de migrar; aquí se comprueba
que va ANTES de `alembic upgrade head` y encadenado con `&&`, y que su guarda
se niega con :5433 o un host no local sin llegar a conectar.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "scripts" / "e2e_bd_reset.py"
CI_LOCAL = RAIZ / "scripts" / "ci_local.sh"

_spec = importlib.util.spec_from_file_location("e2e_bd_reset", SCRIPT)
assert _spec is not None and _spec.loader is not None
reset = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reset)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+asyncpg://neurium:neurium_dev@localhost:5433/neurium",
        "postgresql+asyncpg://u:p@127.0.0.1:5433/whetzy_e2e",
        "postgresql://u:p@api.whetzy.com:5432/whetzy",
        "postgresql+asyncpg://u:p@postgres.railway.internal:5432/railway",
        "postgresql+asyncpg://u:p@10.0.0.7/whetzy_e2e",
        "sqlite+aiosqlite:///:memory:",
    ],
)
def test_guarda_se_niega(url: str) -> None:
    assert reset.motivo_rechazo(url) is not None


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+asyncpg://whetzy:whetzy@localhost:5432/whetzy_e2e",
        "postgresql+asyncpg://u:p@127.0.0.1:55432/whetzy_e2e",
        "postgresql+asyncpg://u:p@[::1]:5434/whetzy_e2e",
        "postgresql://u:p@localhost/whetzy_e2e",
    ],
)
def test_guarda_acepta_un_postgres_local_dedicado(url: str) -> None:
    assert reset.motivo_rechazo(url) is None


def test_permitir_levanta_puerto_y_host_pero_no_el_esquema() -> None:
    assert reset.motivo_rechazo("postgresql://u:p@localhost:5433/x", permitir=True) is None
    assert reset.motivo_rechazo("postgresql://u:p@db.ejemplo.com/x", permitir=True) is None
    assert reset.motivo_rechazo("mysql://u:p@localhost/x", permitir=True) is not None


@pytest.fixture
def sin_conexion(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Si main() intenta vaciar algo, se apunta y falla en vez de conectar."""
    intentos: list[str] = []

    async def no_conectes(url: str) -> None:
        intentos.append(url)
        raise AssertionError("intentó conectar a pesar de la guarda")

    monkeypatch.setattr(reset, "resetear", no_conectes)
    monkeypatch.delenv("WHETZY_E2E_PERMITIR_RESET", raising=False)
    return intentos


def test_main_se_niega_con_5433_sin_conectar(
    monkeypatch: pytest.MonkeyPatch, sin_conexion: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(
        "WHETZY_E2E_DATABASE_URL",
        "postgresql+asyncpg://neurium:neurium_dev@localhost:5433/neurium",
    )
    assert reset.main() == 2
    assert sin_conexion == []
    err = capsys.readouterr().err
    assert "me niego a vaciar localhost:5433/neurium" in err
    assert "neurium_dev" not in err, "el mensaje filtró la clave"


def test_main_no_lee_database_url(
    monkeypatch: pytest.MonkeyPatch, sin_conexion: list[str]
) -> None:
    monkeypatch.delenv("WHETZY_E2E_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5432/whetzy_e2e")
    assert reset.main() == 1
    assert sin_conexion == []


def _comando_e2e() -> str:
    """El `bash -c '…'` del paso «frontend: e2e (Playwright)» de ci_local.sh."""
    texto = CI_LOCAL.read_text(encoding="utf-8")
    paso = texto[texto.index('correr "frontend: e2e (Playwright)"') :]
    m = re.search(r"bash -c '([^']*)'", paso)
    assert m, "no encuentro el bash -c del paso e2e en ci_local.sh"
    return " ".join(m.group(1).replace("\\\n", " ").split())


def test_el_reset_va_antes_de_migrar_y_encadenado() -> None:
    eslabones = [e.strip() for e in _comando_e2e().split("&&")]
    reset_i = next(
        (i for i, e in enumerate(eslabones) if e.endswith("scripts/e2e_bd_reset.py")), None
    )
    migrar_i = next(
        (i for i, e in enumerate(eslabones) if e == "python -m alembic upgrade head"), None
    )
    assert reset_i is not None, f"el paso e2e ya no vacía la BD: {eslabones}"
    assert migrar_i is not None, f"el paso e2e ya no migra: {eslabones}"
    # Inmediatamente antes y con `&&`: si la guarda se niega, no se migra.
    assert migrar_i == reset_i + 1, eslabones


def test_el_paso_pasa_la_url_e2e_al_reset() -> None:
    texto = CI_LOCAL.read_text(encoding="utf-8")
    paso = texto[texto.index('correr "frontend: e2e (Playwright)"') :]
    paso = paso[: paso.index("bash -c")]
    assert 'WHETZY_E2E_DATABASE_URL="$E2E_BD"' in paso

