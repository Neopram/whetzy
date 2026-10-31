"""Mezcla del reel v4 → video/audio4.wav (40 s) y video/audio4_corte.wav (15 s). 48 kHz estéreo.

- Escenas 1–3: solo ambiente de biblioteca (ruido rosa muy bajo, paso bajo), sin música.
- Escena 3: clic del móvil al apagarse la pantalla, justo después de la frase.
- Escena 4: golpe grave sordo al entrar; desde ahí, música: drone grave + piano minimalista
  sintetizado (La m – Fa – Do – Sol), que se aparta bajo la voz y sube en la escena 8.
- Escena 9: campanilla de notificación.
- Escena 10: corte seco a silencio; solo la voz.
Todo es síntesis propia con semilla fija (7): sin muestras de terceros, resultado reproducible.

Uso: python3 marketing/reel-v4/scripts/mix_audio4.py
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
SR = 48000
# Corte de 15 s: escenas 2, 3, 5 y 10 (tramos de la versión de 40 s, en orden).
CORTE = [(3.0, 5.4), (6.0, 9.6), (14.0, 17.0), (34.0, 40.0)]


def leer(f: Path) -> np.ndarray:
    with wave.open(str(f)) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    return np.interp(np.arange(int(len(x) * SR / sr)) / SR, np.arange(len(x)) / sr, x)


def env_exp(n: int, decay: float) -> np.ndarray:
    return np.exp(-np.arange(n) / SR * decay)


def nota_piano(f: float, dur: float) -> np.ndarray:
    """Piano sintético: parciales con caída exponencial y ataque corto."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k, (amp, dec) in enumerate([(1, 2.2), (.45, 3.0), (.25, 4.2), (.12, 5.5), (.06, 7)], 1):
        s += amp * np.sin(2 * np.pi * f * k * 1.0008 ** k * t) * np.exp(-t * dec)
    return s * np.clip(t / 0.004, 0, 1)


def poner(dst: np.ndarray, src: np.ndarray, t: float, g: float = 1.0) -> None:
    a = int(t * SR)
    b = min(len(dst), a + len(src))
    if b > a:
        dst[a:b] += src[:b - a] * g


