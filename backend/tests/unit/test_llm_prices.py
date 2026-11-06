"""54.1: el coste de una llamada solo existe si hay un precio verificable (ADR-95 #3).

El fichero de precios se entrega vacío. Una entrada sin fuente, sin fecha de verificación o con un precio
imposible no vale: sería una estimación, y una estimación no se presenta como dato.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from app.services.ai import llm_prices as lp
from app.services.ai import telemetry

HOY = date(2026, 11, 1)


def _entry(**over):
    base = {
        "provider": "groq", "model": "modelo-a", "input_usd_per_mtok": 0.5, "output_usd_per_mtok": 1.5,
        "source_url": "https://precios.test/groq", "verified_on": "2026-11-01", "valid_from": "2026-10-01",
    }
    base.update(over)
    return base


@pytest.fixture
def precios(tmp_path, monkeypatch):
    """Un fichero de precios temporal; devuelve una función para escribirlo."""
    path = tmp_path / "llm_prices.json"
    monkeypatch.setattr(lp, "PRICES_PATH", path)
    lp.load_prices.cache_clear()

    def escribir(*entries):
        path.write_text(json.dumps({"prices": list(entries)}), encoding="utf-8")
        lp.load_prices.cache_clear()

    yield escribir
    lp.load_prices.cache_clear()


# ── Lo que se entrega ─────────────────────────────────────────────────────────


def test_el_fichero_entregado_no_inventa_ningun_precio_invalido():
    """Todas las entradas del fichero real se aceptan: una inválida se descartaría en silencio y el coste
    saldría NULL sin que nadie lo notara. Hoy está vacío; cuando el dueño ponga uno, este test lo valida."""
    lp.load_prices.cache_clear()
    raw = json.loads(lp.PRICES_PATH.read_text(encoding="utf-8"))["prices"]
    assert len(lp.load_prices()) == len(raw)


def test_sin_precios_no_hay_coste():
    lp.load_prices.cache_clear()
    if lp.load_prices():
        pytest.skip("el dueño ya ha aportado precios")
    assert lp.cost_for("groq", "modelo-a", 1000, 500, when=HOY) is None


# ── Una entrada válida ────────────────────────────────────────────────────────


def test_el_coste_sale_de_la_cuenta_hecha_a_mano(precios):
    precios(_entry())
    # 1000 tokens de entrada a 0,50 USD/Mtok + 500 de salida a 1,50 USD/Mtok = 0,0005 + 0,00075
    assert lp.cost_for("groq", "modelo-a", 1000, 500, when=HOY) == (Decimal("0.00125000"), "https://precios.test/groq@2026-11-01")


def test_el_precio_vigente_es_el_de_la_fecha_de_la_llamada(precios):
    precios(_entry(valid_from="2026-01-01", input_usd_per_mtok=1, output_usd_per_mtok=1), _entry(valid_from="2026-10-15", input_usd_per_mtok=2, output_usd_per_mtok=2))
    assert lp.cost_for("groq", "modelo-a", 1_000_000, 0, when=date(2026, 10, 14))[0] == Decimal("1.00000000")
    assert lp.cost_for("groq", "modelo-a", 1_000_000, 0, when=date(2026, 10, 15))[0] == Decimal("2.00000000")
    assert lp.cost_for("groq", "modelo-a", 1_000_000, 0, when=date(2025, 12, 31)) is None  # aún no regía ninguno


@pytest.mark.parametrize(("provider", "model"), [("otro", "modelo-a"), ("groq", "modelo-b"), ("groq", None)])
def test_otro_proveedor_u_otro_modelo_no_hereda_el_precio(precios, provider, model):
    precios(_entry())
    assert lp.cost_for(provider, model, 1000, 500, when=HOY) is None


@pytest.mark.parametrize(("entrada", "salida"), [(None, 500), (1000, None), (None, None)])
def test_sin_los_dos_recuentos_de_tokens_no_hay_coste(precios, entrada, salida):
    precios(_entry())
    assert lp.cost_for("groq", "modelo-a", entrada, salida, when=HOY) is None


def test_cero_tokens_conocidos_cuestan_cero_pero_no_es_lo_mismo_que_desconocido(precios):
    precios(_entry())
    assert lp.cost_for("groq", "modelo-a", 0, 0, when=HOY)[0] == Decimal("0E-8")


# ── Lo que se rechaza ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "malo",
    [
        {"source_url": ""},
        {"source_url": "http://inseguro.test/p"},  # solo https
        {"source_url": "https://"},
        {"source_url": None},
        {"source_url": 5},
        {"verified_on": None},
        {"verified_on": "ayer"},
        {"verified_on": "2099-01-01"},  # futura frente a HOY y al reloj real: una verificación futura no es una verificación
        {"valid_from": None},
        {"valid_from": "2026-13-45"},
        {"input_usd_per_mtok": -1},
        {"output_usd_per_mtok": -0.01},
        {"input_usd_per_mtok": True},  # un booleano no es un precio
        {"output_usd_per_mtok": "1.5"},  # un texto tampoco
        {"input_usd_per_mtok": float("nan")},
        {"output_usd_per_mtok": float("inf")},
        {"input_usd_per_mtok": None},
        {"provider": ""},
        {"provider": "  "},
        {"model": ""},
        {"model": None},
    ],
)
def test_una_entrada_que_no_cumple_no_da_coste(precios, malo):
    precios(_entry(**malo))
    assert lp.parse_entry(_entry(**malo), today=HOY) is None
    assert lp.load_prices() == ()
    assert lp.cost_for("groq", "modelo-a", 1000, 500, when=HOY) is None


def test_faltar_un_campo_obligatorio_tambien_la_descarta(precios):
    for campo in ("provider", "model", "input_usd_per_mtok", "output_usd_per_mtok", "source_url", "verified_on", "valid_from"):
        e = _entry()
        del e[campo]
        assert lp.parse_entry(e, today=HOY) is None, campo


def test_una_mala_no_tumba_a_las_buenas(precios):
    precios(_entry(source_url=""), _entry(model="modelo-b"))
    assert [e.model for e in lp.load_prices()] == ["modelo-b"]


@pytest.mark.parametrize("contenido", ["{no es json", '{"prices": "no es lista"}', '{"prices": {"a": 1}}', "[]", ""])
def test_un_fichero_roto_no_tumba_nada_y_no_da_coste(tmp_path, monkeypatch, contenido):
    path = tmp_path / "p.json"
    path.write_text(contenido, encoding="utf-8")
    monkeypatch.setattr(lp, "PRICES_PATH", path)
    lp.load_prices.cache_clear()
    try:
        assert lp.load_prices() == ()
    finally:
        lp.load_prices.cache_clear()


def test_un_fichero_que_no_existe_no_tumba_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(lp, "PRICES_PATH", tmp_path / "no_existe.json")
    lp.load_prices.cache_clear()
    try:
        assert lp.load_prices() == ()
    finally:
        lp.load_prices.cache_clear()


def test_un_coste_que_no_cabe_en_la_columna_no_se_devuelve_recortado(precios):
    """`cost_usd` es Numeric(12, 8): hasta 9999,99999999. Un coste mayor pero que `quantize` aún acepta
    desbordaría la columna en Postgres y se perdería la fila; sale None, no un número recortado."""
    precios(_entry(input_usd_per_mtok=2_000_000, output_usd_per_mtok=0))
    # 10 tokens a 2.000.000 USD/Mtok = 20 USD: cabe.   10.000.000 tokens a 2.000.000 USD/Mtok = 20.000.000 USD: no cabe.
    assert lp.cost_for("groq", "modelo-a", 10, 0, when=HOY)[0] == Decimal("20.00000000")
    assert lp.cost_for("groq", "modelo-a", 10_000_000, 0, when=HOY) is None
    assert lp.cost_for("groq", "modelo-a", 4999, 0, when=HOY)[0] == Decimal("9998.00000000")  # justo por debajo del límite


def test_la_cache_es_por_dia_y_una_verificacion_de_manana_vale_cuando_llega_manana(precios):
    precios(_entry(verified_on="2026-11-01"))
    assert lp._load(date(2026, 10, 31)) == ()  # ese día la verificación aún no ha ocurrido
    assert len(lp._load(date(2026, 11, 1))) == 1  # al día siguiente vale, sin reiniciar el proceso


# ── Del precio al registro ────────────────────────────────────────────────────


def test_el_registro_lleva_coste_y_fuente_solo_si_la_llamada_fue_buena_y_hay_precio(precios):
    precios(_entry(valid_from="2020-01-01", verified_on="2026-01-01"))
    ok = telemetry.build(provider="groq", model="modelo-a", outcome="ok", prompt_tokens=1000, completion_tokens=500)
    assert (ok.cost_usd, ok.price_ref) == (Decimal("0.00125000"), "https://precios.test/groq@2026-01-01")
    # una llamada fallida no cuesta nada que registrar, aunque haya precio
    err = telemetry.build(provider="groq", model="modelo-a", outcome="error", error_kind="timeout", prompt_tokens=1000, completion_tokens=500)
    assert (err.cost_usd, err.price_ref) == (None, None)
    # sin los dos recuentos, tampoco
    parcial = telemetry.build(provider="groq", model="modelo-a", outcome="ok", total_tokens=1500)
    assert (parcial.cost_usd, parcial.price_ref) == (None, None)
