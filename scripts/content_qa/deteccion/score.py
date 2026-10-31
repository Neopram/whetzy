"""Puntúa la prueba de detección G1 (sin modelo). Lee la clave de build_set.py y los veredictos.

Entradas:
  --key      key.json de build_set.py (solo aquí se usan las etiquetas)
  --veredictos  JSON con la salida de g1_revision.js: [{reviewer, model, lote, bids, out: {verdicts}}]
  --umbrales    JSON fijado por el dueño ANTES de la prueba: {"ratio_min": x, "fp_max": y}

Reglas:
  - Un defecto cuenta si defecto=true y severidad blocker/major (minor no cuenta).
  - Voto Haiku: un ítem se marca si lo marcan >= 2 de los 3 revisores Haiku.
  - Detección = marcados / positivas. Falsos positivos = marcados / limpias (casi_limpia aparte).
  - Un ítem sin veredicto cuenta como NO marcado y se informa aparte (no se esconde).
  - G1 solo da veredicto con controles limpios aportados y umbrales. Si falta cualquiera: NO CONCLUYENTE.

Uso: python score.py --key K --veredictos V --umbrales U
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

MARCA = ("blocker", "major")


def cargar_veredictos(ruta: Path) -> dict[str, dict[str, dict]]:
    """reviewer -> bid -> veredicto. Un bid aparece en un solo lote por revisor."""
    por_rev: dict[str, dict[str, dict]] = collections.defaultdict(dict)
    for lote in json.loads(ruta.read_text(encoding="utf-8")):
        if not lote or not lote.get("out"):
            continue
        for v in lote["out"].get("verdicts", []):
            por_rev[lote["reviewer"]][v["bid"]] = v
    return por_rev


def marcado(v: dict | None) -> bool:
    return bool(v) and bool(v.get("defecto")) and v.get("severidad") in MARCA


def puntuar(clave: dict, veredictos: dict[str, dict[str, dict]], umbrales: dict | None) -> dict:
    items = clave["items"]
    revisores = sorted(veredictos)
    haiku = [r for r in revisores if r.lower().startswith("haiku")]
    sonnet = [r for r in revisores if r.lower().startswith("sonnet")]
    sin_veredicto = {r: 0 for r in revisores}
    for bid in items:
        for r in revisores:
            if bid not in veredictos[r]:
                sin_veredicto[r] += 1

    def bandera(bid: str, r: str) -> bool:
        return marcado(veredictos[r].get(bid))

    def voto(bid: str) -> bool:
        return len([r for r in haiku if bandera(bid, r)]) >= 2 if len(haiku) >= 3 else False

    res: dict = {"sin_veredicto": sin_veredicto, "revisores": revisores, "haiku": haiku, "sonnet": sonnet}
    positivas = [b for b, v in items.items() if v["etiqueta"] == "positiva"]
    # «control_casi_limpio»: preguntas CONFIRMADAS por §7 que no son limpias de verdad (salvedad).
    limpias = [b for b, v in items.items() if v["etiqueta"] in ("limpia", "control_casi_limpio")]
    casi = [b for b, v in items.items() if v["etiqueta"] == "casi_limpia"]
    res["n"] = {"positivas": len(positivas), "limpias": len(limpias), "casi_limpias": len(casi)}
    res["salvedad"] = ("Controles «casi limpios»: preguntas de las 11 certificaciones fuera del banco de defectos. No verifiqué pregunta a pregunta que cada una esté CONFIRMADA por §7, y un §7 no garantiza ausencia de defectos. Los falsos positivos son una cota, no una medida de precisión.")

    def tasa(conjunto: list[str], f) -> float | None:
        return round(sum(1 for b in conjunto if f(b)) / len(conjunto), 4) if conjunto else None

    res["deteccion"] = {r: tasa(positivas, lambda b, r=r: bandera(b, r)) for r in revisores}
    res["deteccion"]["voto_haiku"] = tasa(positivas, voto)
    res["falsos_positivos"] = {r: tasa(limpias, lambda b, r=r: bandera(b, r)) for r in revisores}
    res["falsos_positivos"]["voto_haiku"] = tasa(limpias, voto)
    res["casi_limpias_marcadas"] = {r: tasa(casi, lambda b, r=r: bandera(b, r)) for r in revisores}

    tipos = sorted({items[b]["tipo"] for b in positivas})
    res["por_tipo"] = {}
    for t in tipos:
        sub = [b for b in positivas if items[b]["tipo"] == t]
        res["por_tipo"][t] = {
            "n": len(sub),
            **{r: tasa(sub, lambda b, r=r: bandera(b, r)) for r in revisores},
            "voto_haiku": tasa(sub, voto),
        }

    # G1 solo con controles limpios y umbrales fijados antes de correr.
    if not clave.get("controles_aportados") or not limpias:
        res["g1"] = "NO CONCLUYENTE: faltan controles limpios (sin ellos no hay falsos positivos que medir)"
    elif umbrales is None:
        res["g1"] = "NO CONCLUYENTE: faltan umbrales fijados por el dueño"
    elif not haiku or not sonnet:
        res["g1"] = "NO CONCLUYENTE: hacen falta revisores Haiku (3) y Sonnet (1)"
    else:
        det_s = res["deteccion"][sonnet[0]]
        ratio = round(res["deteccion"]["voto_haiku"] / det_s, 4) if det_s else None
        ok = ratio is not None and ratio >= umbrales["ratio_min"] and res["falsos_positivos"]["voto_haiku"] <= umbrales["fp_max"]
        res["g1"] = {"ratio_haiku_sobre_sonnet": ratio, "pasa": ok}
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--veredictos", required=True)
    ap.add_argument("--umbrales")
    a = ap.parse_args()
    clave = json.loads(Path(a.key).read_text(encoding="utf-8"))
    veredictos = cargar_veredictos(Path(a.veredictos))
    umbrales = None
    if a.umbrales:
        raw = Path(a.umbrales).read_bytes()
        umbrales = json.loads(raw)
        umbrales["_sha256"] = hashlib.sha256(raw).hexdigest()
    res = puntuar(clave, veredictos, umbrales)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
