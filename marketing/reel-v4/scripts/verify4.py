"""Verificación del reel v4 (Fase D) sobre el MP4 entregado, no sobre los ficheros intermedios.

1. Voz: correlación cruzada de cada toma `tts/kokoro/sN.wav` con el audio del MP4, buscando ±0,5 s
   alrededor de donde la pone tl4.json; informa del desfase medido respecto al vídeo.
2. Subtítulos: en cada escena con voz, cuenta píxeles casi blancos de la franja de subtítulos
   0,12 s antes de que empiece la voz y 0,15 s después; tiene que pasar de apagada a encendida.
3. Fotogramas: uno por escena (mitad de la voz; la escena 1, a 1,5 s) en entregados/fotogramas/.

Uso: python3 marketing/reel-v4/scripts/verify4.py [entregados/whetzy-reel-v4-40s.mp4]
Sale con código 1 si algún desfase supera 1 fotograma (33 ms) o un subtítulo no se enciende.
"""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
SR = 24000
TOL = 1 / 30


def audio_mp4(mp4: Path) -> np.ndarray:
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(out, dtype=np.int16).astype(np.float64) / 32768


def inicio(mp4: Path, tipo: str) -> float:
    """start_time de la primera pista de ese tipo. Decodificar el audio solo lo devuelve desde su primera
    muestra: sin sumar su desfase respecto al vídeo, un audio retrasado entero pasaría (comprobado con un MP4
    mutado 100 ms: medía +21 ms y daba OK)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", f"{tipo}:0", "-show_entries", "stream=start_time",
                          "-of", "csv=p=0", str(mp4)], check=True, capture_output=True, text=True).stdout.strip()
    return float(out)


def toma(n: int) -> np.ndarray:
    with wave.open(str(BASE / "tts" / "kokoro" / f"s{n}.wav")) as w:
        assert w.getframerate() == SR
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768


def fotograma(mp4: Path, t: float) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(1920, 1080, 3)


def blancos(img: np.ndarray, top: int) -> int:
    franja = img[top + 10:top + 100, 100:980].astype(int)
    return int((franja.min(axis=2) > 225).sum())


def main() -> None:
    mp4 = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "entregados" / "whetzy-reel-v4-40s.mp4"
    tl = json.loads((BASE / "video" / "tl4.json").read_text(encoding="utf-8"))
    mezcla = audio_mp4(mp4)
    av = inicio(mp4, "a") - inicio(mp4, "v")  # cuánto empieza el audio después del vídeo
    mal = 0
    print("escena | voz según tl4.json | medida en el MP4 | desfase | subtítulo antes→después (px blancos)")
    for s in tl["segs"]:
        if "start" not in s:
            continue
        v = toma(s["n"])
        a = int((s["start"] - 0.5) * SR)
        trozo = mezcla[a:a + len(v) + SR]
        c = np.correlate(trozo, v, mode="valid")
        medido = (a + int(np.argmax(c))) / SR + av
        desfase = medido - s["start"]
        top = 1300 if s["n"] == 10 else 1400
        antes = blancos(fotograma(mp4, s["voz"][0] - 0.12), top)
        despues = blancos(fotograma(mp4, s["voz"][0] + 0.15), top)
        ok = abs(desfase) <= TOL and despues > 300 and despues > 5 * antes
        mal += not ok
        print(f"{s['n']:>6} | {s['start']:>8.3f} s (habla {s['voz'][0]:.3f}) | {medido:>8.3f} s | "
              f"{desfase * 1000:+6.1f} ms | {antes:>5} → {despues:<5} {'OK' if ok else 'FALLO'}")
    dest = BASE / "entregados" / "fotogramas"
    dest.mkdir(exist_ok=True)
    for s in tl["segs"]:
        t = (s["voz"][0] + s["voz"][1]) / 2 if "voz" in s else 1.5
        f = dest / f"escena-{s['n']:02d}-{t:05.2f}s.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", "-q:v", "3", str(f)],
                       check=True)
        print(f)
    sys.exit(1 if mal else 0)


if __name__ == "__main__":
    main()
