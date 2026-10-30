"""Calcula cuándo suena cada frase de la locución → video/tl3.json.

La escena i del vídeo empieza con la frase i, así que los tiempos del vídeo salen de aquí.
Medio segundo de entrada, 0,38 s entre frases y 2,6 s de cierre tras la última.

Uso: python3 marketing/reel-v3/scripts/build_timeline.py
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def main() -> None:
    lineas = [l.strip() for l in (BASE / "tts" / "guion.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    t = 0.5
    segs = []
    for i, texto in enumerate(lineas, 1):
        with wave.open(str(BASE / "tts" / f"l{i}.wav")) as w:
            d = w.getnframes() / w.getframerate()
        segs.append({"start": round(t, 3), "dur": round(d, 3), "text": texto})
        t += d + 0.38
    total = round(segs[-1]["start"] + segs[-1]["dur"] + 2.6, 2)
    with open(BASE / "video" / "tl3.json", "w", encoding="utf-8") as f:
        json.dump({"segs": segs, "total": total}, f, ensure_ascii=False, indent=1)
    print(f"video/tl3.json: {len(segs)} frases, {total} s")


if __name__ == "__main__":
    main()
