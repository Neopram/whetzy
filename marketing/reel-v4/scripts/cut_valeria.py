"""Recorta a Valeria del fondo blanco → video/a/valeria_cut.png (con transparencia).

Parte de video/a/valeria.webp (1333×2000, plano entero sobre blanco, generado por el dueño).
Se queda solo con lo que hay por encima de y=900: la marca de agua de la herramienta de
origen («Open…») ocupa y≈935–1040 y no puede salir en el vídeo. El fondo se quita con
rembg (MIT); la cara no se toca: ni deformación ni filtro, solo el recorte.

Corre en el entorno de Python 3.12 (rembg + onnxruntime):
  ~/.cache/whetzy/venv-tts312/bin/python marketing/reel-v4/scripts/cut_valeria.py [modelo]
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

A = Path(__file__).resolve().parents[1] / "video" / "a"
CORTE_Y = 900  # por encima de la marca de agua


def main() -> None:
    from rembg import new_session, remove

    modelo = sys.argv[1] if len(sys.argv) > 1 else "isnet-general-use"
    im = Image.open(A / "valeria.webp").convert("RGB").crop((0, 0, 1333, CORTE_Y))
    out = remove(im, session=new_session(modelo), alpha_matting=True,
                 alpha_matting_foreground_threshold=240, alpha_matting_background_threshold=15)
    out.crop(out.getbbox()).save(A / "valeria_cut.png")
    print(A / "valeria_cut.png", out.size, modelo)


if __name__ == "__main__":
    main()
