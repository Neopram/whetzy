"""Puntúa la prueba de detección G1 (sin modelo).

Entradas:
  --key         key.json de build_set.py (solo aquí se usan las etiquetas)
  --veredictos  carpeta con un JSON por lote: {"reviewer": rol, "lote": n, "bids": [...], "verdicts": [...]}
  --umbrales    umbrales_g1.json (fijados por el dueño; se registra su sha256 en la salida)
  --haiku       roles del voto (3), separados por coma, p. ej. «revisor-1,revisor-2,revisor-3»
  --sonnet      rol de la referencia (1), p. ej. «auditor»

El mapeo rol -> modelo vive FUERA del repo: aquí solo hay roles.

Reglas (fijadas por el dueño el 2026-10-31):
  - Un defecto cuenta si defecto=true y severidad blocker/major. Minor no cuenta.
  - Voto: un ítem se marca si lo marcan >= 2 de los 3 revisores del voto.
  - Detección = marcados / positivas. Se cumple si detección_voto >= ratio_min * detección_sonnet.
  - Falsos positivos = marcados / controles. Se cumple si FP_voto <= FP_sonnet + fp_delta_max.
  - Los controles son «casi limpios» (no confirmados uno a uno): la tasa absoluta se informa, pero el
    criterio es el relativo.
  - G1 verde = las dos condiciones a la vez.
  - Los casi_limpia (solo minor en el banco) no se revisan y no entran en la puntuación.
  - Un ítem sin veredicto cuenta como NO marcado y se informa aparte.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

MARCA = ("blocker", "major")


def cargar_veredictos(carpeta: Path) -> dict[str, dict[str, dict]]:
    """rol -> bid -> veredicto, leyendo cada lote guardado (un JSON por lote)."""
    por_rol: dict[str, dict[str, dict]] = collections.defaultdict(dict)
    for f in sorted(carpeta.rglob("*__lote*.json")):
        lote = json.loads(f.read_text(encoding="utf-8"))
        for v in lote.get("verdicts", []):
            por_rol[lote["reviewer"]][v["bid"]] = v
    return por_rol


def marcado(v: dict | None) -> bool:
    return bool(v) and bool(v.get("defecto")) and v.get("severidad") in MARCA


def puntuar(clave: dict, veredictos: dict[str, dict[str, dict]], umbrales: dict | None,
            haiku: list[str], sonnet: list[str]) -> dict:
    items = clave["items"]
    revisores = list(haiku) + list(sonnet)
    # Solo se revisan positivas y controles; los casi_limpia no van al revisor.
    revisados = [b for b, v in items.items() if v["etiqueta"] != "casi_limpia"]
    sin_veredicto = {r: sum(1 for b in revisados if b not in veredictos.get(r, {})) for r in revisores}

    def bandera(bid: str, r: str) -> bool:
        return marcado(veredictos.get(r, {}).get(bid))

    def voto(bid: str) -> bool:
        return len([r for r in haiku if bandera(bid, r)]) >= 2

    positivas = [b for b, v in items.items() if v["etiqueta"] == "positiva"]
    controles = [b for b, v in items.items() if v["etiqueta"] == "control_casi_limpio"]

    def tasa(conjunto: list[str], f) -> float | None:
        return round(sum(1 for b in conjunto if f(b)) / len(conjunto), 4) if conjunto else None

    res: dict = {
        "revisores": {"voto": haiku, "referencia": sonnet},
        "n": {"positivas": len(positivas), "controles": len(controles), "revisados": len(revisados)},
        "sin_veredicto": sin_veredicto,
        "salvedad": ("Controles «casi limpios»: preguntas de las 11 certificaciones fuera del banco de defectos, "
                     "no confirmadas una a una. La tasa absoluta de falsos positivos sobreestima; el criterio es el relativo."),
    }
    det = {r: tasa(positivas, lambda b, r=r: bandera(b, r)) for r in revisores}
    det["voto"] = tasa(positivas, voto)
    fp = {r: tasa(controles, lambda b, r=r: bandera(b, r)) for r in revisores}
    fp["voto"] = tasa(controles, voto)
    res["deteccion"], res["falsos_positivos"] = det, fp

    tipos = sorted({items[b]["tipo"] for b in positivas})
    res["por_tipo"] = {}
    for t in tipos:
        sub = [b for b in positivas if items[b]["tipo"] == t]
        res["por_tipo"][t] = {"n": len(sub), **{r: tasa(sub, lambda b, r=r: bandera(b, r)) for r in revisores},
                              "voto": tasa(sub, voto)}

    # Lista de «otro» (tipo heurístico no clasificado) con el motivo de la referencia.
    res["otro"] = []
    for b in positivas:
        if items[b]["tipo"] == "otro":
            ref_v = veredictos.get(sonnet[0], {}).get(b) if sonnet else None
            res["otro"].append({"bid": b, "ref": items[b].get("ref"), "origen": items[b].get("origen"),
                                "voto": voto(b), "motivo_referencia": (ref_v or {}).get("motivo")})

    if not clave.get("controles_aportados") or not controles:
        res["g1"] = "NO CONCLUYENTE: faltan controles"
    elif umbrales is None:
        res["g1"] = "NO CONCLUYENTE: faltan umbrales fijados por el dueño"
    elif len(haiku) != 3 or len(sonnet) != 1:
        res["g1"] = "NO CONCLUYENTE: hacen falta 3 revisores de voto y 1 de referencia"
    else:
        det_s = det[sonnet[0]]
        ratio = round(det["voto"] / det_s, 4) if det_s else None
        delta = round(fp["voto"] - fp[sonnet[0]], 4)
        cumple_det = ratio is not None and ratio >= umbrales["ratio_min"]
        cumple_fp = delta <= umbrales["fp_delta_max"]
        res["g1"] = {
            "ratio_deteccion_voto_sobre_referencia": ratio, "cumple_deteccion": cumple_det,
            "delta_fp_voto_menos_referencia": delta, "cumple_fp": cumple_fp,
            "verde": cumple_det and cumple_fp,
        }
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--veredictos", required=True)
    ap.add_argument("--umbrales", required=True)
    ap.add_argument("--haiku", required=True)
    ap.add_argument("--sonnet", required=True)
    a = ap.parse_args()
    clave = json.loads(Path(a.key).read_text(encoding="utf-8"))
    veredictos = cargar_veredictos(Path(a.veredictos))
    raw = Path(a.umbrales).read_bytes()
    umbrales = json.loads(raw)
    umbrales["_sha256"] = hashlib.sha256(raw).hexdigest()
    res = puntuar(clave, veredictos, umbrales,
                  haiku=[x.strip() for x in a.haiku.split(",") if x.strip()],
                  sonnet=[x.strip() for x in a.sonnet.split(",") if x.strip()])
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
