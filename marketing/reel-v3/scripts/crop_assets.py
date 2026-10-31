"""Recorta de las maquetas neón las pantallas, portadas y piezas que usan los reels.

Lee `docs/design/neon/*.png` y el logo oficial (`design/brand/whetzy-logo-dark.png`) y
escribe en `marketing/reel-v3/video/a/`. Las coordenadas se midieron sobre una cuadrícula
de 50 px encima de cada maqueta (sesión dreamy-faraday, 2026-10-30). Las fuentes salen de
`frontend/node_modules/@fontsource-variable` (OFL-1.1): hace falta `npm ci` en `frontend/`.

Uso: python3 marketing/reel-v3/scripts/crop_assets.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[3]
NEON = RAIZ / "docs" / "design" / "neon"
SALIDA = RAIZ / "marketing" / "reel-v3" / "video" / "a"

# maqueta → [(nombre, caja (izq, arriba, der, abajo))]
RECORTES = {
    "00-maestra-hoy-rutas-practicar-quiz.png": [
        ("hoy", (18, 18, 340, 730)),
        ("rutas", (352, 18, 652, 730)),
        ("quiz", (972, 18, 1280, 730)),
        ("cover-python", (20, 748, 432, 1178)),
        ("cover-cloud", (446, 748, 850, 1178)),
        ("cover-shield", (862, 748, 1276, 1178)),
    ],
    "01-lamina1-nucleo.png": [
        ("camino", (412, 32, 750, 592)),
        ("dom-head", (38, 630, 750, 725)),
        ("dom1", (64, 750, 390, 842)),
        ("dom2", (400, 750, 726, 842)),
        ("dom3", (64, 848, 390, 940)),
        ("dom4", (400, 848, 726, 940)),
        ("misiones", (805, 728, 1485, 948)),
    ],
    "02-lamina2-quiz.png": [
        ("leccion", (48, 38, 378, 525)),
        ("acierto", (410, 38, 746, 525)),
        ("fallo", (790, 38, 1126, 525)),
    ],
    "03-lamina3-certificacion.png": [
        ("simulacro", (405, 215, 757, 872)),
        ("resultado", (1188, 262, 1677, 418)),
    ],
    "20-piezas-decorativas.png": [
        ("cubo1", (110, 100, 300, 290)),
        ("cubos5", (470, 380, 720, 620)),
        ("bloque", (90, 680, 320, 900)),
    ],
}


def sin_fondo(im: Image.Image, fondo: tuple[int, int, int], umbral: int, borde: int = 0) -> Image.Image:
    """Convierte el fondo liso en transparencia y deshace la mezcla del color con él.

    `umbral` es la distancia por canal a la que un píxel ya es opaco del todo; `borde`
    desvanece las orillas de la celda para que no quede el corte del recorte.
    """
    px = im.load()
    w, h = im.size
    out = Image.new("RGBA", (w, h))
    po = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = max(abs(r - fondo[0]), abs(g - fondo[1]), abs(b - fondo[2]))
            a = min(255, int(d * 255 / umbral))
            if borde:
                e = min(x, y, w - 1 - x, h - 1 - y)
                a = int(a * min(1, e / borde))
            if a == 0:
                po[x, y] = (0, 0, 0, 0)
                continue
            f = a / 255
            c = [min(255, max(0, int((v - bc * (1 - f)) / f))) for v, bc in zip((r, g, b), fondo)]
            po[x, y] = (c[0], c[1], c[2], a)
    return out


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    for maqueta, cajas in RECORTES.items():
        im = Image.open(NEON / maqueta).convert("RGB")
        for nombre, caja in cajas:
            im.crop(caja).save(SALIDA / f"{nombre}.png")

    # Logo oficial: su fondo (#0A0E1A) pasa a transparente y se recorta a lo que se ve.
    shutil.copy(RAIZ / "design" / "brand" / "whetzy-logo-dark.png", SALIDA / "logo.png")
    logo = sin_fondo(Image.open(SALIDA / "logo.png").convert("RGB"), (10, 14, 26), 70)
    logo.crop(logo.getbbox()).save(SALIDA / "logo-alpha.png")

    # Cubos y bloque: el fondo de la hoja de piezas es el color de su esquina.
    for nombre in ("cubo1", "cubos5", "bloque"):
        im = Image.open(SALIDA / f"{nombre}.png").convert("RGB")
        sin_fondo(im, im.getpixel((2, 2)), 90, borde=18).save(SALIDA / f"{nombre}-alpha.png")

    fuentes = RAIZ / "frontend" / "node_modules" / "@fontsource-variable"
    for paquete, fichero, destino in (
        ("bricolage-grotesque", "bricolage-grotesque-latin-wght-normal.woff2", "bricolage.woff2"),
        ("inter", "inter-latin-wght-normal.woff2", "inter.woff2"),
    ):
        origen = fuentes / paquete / "files" / fichero
        if not origen.exists():
            raise SystemExit(f"Falta {origen}: ejecuta `npm ci` en frontend/ antes.")
        shutil.copy(origen, SALIDA / destino)
    print(f"recortes en {SALIDA}")


if __name__ == "__main__":
    main()
