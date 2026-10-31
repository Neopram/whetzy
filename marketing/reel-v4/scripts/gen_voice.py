"""Locución del reel v4 con uno de tres motores: edge-tts, Kokoro o XTTS-v2.

Lee `tts/guion4.txt` (una escena por línea; la línea vacía es una escena sin voz) y escribe
`tts/<motor>/s<N>.wav`. «[pausa]» se convierte en 0,45 s de silencio real: los motores no
garantizan respetar una pausa escrita. Velocidad 0,9 en los tres.

edge-tts corre con el Python del sistema. Kokoro y XTTS-v2 necesitan Python 3.12 (misaki ≥ 0.7.5
exige <3.13; coqui-tts necesita torchaudio, que no existe para torch 2.15): un entorno aparte,
fuera del repo, con `uv venv -p 3.12 ~/.cache/whetzy/venv-tts312` y, dentro, torch y torchaudio
2.8.0 (CPU), `kokoro` y `coqui-tts`. espeak-ng del sistema para Kokoro.

Uso:
  python3 marketing/reel-v4/scripts/gen_voice.py edge   --escenas 2,3
  python3 marketing/reel-v4/scripts/gen_voice.py kokoro --escenas 2,3
  python3 marketing/reel-v4/scripts/gen_voice.py xtts   --escenas 2,3
  (sin --escenas: todas las que tienen voz)
"""

from __future__ import annotations

import argparse
import asyncio
import os
import ssl
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[1]
SR = 24000
PAUSA = 0.45
VELOCIDAD = 0.9

# Voz femenina en español latino neutro, por motor.
VOCES = {
    "edge": "es-MX-DaliaNeural",
    "kokoro": "ef_dora",
    "xtts": "Ana Florence",
}


def guardar(ruta: Path, audio: np.ndarray, sr: int = SR) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def a_mono_sr(ruta: Path) -> np.ndarray:
    """Cualquier audio → mono float a SR, con ffmpeg (edge-tts entrega MP3)."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(out, dtype=np.int16).astype(np.float32) / 32768


def edge(trozo: str) -> np.ndarray:
    import edge_tts
    import edge_tts.communicate as com_mod

    # edge-tts fija su contexto TLS con certifi e ignora SSL_CERT_FILE. Detrás de un proxy
    # que inspecciona TLS hay que darle ese almacén; la verificación sigue activa.
    if os.environ.get("SSL_CERT_FILE"):
        com_mod._SSL_CTX = ssl.create_default_context(cafile=os.environ["SSL_CERT_FILE"])
    with tempfile.TemporaryDirectory() as d:
        mp3 = Path(d) / "t.mp3"
        com = edge_tts.Communicate(trozo, VOCES["edge"], rate=f"{round((VELOCIDAD - 1) * 100):+d}%")
        asyncio.run(com.save(str(mp3)))
        return a_mono_sr(mp3)


_kokoro = None


def kokoro(trozo: str) -> np.ndarray:
    global _kokoro
    from kokoro import KPipeline

    if _kokoro is None:
        from misaki import espeak

        _kokoro = KPipeline(lang_code="e")  # «e» = español
        # Por defecto Kokoro fonetiza con espeak «es» (España: «certificación» con θ).
        # «es-419» da el seseo latinoamericano que pide el guion.
        _kokoro.g2p = espeak.EspeakG2P(language="es-419")
    partes = [np.asarray(audio) for _, _, audio in _kokoro(trozo, voice=VOCES["kokoro"], speed=VELOCIDAD)]
    return np.concatenate(partes).astype(np.float32)


_xtts = None


def xtts(trozo: str) -> np.ndarray:
    global _xtts
    from TTS.api import TTS

    if _xtts is None:
        _xtts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
    wav = _xtts.tts(text=trozo, speaker=VOCES["xtts"], language="es", speed=VELOCIDAD)
    return np.asarray(wav, dtype=np.float32)


MOTORES = {"edge": edge, "kokoro": kokoro, "xtts": xtts}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("motor", choices=MOTORES)
    ap.add_argument("--escenas", help="p. ej. 2,3; por defecto, todas")
    args = ap.parse_args()

    lineas = (BASE / "tts" / "guion4.txt").read_text(encoding="utf-8").splitlines()
    elegidas = {int(x) for x in args.escenas.split(",")} if args.escenas else None
    sintetizar = MOTORES[args.motor]
    for n, linea in enumerate(lineas, 1):
        if not linea.strip() or (elegidas and n not in elegidas):
            continue
        piezas = []
        for i, trozo in enumerate(t.strip() for t in linea.split("[pausa]")):
            if i:
                piezas.append(np.zeros(int(PAUSA * SR), dtype=np.float32))
            piezas.append(sintetizar(trozo))
        audio = np.concatenate(piezas)
        audio *= 0.89 / max(1e-6, float(np.max(np.abs(audio))))
        ruta = BASE / "tts" / args.motor / f"s{n}.wav"
        guardar(ruta, audio)
        print(f"{ruta}  {len(audio) / SR:.2f} s")


if __name__ == "__main__":
    main()
