"""Recorta una hoja de iconos neón (ChatGPT, 2026-10-30) en celdas y guarda cada una como WebP con alfa.

Uso: python scripts/iconos/hoja_a_webp.py HOJA SALIDA nombre1,nombre2,... [--px=160]
     [--generada=AAAA-MM-DD] [--cajas="x0,y0,x1,y1;…"]

Con --cajas no se detectan celdas ni se quita el fondo: se recorta cada caja tal cual, a su
tamaño (portadas de la lámina maestra, arte a sangre que va dentro de una tarjeta).

Por qué WebP y no SVG (53.2, ADR-86 #6): los iconos neón son volumen, cristal y brillo. Vectorizados
con vtracer (hoja_a_svg.py) se posterizan. Aquí el fondo navy se convierte en transparencia con
«color a alfa»: cada píxel C = a·F + (1 − a)·B, con B el fondo medido en el borde de la celda. Se
toma el menor `a` que deja F dentro de [0, 255], así el halo sobrevive como semitransparencia y el
icono se ve igual sobre cualquier fondo oscuro.

Celdas: se detectan solas. Las columnas y filas con algún píxel lejos del fondo son iconos; los
huecos entre ellas, separadores. Los nombres van en orden de lectura, y una celda con nombre «-» se
salta. Si la hoja no tiene tantas celdas como nombres, el script falla: no adivina.

Procedencia: cada WebP lleva en XMP un JSON con herramienta, hoja de origen (ruta y SHA-256),
celda, fecha y términos. La hoja original con su C2PA de OpenAI queda en docs/design/neon/ (lo
cuenta design/iconos/PROCEDENCIA.md, y lo vigila frontend/src/test/iconosPropios.test.tsx).
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image
from scipy import ndimage

UMBRAL_ICONO = 60  # distancia al fondo a partir de la que un píxel es «icono» (para encontrar celdas)
UMBRAL_HALO = 6  # por debajo, ruido del fondo: alfa 0
MARGEN = 0.12  # aire alrededor del icono dentro del cuadrado final, en fracción del lado
TERMINOS = (
    "OpenAI Terms of Use (Europe): el usuario es dueño del Output en la medida que permita la ley; "
    "prohibido presentar el Output como hecho por una persona"
)
RAIZ = Path(__file__).resolve().parents[2]


def _tramos(v: np.ndarray, minimo: int = 15) -> list[tuple[int, int]]:
    """Tramos contiguos de True de longitud ≥ minimo."""
    out, ini = [], None
    for i, x in enumerate(v):
        if x and ini is None:
            ini = i
        elif not x and ini is not None:
            if i - ini >= minimo:
                out.append((ini, i))
            ini = None
    if ini is not None and len(v) - ini >= minimo:
        out.append((ini, len(v)))
    return out


def _cortes(tramos: list[tuple[int, int]], total: int) -> list[tuple[int, int]]:
    """Ventana de cada tramo: hasta la mitad del hueco con sus vecinos (para que entre el halo)."""
    out = []
    for i, (a, b) in enumerate(tramos):
        izq = 0 if i == 0 else (tramos[i - 1][1] + a) // 2
        der = total if i == len(tramos) - 1 else (b + tramos[i + 1][0]) // 2
        out.append((izq, der))
    return out


def celdas(img: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Ventanas (x0, y0, x1, y1) de cada icono, en orden de lectura."""
    borde = np.concatenate([img[:12].reshape(-1, 3), img[-12:].reshape(-1, 3), img[:, :12].reshape(-1, 3), img[:, -12:].reshape(-1, 3)])
    fondo = np.median(borde, 0)
    lejos = np.abs(img - fondo).max(2) > UMBRAL_ICONO
    filas = _cortes(_tramos(lejos.any(1)), img.shape[0])
    out = []
    for y0, y1 in filas:
        franja = lejos[y0:y1]
        for x0, x1 in _cortes(_tramos(franja.any(0)), img.shape[1]):
            out.append((x0, y0, x1, y1))
    return out


