"""Ningún volcado de base de datos entra en el repositorio.

`backend/backup.sql` y `backend/backup_local.sql` estaban versionados (vacíos, 0 bytes): la primera vez que alguien
vuelque datos reales ahí con `pg_dump > backup.sql` y haga `git add .`, se publican. Hallazgo S-16 / EV-0003.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DUMP = re.compile(r"(^|/)(backup|dump)[^/]*\.(sql|dump|bak)$", re.IGNORECASE)


def _tracked() -> list[str]:
    out = subprocess.run(["git", "-C", str(REPO), "ls-files"], capture_output=True, text=True, check=False)
    assert out.returncode == 0, "git ls-files falló: la guarda no puede comprobar nada"
    return out.stdout.splitlines()


def test_ningun_volcado_de_base_de_datos_esta_versionado():
    assert [f for f in _tracked() if DUMP.search(f)] == []


def test_el_detector_ve_los_nombres_habituales():
    for name in ("backend/backup.sql", "backup_local.sql", "db/Dump_2026.sql", "x/backup-prod.dump"):
        assert DUMP.search(name), name
    for name in ("backend/alembic/versions/a.py", "docs/backup-policy.md", "scripts/db_backup.sh"):
        assert not DUMP.search(name), name
