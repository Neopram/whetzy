"""H4 (auditoría 2026-11): el dinero de las compras de certificación es Numeric(10, 2) y Decimal, nunca Float."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import Float, Numeric

from app.models.exam import CertificationPurchase
from app.services.certification import _money


def test_price_usd_es_numeric_10_2_no_float():
    col = CertificationPurchase.__table__.c.price_usd
    assert not isinstance(col.type, Float)
    assert isinstance(col.type, Numeric)
    assert (col.type.precision, col.type.scale) == (10, 2)


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [(39.99, "39.99"), (0, "0.00"), (0.0, "0.00"), (1.0, "1.00"), ("39.99", "39.99"), (Decimal("19.9"), "19.90")],
)
def test_money_no_arrastra_ruido_de_float(entrada, esperado):
    out = _money(entrada)
    assert isinstance(out, Decimal)
    assert str(out) == esperado


def test_money_redondea_a_dos_decimales():
    assert _money(39.999) == Decimal("40.00")
