"""Tiempos del reel v4 → video/tl4.json.

Ventanas fijas del guion (40 s), con el reparto que confirmó el dueño el 2026-10-30: la
escena 3 pasa a 6–10 s y la 10 a 34–40 s (sus frases no cabían en 3 y 5 s); 5, 6, 8 y 9
ceden medio segundo cada una. La voz de cada escena arranca 0,25 s después de que empiece
su ventana (0,6 s en la 10, tras el fundido del logo). De cada toma se mide dónde empieza y
acaba la voz y dónde cae la pausa más larga, para cortar el montaje en ella.

Uso: python3 marketing/reel-v4/scripts/build_timeline4.py
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
VENTANAS = {1: (0, 3), 2: (3, 6), 3: (6, 10), 4: (10, 14), 5: (14, 17.5), 6: (17.5, 21),
            7: (21, 26), 8: (26, 30.5), 9: (30.5, 34), 10: (34, 40)}
TOTAL = 40.0
UMBRAL = 0.02  # amplitud a partir de la que hay voz


def medir(ruta: Path) -> dict:
    with wave.open(str(ruta)) as w:
        sr = w.getframerate()
        x = np.abs(np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768)
    hay = x > UMBRAL
    idx = np.where(hay)[0]
    ini, fin = idx[0] / sr, idx[-1] / sr
    # Pausa: el tramo más largo sin voz entre el inicio y el final (ventanas de 20 ms).
    paso = int(sr * 0.02)
    activo = [hay[i:i + paso].any() for i in range(idx[0], idx[-1], paso)]
    mejor, actual, mejor_fin = 0, 0, 0
    for k, a in enumerate(activo):
        actual = 0 if a else actual + 1
        if actual > mejor:
            mejor, mejor_fin = actual, k
    pausa = None
    if mejor * 0.02 >= 0.3:
        pausa = ini + (mejor_fin - mejor / 2) * 0.02
    return {"dur": len(x) / sr, "ini": ini, "fin": fin, "pausa": pausa}


def main() -> None:
    lineas = (BASE / "tts" / "guion4.txt").read_text(encoding="utf-8").splitlines()
    segs = []
    for n in range(1, 11):
        a, b = VENTANAS[n]
        seg = {"n": n, "win": [a, b], "text": lineas[n - 1].replace("[pausa]", "").replace("  ", " ").strip(),
               "partes": [x.strip() for x in lineas[n - 1].split("[pausa]") if x.strip()]}
        wav = BASE / "tts" / "kokoro" / f"s{n}.wav"
        if seg["text"] and wav.exists():
            m = medir(wav)
            start = a + (0.6 if n == 10 else 0.25) - m["ini"]
            seg.update({"start": round(start, 3), "dur": round(m["dur"], 3),
                        "voz": [round(start + m["ini"], 3), round(start + m["fin"], 3)],
                        "pausa": round(start + m["pausa"], 3) if m["pausa"] else None})
            if seg["voz"][1] > b - 0.05:
                raise SystemExit(f"La voz de la escena {n} acaba en {seg['voz'][1]} s y su ventana en {b} s")
        segs.append(seg)
    clip = BASE / "video" / "clip"
    frames = len(list(clip.glob("*.jpg"))) if clip.exists() else 0
    out = {"total": TOTAL, "segs": segs, "clip_frames": frames}
    (BASE / "video" / "tl4.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in segs:
        print(s["n"], s["win"], s.get("voz"), s.get("pausa"))
    print(f"video/tl4.json · clip: {frames} fotogramas")


if __name__ == "__main__":
    main()