def main() -> None:
    tl = json.loads((BASE / "video" / "tl4.json").read_text(encoding="utf-8"))
    total = tl["total"]
    n = int(total * SR)
    t = np.arange(n) / SR
    segs = {s["n"]: s for s in tl["segs"]}
    rng = np.random.default_rng(7)

    # Voz
    vo = np.zeros(n)
    for s in tl["segs"]:
        if "start" in s:
            poner(vo, leer(BASE / "tts" / "kokoro" / f"s{s['n']}.wav"), s["start"])
    vo *= 0.72 / np.max(np.abs(vo))
    # Envolvente de la voz (para apartar la música cuando habla)
    k = int(0.15 * SR)
    voz_env = np.convolve(np.abs(vo), np.ones(k) / k, mode="same")
    duck = 1 - 0.45 * np.clip(voz_env / 0.05, 0, 1)

    # Ambiente de biblioteca: ruido rosa (filtro de Voss simplificado) con paso bajo, 0–10,8 s
    blanco = rng.standard_normal(n)
    rosa = np.zeros(n)
    for c in (0.99765, 0.963, 0.57):  # tres polos de un filtro rosa clásico
        y = np.zeros(n)
        acc = 0.0
        for i in range(0, n, 4800):  # por bloques, para que sea rápido
            seg = blanco[i:i + 4800]
            out = np.empty_like(seg)
            for j, v in enumerate(seg):
                acc = c * acc + (1 - c) * v
                out[j] = acc
            y[i:i + 4800] = out
        rosa += y
    rosa /= np.max(np.abs(rosa))
    amb = rosa * 0.018 * np.clip(t / 1.0, 0, 1) * np.clip((10.8 - t) / 0.8, 0, 1)

    # Efectos
    sfx = np.zeros(n)
    clic_t = segs[3]["voz"][1] + 0.18  # se apaga la pantalla tras «se cierra»
    m = int(0.03 * SR)
    clic = rng.standard_normal(m) * env_exp(m, 260) * 0.35 + np.sin(2 * np.pi * 2200 * np.arange(m) / SR) * env_exp(m, 300) * 0.25
    poner(sfx, clic, clic_t)
    m = int(0.9 * SR)
    tt = np.arange(m) / SR
    golpe = np.sin(2 * np.pi * np.cumsum(48 * np.exp(-tt * 3) + 30) / SR) * np.exp(-tt * 4.5) * 0.85
    golpe += np.convolve(rng.standard_normal(m), np.ones(60) / 60, mode="same") * np.exp(-tt * 9) * 0.6
    poner(sfx, golpe, segs[4]["win"][0])
    m = int(1.6 * SR)
    tt = np.arange(m) / SR
    campana = (np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt * 5) + 0.6 * np.sin(2 * np.pi * 1975.5 * tt) * np.exp(-tt * 6.5))
    campana2 = (np.sin(2 * np.pi * 1975.5 * tt) * np.exp(-tt * 5))
    noti_t = segs[9]["win"][0] + 0.35
    poner(sfx, campana * 0.22, noti_t)
    poner(sfx, campana2 * 0.16, noti_t + 0.14)

    # Música desde la escena 4 hasta el inicio de la 10 (corte seco)
    ini, fin = segs[4]["win"][0], segs[10]["win"][0]
    mus = np.zeros(n)
    acordes = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    graves = [55.0, 43.65, 65.41, 49.0]
    paso = 2.4  # un acorde cada 2,4 s
    k = 0
    while ini + k * paso < fin:
        a = ini + k * paso
        acorde, grave = acordes[k % 4], graves[k % 4]
        sube = 1.0 + 0.9 * np.clip((a - segs[8]["win"][0]) / 2.0, 0, 1) * (a < segs[9]["win"][1])
        for j, f in enumerate([acorde[0], acorde[1], acorde[2], acorde[1]]):  # arpegio
            poner(mus, nota_piano(f, 2.2), a + j * 0.6, 0.11 * sube)
        if a >= segs[8]["win"][0]:  # en la 8 entra la octava alta
            poner(mus, nota_piano(acorde[2] * 2, 2.0), a + 0.3, 0.05 * sube)
        dron = np.arange(int(paso * SR)) / SR
        d = (np.sin(2 * np.pi * grave * dron) + 0.5 * np.sin(2 * np.pi * grave * 2.003 * dron)) * 0.06 * sube
        poner(mus, d * np.clip(dron / 0.4, 0, 1) * np.clip((paso + 0.4 - dron) / 0.4, 0, 1), a)
        k += 1
    mus[t >= fin] = 0.0  # corte seco a silencio
    mus *= np.clip((t - ini) / 0.6, 0, 1)

    mezcla = vo + amb + sfx + mus * duck
    mezcla /= max(1.0, np.max(np.abs(mezcla)) / 0.92)
    escribir(BASE / "video" / "audio4.wav", mezcla)

    # Corte de 15 s: los mismos tramos, unidos con fundidos de 15 ms.
    f = int(0.015 * SR)
    partes = []
    for a, b in CORTE:
        p = mezcla[int(a * SR):int(b * SR)].copy()
        p[:f] *= np.linspace(0, 1, f)
        p[-f:] *= np.linspace(1, 0, f)
        partes.append(p)
    escribir(BASE / "video" / "audio4_corte.wav", np.concatenate(partes))
    print(f"video/audio4.wav {total:.2f} s · video/audio4_corte.wav {sum(b - a for a, b in CORTE):.2f} s")


def escribir(ruta: Path, x: np.ndarray) -> None:
    st = np.stack([x, x], 1)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    main()
