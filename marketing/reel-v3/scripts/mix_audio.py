"""Mezcla la pista del reel v3 → video/audio3.wav (48 kHz, estéreo).

- Voz: las frases de tts/ en sus tiempos de video/tl3.json, con el pico a 0,70.
- Colchón: acordes La m – Fa – Do – Sol de 6,7 s con fundidos cruzados y vibrato lento,
  unos 15 dB por debajo de la voz; entra y sale con fundido.
- Golpes: un golpe grave (55→38 Hz) en cada cambio de escena y un barrido de ruido antes.
El ruido usa una semilla fija (7): con las mismas tomas de voz, el resultado es idéntico.

Uso: python3 marketing/reel-v3/scripts/mix_audio.py
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
SR = 48000


def leer(f: Path) -> np.ndarray:
    with wave.open(str(f)) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    t_new = np.arange(int(len(x) * SR / sr)) / SR
    return np.interp(t_new, np.arange(len(x)) / sr, x)


def main() -> None:
    tl = json.loads((BASE / "video" / "tl3.json").read_text(encoding="utf-8"))
    n = int(tl["total"] * SR)

    vo = np.zeros(n)
    for i, s in enumerate(tl["segs"], 1):
        x = leer(BASE / "tts" / f"l{i}.wav")
        a = int(s["start"] * SR)
        vo[a:a + len(x)] += x[:n - a]
    vo *= 0.70 / np.max(np.abs(vo))
    t = np.arange(n) / SR

    acordes = [[110, 164.81, 220, 261.63], [87.31, 174.61, 220, 261.63],
               [130.81, 196, 261.63, 329.63], [98, 146.83, 196, 246.94]]
    largo = 6.7
    pad = np.zeros(n)
    for k in range(int(np.ceil(tl["total"] / largo)) + 1):
        acorde, a = acordes[k % 4], k * largo
        env = np.clip((t - (a - 1.2)) / 1.2, 0, 1) * np.clip(((a + largo + 1.2) - t) / 1.2, 0, 1)
        for j, f in enumerate(acorde):
            pad += env * (np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * .15 * t + j))
                          + .5 * np.sin(2 * np.pi * f * 1.003 * t)) / (1 + j * .4)
    pad *= 0.10 / np.max(np.abs(pad))
    pad *= np.clip(t / 2.5, 0, 1) * np.clip((tl["total"] - t) / 2.0, 0, 1)

    golpes = np.zeros(n)
    rng = np.random.default_rng(7)
    for s in tl["segs"][1:] + [{"start": tl["segs"][-1]["start"]}]:
        a = int((s["start"] - 0.08) * SR)
        m = int(.45 * SR)
        if a + m > n:
            continue
        tt = np.arange(m) / SR
        f = 55 * np.exp(-tt * 2.5) + 38
        golpes[a:a + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7) * 0.55
        m2 = int(.35 * SR)
        b = a - m2
        if b > 0:
            ruido = rng.standard_normal(m2)
            ruido = np.diff(np.concatenate([[0], ruido]))  # paso alto sencillo
            golpes[b:a] += ruido * np.linspace(0, 1, m2) ** 2 * 0.05

    mezcla = vo + pad + golpes
    mezcla /= max(1.0, np.max(np.abs(mezcla)) / 0.92)
    estereo = np.stack([mezcla, mezcla], 1)
    with wave.open(str(BASE / "video" / "audio3.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((estereo * 32767).astype(np.int16).tobytes())
    print(f"video/audio3.wav: {n / SR:.2f} s")


if __name__ == "__main__":
    main()
