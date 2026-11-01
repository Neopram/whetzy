"""El nivel 2 no deja servidores vivos tras un paso, ni pisa puertos ajenos.

El 2026-10-29 el e2e de `ba950e31` agotó su límite (2700 s): `timeout` mató a
Playwright, pero el `uvicorn` de su `webServer` siguió escuchando en :8000 con el
cwd en el worktree ya borrado, y la corrida siguiente falló al instante con
«http://127.0.0.1:8000/health is already used». Playwright lanza cada webServer
con `detached: true` (en POSIX, `setsid()`): sesión y grupo propios, fuera del
grupo de `timeout`, así que matar el grupo del paso no lo alcanzaba.

`scripts/nivel2_procesos.sh` marca cada paso con `WHETZY_NIVEL2_ARBOL` y mata lo
que quede con esa marca; antes del e2e, falla si un puerto de webServer está
ocupado por algo que no es del propio worktree. Aquí se reproduce el incidente
con un oyente lanzado con `start_new_session=True` (lo mismo que `detached`) y
se comprueba que no sobrevive, y que lo ajeno no se toca nunca.
"""

from __future__ import annotations

import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
LIB = RAIZ / "scripts" / "nivel2_procesos.sh"
PLAYWRIGHT_CONFIG = RAIZ / "frontend" / "playwright.config.ts"

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux")
    or not Path("/proc/self/environ").exists()
    or shutil.which("bash") is None
    or shutil.which("timeout") is None,
    reason="la limpieza del nivel 2 es de Linux (/proc, GNU timeout)",
)

# Un oyente TCP en un puerto libre: imprime el puerto y se queda escuchando.
OYENTE = (
    "import socket, sys, time\n"
    "s = socket.socket()\n"
    "s.bind(('127.0.0.1', 0))\n"
    "s.listen()\n"
    "print(s.getsockname()[1], flush=True)\n"
    "time.sleep(600)\n"
)

# Un paso como el e2e: lanza el «webServer» desacoplado (sesión propia, como
# `detached: true` de Playwright), apunta su pid y su puerto, y se cuelga.
PASO_COLGADO = (
    "import subprocess, sys, time\n"
    "srv = subprocess.Popen([sys.executable, '-c', sys.argv[2]], stdout=subprocess.PIPE,\n"
    "                       stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,\n"
    "                       text=True, start_new_session=True)\n"
    "puerto = srv.stdout.readline().strip()\n"
    "open(sys.argv[1], 'w').write(f'{srv.pid} {puerto}')\n"
    "time.sleep(600)\n"
)


def _vivo(pid: int) -> bool:
    """Vivo y no zombi (init puede tardar en recoger a un huérfano muerto)."""
    try:
        estado = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except (FileNotFoundError, ProcessLookupError, IndexError):
        return False
    return estado != "Z"


def _puerto_libre(puerto: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", puerto))
        except OSError:
            return False
    return True


def _esperar_muerto(pid: int, segundos: float = 5.0) -> bool:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if not _vivo(pid):
            return True
        time.sleep(0.1)
    return not _vivo(pid)


def _bash(
    script: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", f'. "{LIB}"\n{script}'],
        capture_output=True,
        check=False,
        text=True,
        timeout=60,
        env={**os.environ, **(env or {})},
    )


@pytest.fixture
def procesos() -> Iterator[list[int]]:
    """PIDs que el test deja apuntados: se matan al final pase lo que pase."""
    pids: list[int] = []
    yield pids
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _oyente(
    cwd: Path, procesos: list[int], env: dict[str, str] | None = None
) -> tuple[int, int]:
    cwd.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(
        [sys.executable, "-c", OYENTE],
        cwd=cwd,
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, **(env or {})},
        start_new_session=True,
    )
    procesos.append(p.pid)
    assert p.stdout is not None
    puerto = int(p.stdout.readline().strip())
    return p.pid, puerto


def _config(tmp_path: Path, puerto: int) -> Path:
    cfg = tmp_path / "playwright.config.ts"
    cfg.write_text(
        f"webServer: [{{ url: 'http://127.0.0.1:{puerto}/health', cwd: '../backend' }}]\n",
        encoding="utf-8",
    )
    return cfg


def test_puertos_e2e_salen_del_config_real() -> None:
    r = _bash(f'_puertos_e2e "{PLAYWRIGHT_CONFIG}"')
    assert r.returncode == 0, r.stderr
    # Los tres `url:` de webServer; `baseURL:` no cuenta.
    assert set(r.stdout.split()) == {"8000", "5199", "5198"}, r.stdout


