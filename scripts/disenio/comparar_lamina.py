"""Comparación lado a lado lámina ↔ app (ADR-88 #3).

Uso: python scripts/disenio/comparar_lamina.py LAMINA x0 y0 x1 y1 CAPTURA SALIDA
Recorta el teléfono (x0,y0,x1,y1) de la lámina, lo escala a 390 px de ancho y lo
pone a la izquierda de la captura de la app (recortada a la misma altura).
"""
import sys
from PIL import Image

lam, x0, y0, x1, y1, cap, out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6], sys.argv[7]
c = Image.open(lam).convert('RGB').crop((x0, y0, x1, y1))
c = c.resize((390, round(c.height * 390 / c.width)), Image.LANCZOS)
a = Image.open(cap).convert('RGB')
a = a.crop((0, 0, 390, min(a.height, max(c.height, 844))))
o = Image.new('RGB', (800, max(c.height, a.height)), 'white')
o.paste(c, (0, 0))
o.paste(a, (410, 0))
o.save(out)
print(out, o.size)
