"""Mete los tiempos de video/tl3.json en video/reel3.html → video/reel3b.html (lo que se renderiza).

Uso: python3 marketing/reel-v3/scripts/inject_tl.py
"""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "video"


def main() -> None:
    plantilla = (BASE / "reel3.html").read_text(encoding="utf-8")
    if "/*TL*/null" not in plantilla:
        raise SystemExit("reel3.html no tiene el hueco /*TL*/null")
    tl = json.loads((BASE / "tl3.json").read_text(encoding="utf-8"))
    (BASE / "reel3b.html").write_text(plantilla.replace("/*TL*/null", json.dumps(tl, ensure_ascii=False)), encoding="utf-8")
    print("video/reel3b.html")


if __name__ == "__main__":
    main()
