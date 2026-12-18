"""Certification purchase money uses exact decimal cents, never binary float."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import Float, Numeric

from app.models.exam import CertificationPurchase
from app.services.certification import _money


def test_price_usd_is_numeric_10_2_not_float() -> None:
    column = CertificationPurchase.__table__.c.price_usd
    assert not isinstance(column.type, Float)
    assert isinstance(column.type, Numeric)
    assert (column.type.precision, column.type.scale) == (10, 2)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (39.99, "39.99"),
        (0, "0.00"),
        (0.0, "0.00"),
        (1.0, "1.00"),
        ("39.99", "39.99"),
        (Decimal("19.9"), "19.90"),
    ],
)
def test_money_normalizes_to_cents(value: Decimal | float | str, expected: str) -> None:
    result = _money(value)
    assert isinstance(result, Decimal)
    assert str(result) == expected


def test_money_rounds_half_up_to_two_decimal_places() -> None:
    assert _money(39.995) == Decimal("40.00")
    assert _money(39.999) == Decimal("40.00")


@pytest.mark.parametrize("value", [-0.01, float("nan"), float("inf"), "-1.00", "NaN"])
def test_money_rejects_negative_or_non_finite_values(value: float | str) -> None:
    with pytest.raises(ValueError):
        _money(value)


def test_money_rejects_amount_outside_numeric_precision() -> None:
    with pytest.raises(ValueError, match="Numeric"):
        _money("100000000.00")
