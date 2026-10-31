"""La puntuación de la prueba de detección G1 cuenta bien y no da veredicto sin datos (ADR-90).

Datos sintéticos: no hay modelos ni banco aquí. Ver scripts/content_qa/deteccion/.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "content_qa" / "deteccion"))

import score


def _clave(controles: bool) -> dict:
    items = {
        "p1": {"etiqueta": "positiva", "tipo": "plantilla"},
        "p2": {"etiqueta": "positiva", "tipo": "gemela"},
        "l1": {"etiqueta": "limpia", "tipo": "ninguno"},
        "c1": {"etiqueta": "casi_limpia", "tipo": "ninguno"},
    }
    return {"controles_aportados": controles, "items": items}


def _v(bid: str, defecto: bool, sev: str = "major") -> dict:
    return {"bid": bid, "defecto": defecto, "severidad": sev, "motivo": "x"}


def _veredictos() -> dict:
    # Haiku 1 y 2 marcan p1; ninguno marca p2. Sonnet marca p1 y p2.
    # Haiku marca l1 a uno solo (no llega a voto). Minor en c1 no cuenta.
    base = {
        "haiku-1": {"p1": _v("p1", True), "p2": _v("p2", False), "l1": _v("l1", True), "c1": _v("c1", True, "minor")},
        "haiku-2": {"p1": _v("p1", True), "p2": _v("p2", False), "l1": _v("l1", False, "ninguna"), "c1": _v("c1", False, "ninguna")},
        "haiku-3": {"p1": _v("p1", False, "ninguna"), "p2": _v("p2", False), "l1": _v("l1", False, "ninguna"), "c1": _v("c1", False, "ninguna")},
        "sonnet-1": {"p1": _v("p1", True), "p2": _v("p2", True), "l1": _v("l1", False, "ninguna"), "c1": _v("c1", False, "ninguna")},
    }
    return {r: dict(d) for r, d in base.items()}


UMBRAL = {"ratio_min": 0.9, "fp_max": 0.1}


def test_cuenta_deteccion_y_voto():
    res = score.puntuar(_clave(True), _veredictos(), UMBRAL)
    assert res["deteccion"]["sonnet-1"] == 1.0
    assert res["deteccion"]["haiku-1"] == 0.5  # solo p1, y p1 es major
    assert res["deteccion"]["voto_haiku"] == 0.5  # p1 con 2 de 3; p2 con 0 de 3
    assert res["falsos_positivos"]["voto_haiku"] == 0.0  # l1 la marca un solo Haiku
    assert res["casi_limpias_marcadas"]["haiku-1"] == 0.0  # minor no cuenta


def test_minor_no_cuenta_como_deteccion():
    v = _veredictos()
    v["haiku-2"]["p1"] = _v("p1", True, "minor")
    v["haiku-3"]["p1"] = _v("p1", True, "minor")
    res = score.puntuar(_clave(True), v, UMBRAL)
    assert res["deteccion"]["voto_haiku"] == 0.0


def test_sin_controles_no_hay_veredicto():
    res = score.puntuar(_clave(False), _veredictos(), UMBRAL)
    assert res["g1"].startswith("NO CONCLUYENTE")


def test_sin_umbrales_no_hay_veredicto():
    res = score.puntuar(_clave(True), _veredictos(), None)
    assert "umbrales" in res["g1"]


def test_g1_pasa_o_no_segun_umbral():
    res = score.puntuar(_clave(True), _veredictos(), UMBRAL)
    # voto_haiku 0.5 / sonnet 1.0 = 0.5 < 0.9 -> no pasa
    assert res["g1"] == {"ratio_haiku_sobre_sonnet": 0.5, "pasa": False}


def test_sin_veredicto_se_cuenta_aparte():
    v = _veredictos()
    del v["haiku-3"]["p2"]
    res = score.puntuar(_clave(True), v, UMBRAL)
    assert res["sin_veredicto"]["haiku-3"] == 1


def test_control_casi_limpio_cuenta_como_control_con_salvedad():
    clave = _clave(True)
    clave["items"]["l1"]["etiqueta"] = "control_casi_limpio"
    res = score.puntuar(clave, _veredictos(), UMBRAL)
    assert res["n"]["limpias"] == 1
    assert "salvedad" in res
