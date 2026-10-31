"""Prepara video/a/ del reel v4 con lo que reutiliza del v3.

Regenera los recortes del v3 (marketing/reel-v3/scripts/crop_assets.py, que también copia
las fuentes de marca) y copia los que usa el v4: Quiz, Evidencia por dominio, Misiones,
Resultado y el logo oficial sin fondo. valeria_cut.png va guardado en el repo; se rehace
con cut_valeria.py (necesita rembg).

Uso: python3 marketing/reel-v4/scripts/prep_assets.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
V3 = RAIZ / "marketing" / "reel-v3" / "video" / "a"
V4 = RAIZ / "marketing" / "reel-v4" / "video" / "a"
USA = ["quiz.png", "dom1.png", "dom2.png", "dom3.png", "dom4.png", "misiones.png", "resultado.png",
       "logo-alpha.png", "bricolage.woff2", "inter.woff2"]


def main() -> None:
    subprocess.run([sys.executable, str(RAIZ / "marketing" / "reel-v3" / "scripts" / "crop_assets.py")], check=True)
    V4.mkdir(parents=True, exist_ok=True)
    for f in USA:
        shutil.copy(V3 / f, V4 / f)
    if not (V4 / "valeria_cut.png").exists():
        raise SystemExit("Falta video/a/valeria_cut.png: ejecuta scripts/cut_valeria.py con rembg.")
    print(f"recursos del v4 en {V4}")


if __name__ == "__main__":
    main()
