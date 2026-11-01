"""La puntuación de la prueba de detección G1 cuenta bien y aplica la regla fijada (ADR-90).

Datos sintéticos: no hay modelos ni banco aquí. Ver scripts/content_qa/deteccion/.
Regla: detección_voto >= 0,90 * detección_referencia y FP_voto <= FP_referencia + 0,03.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "content_qa" / "deteccion"))

import score

VOTO = ["revisor-1", "revisor-2", "revisor-3"]
REF = ["auditor"]
UMBRAL = {"ratio_min": 0.90, "fp_delta_max": 0.03}


def _clave(controles: bool, etiqueta_control: str = "control_casi_limpio") -> dict:
    items = {
        "p1": {"etiqueta": "positiva", "tipo": "plantilla", "ref": "x1"},
        "p2": {"etiqueta": "positiva", "tipo": "gemela", "ref": "x2"},
        "p3": {"etiqueta": "positiva", "tipo": "otro", "ref": "x3"},
        "l1": {"etiqueta": etiqueta_control, "tipo": "ninguno", "ref": "c1"},
        "c1": {"etiqueta": "casi_limpia", "tipo": "ninguno", "ref": "c2"},
    }
    return {"controles_aportados": controles, "items": items}


def _v(bid: str, defecto: bool, sev: str = "major") -> dict:
    return {"bid": bid, "defecto": defecto, "severidad": sev, "motivo": "m"}


def _base() -> dict:
    no = lambda b: _v(b, False, "ninguna")
    return {
        # Voto: p1 con 2 de 3; p2 con 0; p3 con 1 (no llega a voto); l1 con 1 (no llega a voto).
        "revisor-1": {"p1": _v("p1", True), "p2": no("p2"), "p3": _v("p3", True), "l1": _v("l1", True)},
        "revisor-2": {"p1": _v("p1", True), "p2": no("p2"), "p3": no("p3"), "l1": no("l1")},
        "revisor-3": {"p1": no("p1"), "p2": no("p2"), "p3": no("p3"), "l1": no("l1")},
        # Referencia: marca p1 y p2 (detección 2/3) y no marca l1.
        "auditor": {"p1": _v("p1", True), "p2": _v("p2", True), "p3": no("p3"), "l1": no("l1")},
    }


def test_deteccion_y_voto():
    res = score.puntuar(_clave(True), _base(), UMBRAL, VOTO, REF)
    assert res["deteccion"]["auditor"] == round(2 / 3, 4)
    assert res["deteccion"]["voto"] == round(1 / 3, 4)  # solo p1 llega a 2 de 3
    assert res["falsos_positivos"]["voto"] == 0.0


def test_minor_no_cuenta_como_deteccion():
    v = _base()
    v["revisor-1"]["p1"] = _v("p1", True, "minor")
    v["revisor-2"]["p1"] = _v("p1", True, "minor")
    res = score.puntuar(_clave(True), v, UMBRAL, VOTO, REF)
    assert res["deteccion"]["voto"] == 0.0


def test_casi_limpia_no_se_revisa_ni_cuenta():
    res = score.puntuar(_clave(True), _base(), UMBRAL, VOTO, REF)
    assert res["n"]["revisados"] == 4  # p1, p2, p3, l1; c1 queda fuera
    assert "c1" not in res["sin_veredicto"] and res["sin_veredicto"]["auditor"] == 0


def test_regla_fp_relativa_pasa_y_falla():
    v = _base()
    # Referencia: 0 falsos positivos. Voto: 1 de 1 control marcado por 2 de 3 => FP voto 1,0 > 0,03.
    v["revisor-1"]["l1"] = _v("l1", True)
    v["revisor-2"]["l1"] = _v("l1", True)
    res = score.puntuar(_clave(True), v, UMBRAL, VOTO, REF)
    assert res["g1"]["cumple_fp"] is False and res["g1"]["verde"] is False
    # Si la referencia también marca el control, el delta es 0 y la regla de FP pasa.
    v["auditor"]["l1"] = _v("l1", True)
    res = score.puntuar(_clave(True), v, UMBRAL, VOTO, REF)
    assert res["g1"]["cumple_fp"] is True


def test_regla_deteccion_relativa():
    res = score.puntuar(_clave(True), _base(), UMBRAL, VOTO, REF)
    # voto 1/3 frente a referencia 2/3 => ratio 0,5 < 0,90
    assert res["g1"]["cumple_deteccion"] is False and res["g1"]["verde"] is False


def test_sin_controles_no_hay_veredicto():
    res = score.puntuar(_clave(False), _base(), UMBRAL, VOTO, REF)
    assert res["g1"].startswith("NO CONCLUYENTE")


def test_sin_umbrales_no_hay_veredicto():
    res = score.puntuar(_clave(True), _base(), None, VOTO, REF)
    assert "umbrales" in res["g1"]


def test_lista_otro_con_motivo_de_referencia():
    res = score.puntuar(_clave(True), _base(), UMBRAL, VOTO, REF)
    assert [o["bid"] for o in res["otro"]] == ["p3"]
    assert res["otro"][0]["motivo_referencia"] == "m"


def test_sin_veredicto_se_cuenta_aparte():
    v = _base()
    del v["revisor-3"]["p2"]
    res = score.puntuar(_clave(True), v, UMBRAL, VOTO, REF)
    assert res["sin_veredicto"]["revisor-3"] == 1