def test_puerto_ocupado_por_algo_ajeno_falla_y_no_lo_toca(
    tmp_path: Path, procesos: list[int]
) -> None:
    arbol = tmp_path / "wt-nivel2"
    pid, puerto = _oyente(tmp_path / "otro-proyecto", procesos)
    r = _bash(f'_verificar_puertos_e2e "{arbol}" "{_config(tmp_path, puerto)}"')
    assert r.returncode == 1, r.stdout + r.stderr
    assert f":{puerto} ocupado por pid {pid}" in r.stdout, r.stdout
    assert "no lo toco" in r.stdout
    time.sleep(0.5)
    assert _vivo(pid), "mató un proceso que no era del nivel 2"


@pytest.mark.parametrize(
    "borrado", [False, True], ids=["worktree-vivo", "worktree-borrado"]
)
def test_sobrante_del_propio_worktree_se_mata(
    tmp_path: Path, procesos: list[int], borrado: bool
) -> None:
    # El caso del incidente: cwd en el worktree desechable, ya borrado.
    arbol = tmp_path / "wt-nivel2"
    pid, puerto = _oyente(arbol / "backend", procesos)
    if borrado:
        shutil.rmtree(arbol)
    r = _bash(f'_verificar_puertos_e2e "{arbol}" "{_config(tmp_path, puerto)}"')
    assert r.returncode == 0, r.stdout + r.stderr
    assert "sobrante de este nivel 2; lo mato" in r.stdout, r.stdout
    assert _esperar_muerto(pid)
    assert _puerto_libre(puerto)


def test_matar_marcados_solo_toca_su_carril(
    tmp_path: Path, procesos: list[int]
) -> None:
    arbol = str(tmp_path / "wt-nivel2")
    nuestro, _ = _oyente(tmp_path / "a", procesos, {"WHETZY_NIVEL2_ARBOL": arbol})
    otro_carril, _ = _oyente(
        tmp_path / "b", procesos, {"WHETZY_NIVEL2_ARBOL": arbol + "-pr96"}
    )
    sin_marca, _ = _oyente(tmp_path / "c", procesos)
    r = _bash(f'_matar_marcados "{arbol}"')
    assert r.returncode == 0, r.stderr
    assert _esperar_muerto(nuestro)
    time.sleep(0.3)
    assert _vivo(otro_carril), "mató el proceso de otro carril"
    assert _vivo(sin_marca), "mató un proceso sin marca"


def _paso_colgado(
    tmp_path: Path, lanzador: str
) -> tuple[subprocess.CompletedProcess[str], int, int]:
    arbol = tmp_path / "wt-nivel2"
    (arbol / "frontend").mkdir(parents=True)
    apunte = tmp_path / "servidor"
    r = _bash(
        lanzador.format(
            arbol=arbol,
            dir=arbol / "frontend",
            cmd=f'"{sys.executable}" -c "$PASO" "{apunte}" "$OYENTE"',
        ),
        env={"PASO": PASO_COLGADO, "OYENTE": OYENTE},
    )
    pid, puerto = (int(x) for x in apunte.read_text().split())
    return r, pid, puerto


def test_sin_limpieza_el_webserver_desacoplado_sobrevive(
    tmp_path: Path, procesos: list[int]
) -> None:
    # La premisa: lo que hacía `correr` antes del arreglo deja vivo al servidor.
    r, pid, puerto = _paso_colgado(
        tmp_path,
        '( cd "{dir}" && timeout --kill-after=1 2 {cmd} ) &\nwait $!\necho "rc=$?"',
    )
    procesos.append(pid)
    assert "rc=124" in r.stdout or "rc=137" in r.stdout, r.stdout + r.stderr
    time.sleep(0.5)
    assert _vivo(pid), "el servidor murió solo: el test ya no reproduce el incidente"
    assert not _puerto_libre(puerto)


def test_cuelgue_no_deja_vivo_al_webserver_desacoplado(
    tmp_path: Path, procesos: list[int]
) -> None:
    r, pid, puerto = _paso_colgado(
        tmp_path,
        '_lanzar_paso "{arbol}" 2 1 "{dir}" {cmd}\n'
        '_cerrar_paso "$PASO_PID" "{arbol}"\necho "rc=$?"',
    )
    procesos.append(pid)
    assert "rc=124" in r.stdout or "rc=137" in r.stdout, r.stdout + r.stderr
    assert f"[limpieza] pid {pid}" in r.stdout, r.stdout
    assert _esperar_muerto(pid), "el webServer desacoplado sobrevivió al cuelgue"
    assert _puerto_libre(puerto)