def color_a_alfa(celda: np.ndarray) -> np.ndarray:
    """RGB float → RGBA uint8 quitando el fondo (mediana del borde de la celda)."""
    borde = np.concatenate([celda[:6].reshape(-1, 3), celda[-6:].reshape(-1, 3), celda[:, :6].reshape(-1, 3), celda[:, -6:].reshape(-1, 3)])
    b = np.median(borde, 0)
    d = celda - b
    # El fondo navy tiene canales casi a 0 (rojo ≈ 4): un ruido de −2 sería un alfa de 0,5 hacia el
    # negro. Las bajadas pequeñas son ruido de compresión, no color.
    d = np.where((d < 0) & (d > -12), 0.0, d)
    hacia = np.where(d >= 0, 255.0 - b, b)  # cuánto puede alejarse cada canal del fondo
    a = np.clip((np.abs(d) / np.maximum(hacia, 1e-6)).max(2), 0, 1)
    a[np.abs(d).max(2) < UMBRAL_HALO] = 0
    # Las hojas llevan una sombra alrededor de cada icono, más oscura que el fondo. Como alfa
    # sería un halo negro, que sobre el tema claro se ve sucio. Un píxel más oscuro que el fondo
    # solo se queda si está dentro de la silueta del icono (sus partes oscuras de dentro).
    silueta = ndimage.binary_dilation(ndimage.binary_fill_holes(a > 0.6), iterations=2)
    a[(d.max(2) <= 0) & ~silueta] = 0
    f = b + d / np.maximum(a, 1e-6)[..., None]
    rgba = np.dstack([np.clip(f, 0, 255), a * 255]).round().astype(np.uint8)
    rgba[a == 0, :3] = 0
    return rgba


def cuadrado(rgba: np.ndarray, px: int) -> Image.Image:
    """Recorta al contenido (alfa > 0 conectado al mayor objeto y sus vecinos), centra en un
    cuadrado con margen y escala a px."""
    alfa = rgba[..., 3]
    etiquetas, n = ndimage.label(alfa > 8)
    if n == 0:
        raise SystemExit("celda vacía")
    ys, xs = np.nonzero(alfa > 8)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    lado = int(max(y1 - y0, x1 - x0) / (1 - 2 * MARGEN))
    lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    trozo = Image.fromarray(rgba[y0:y1, x0:x1], "RGBA")
    lienzo.paste(trozo, ((lado - (x1 - x0)) // 2, (lado - (y1 - y0)) // 2))
    return lienzo.resize((px, px), Image.LANCZOS)


def xmp(meta: dict[str, object]) -> bytes:
    texto = escape(json.dumps(meta, ensure_ascii=False))
    return (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description xmlns:whetzy="https://whetzy.com/ns/procedencia/">'
        f"<whetzy:procedencia>{texto}</whetzy:procedencia>"
        "</rdf:Description></rdf:RDF></x:xmpmeta>"
    ).encode()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("hoja", type=Path)
    ap.add_argument("salida", type=Path)
    ap.add_argument("nombres")
    ap.add_argument("--px", type=int, default=160)
    ap.add_argument("--generada", default="2026-10-30")
    ap.add_argument("--cajas", help="x0,y0,x1,y1;… — recorte fijo, sin quitar el fondo")
    ap.add_argument("--alfa", action="store_true", help="con --cajas, quita el fondo igual que sin ellas (hojas con rótulo bajo cada pieza)")
    args = ap.parse_args()

    img = np.asarray(Image.open(args.hoja).convert("RGB")).astype(float)
    nombres = args.nombres.split(",")
    cajas = [tuple(int(v) for v in c.split(",")) for c in args.cajas.split(";")] if args.cajas else None
    ventanas = cajas or celdas(img)
    if len(ventanas) != len(nombres):
        raise SystemExit(f"{args.hoja}: {len(ventanas)} celdas y {len(nombres)} nombres")
    sha = hashlib.sha256(args.hoja.read_bytes()).hexdigest()
    hoja_rel = args.hoja.resolve().relative_to(RAIZ).as_posix()
    args.salida.mkdir(parents=True, exist_ok=True)
    for i, ((x0, y0, x1, y1), nombre) in enumerate(zip(ventanas, nombres, strict=True)):
        if nombre == "-":
            continue
        if cajas and not args.alfa:
            icono = Image.fromarray(img[y0:y1, x0:x1].astype(np.uint8), "RGB")
        else:
            icono = cuadrado(color_a_alfa(img[y0:y1, x0:x1]), args.px)
        meta = {
            "generado_con_ia": True,
            "herramienta": "ChatGPT (OpenAI), generación de imágenes",
            "proveedor": "openai",
            "generada": args.generada,
            "hoja": hoja_rel,
            "hoja_sha256": sha,
            "celda": i + 1,
            "c2pa": "la hoja original conserva el manifiesto C2PA de OpenAI",
            "terminos": TERMINOS,
            "procesado": "scripts/iconos/hoja_a_webp.py (" + ("recorte fijo" if cajas and not args.alfa else "color a alfa, recorte") + ", WebP)",
        }
        destino = args.salida / f"{nombre}.webp"
        icono.save(destino, "WEBP", quality=88, method=6, xmp=xmp(meta))
        print(f"{destino}  celda {i + 1}  {destino.stat().st_size} B")


if __name__ == "__main__":
    main()
