"""Corta un capítulo .rst de Doc/tutorial en secciones por encabezado.

    python cortar.py FICHERO.rst  → imprime id, palabras y encabezado de cada sección
    python cortar.py FICHERO.rst --json SALIDA.json

Un encabezado rst es una línea de texto seguida de una línea de subrayado con =-~^*#"
de al menos su longitud. Cada sección lleva el texto hasta el siguiente encabezado.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SUB = re.compile(r'^([=\-~^*#"+])\1{2,}\s*$')


def cortar(texto: str) -> list[dict]:
    lineas = texto.splitlines()
    heads: list[tuple[int, str]] = []
    for i in range(1, len(lineas)):
        if SUB.match(lineas[i]) and lineas[i - 1].strip() and not SUB.match(lineas[i - 1]) \
                and len(lineas[i].strip()) >= len(lineas[i - 1].strip()):
            heads.append((i - 1, lineas[i - 1].strip()))
    out = []
    for n, (ini, titulo) in enumerate(heads):
        fin = heads[n + 1][0] if n + 1 < len(heads) else len(lineas)
        cuerpo = "\n".join(lineas[ini:fin]).strip()
        out.append({"fid": f"f{n + 1:02d}", "encabezado": titulo, "palabras": len(cuerpo.split()), "texto": cuerpo})
    return out


if __name__ == "__main__":
    f = Path(sys.argv[1])
    secs = cortar(f.read_text(encoding="utf-8"))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(secs, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        for s in secs:
            print(s["fid"], s["palabras"], s["encabezado"])
