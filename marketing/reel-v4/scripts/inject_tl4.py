"""Mete los tiempos de video/tl4.json en video/reel4.html → video/reel4b.html (lo que se renderiza).

Uso: python3 marketing/reel-v4/scripts/inject_tl4.py
"""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "video"


def main() -> None:
    plantilla = (BASE / "reel4.html").read_text(encoding="utf-8")
    if "/*TL*/null" not in plantilla:
        raise SystemExit("reel4.html no tiene el hueco /*TL*/null")
    tl = json.loads((BASE / "tl4.json").read_text(encoding="utf-8"))
    (BASE / "reel4b.html").write_text(plantilla.replace("/*TL*/null", json.dumps(tl, ensure_ascii=False)), encoding="utf-8")
    print("video/reel4b.html")


if __name__ == "__main__":
    main()
