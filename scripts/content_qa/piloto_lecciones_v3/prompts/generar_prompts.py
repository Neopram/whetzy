"""Genera los prompts por lección y por revisor con rutas absolutas.

    python generar_prompts.py [PAQUETES_DIR]

Escribe `prompts/out/plNN_escritor.md` y `prompts/out/plNN_revisor_rK.md`. No se commitean: son
derivados de las plantillas y de las rutas de esta máquina.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
OUT = AQUI.parent / "out"
PAQUETES = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "AppData/Local/Temp/piloto-v3-paquetes"


def rellena(plantilla: str, valores: dict[str, str]) -> str:
    texto = plantilla
    for clave, valor in valores.items():
        texto = texto.replace("{" + clave + "}", valor)
    return texto


def main() -> None:
    (AQUI / "out").mkdir(exist_ok=True)
    paquetes = json.loads((PAQUETES / "paquetes.json").read_text(encoding="utf-8"))
    escritor = (AQUI / "escritor.md").read_text(encoding="utf-8")
    revisor = (AQUI / "revisor.md").read_text(encoding="utf-8")

    for lid, info in paquetes.items():
        comun = {
            "LECCION_ID": lid,
            "SKILL": info["skill"],
            "CAPITULO": info["capitulo"].rsplit("/", 1)[-1].removesuffix(".rst"),
            "CAPITULO_RST": str(PAQUETES / f"{lid}_capitulo.rst"),
            "FRAGMENTOS": str(PAQUETES / f"{lid}_fragmentos.json"),
            "BANCO": str(PAQUETES / f"{lid}_banco.json"),
            "FIDS": ", ".join(info["fragmentos"]),
            "OUT_LECCION": str(OUT / f"{lid}.json"),
            "OUT_HECHOS": str(OUT / f"{lid}_hechos.json"),
            "REPO": str(REPO),
        }
        (AQUI / "out" / f"{lid}_escritor.md").write_text(
            rellena(escritor, comun), encoding="utf-8"
        )
        for k in (1, 2, 3):
            valores = dict(comun)
            valores["OUT_REVISION"] = str(OUT / f"{lid}.revision-r{k}.json")
            (AQUI / "out" / f"{lid}_revisor_r{k}.md").write_text(
                rellena(revisor, valores), encoding="utf-8"
            )
        print(lid, "escritor + 3 revisores")


if __name__ == "__main__":
    main()
