"""Precios de LLM con fuente (54.1, ADR-95 #3): el coste de una llamada solo existe si hay un precio verificable.

`data/llm_prices.json` se entrega **vacío**. Una entrada vale solo si trae proveedor, modelo, precio de
entrada y de salida (USD por millón de tokens, números finitos y no negativos), una `source_url` https y la
fecha en que se verificó (`verified_on`, ISO y no futura), más desde cuándo rige (`valid_from`). Lo que no
cumpla se descarta con un aviso: un precio sin fuente es una estimación, y una estimación no se presenta
como dato.

El coste se calcula al registrar la llamada y se guarda con su `price_ref`; no se recalcula hacia atrás.
Sin tokens de entrada **y** de salida conocidos, o sin precio vigente, el coste es `None`, nunca 0.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger("whetzy.llm")

PRICES_PATH = Path(__file__).resolve().parents[2] / "data" / "llm_prices.json"
_PER_MTOK = Decimal(1_000_000)
_COST_PLACES = Decimal("0.00000001")  # 8 decimales, la escala de `llm_calls.cost_usd`
_COST_LIMIT = Decimal(10) ** 4  # `Numeric(12, 8)` guarda hasta 9999,99999999: más no cabe y se perdería la fila


@dataclass(frozen=True)
class PriceEntry:
    provider: str
    model: str
    input_usd_per_mtok: Decimal
    output_usd_per_mtok: Decimal
    source_url: str
    verified_on: date
    valid_from: date

    @property
    def ref(self) -> str:
        return f"{self.source_url}@{self.verified_on.isoformat()}"


def _num(v: Any) -> Decimal | None:
    """Un número finito y no negativo; un booleano o una cadena no cuentan."""
    if isinstance(v, bool) or not isinstance(v, int | float):
        return None
    if isinstance(v, float) and not math.isfinite(v):
        return None
    d = Decimal(str(v))
    return d if d >= 0 else None


def _day(v: Any) -> date | None:
    if not isinstance(v, str):
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        return None


def parse_entry(raw: Any, *, today: date | None = None) -> PriceEntry | None:
    """La entrada validada, o `None` si no cumple (el motivo se anota en el log)."""
    today = today or datetime.now(UTC).date()
    if not isinstance(raw, dict):
        return None
    provider, model = raw.get("provider"), raw.get("model")
    url = raw.get("source_url")
    verified, valid_from = _day(raw.get("verified_on")), _day(raw.get("valid_from"))
    price_in, price_out = _num(raw.get("input_usd_per_mtok")), _num(raw.get("output_usd_per_mtok"))
    problems = []
    if not (isinstance(provider, str) and provider.strip()):
        problems.append("provider")
    if not (isinstance(model, str) and model.strip()):
        problems.append("model")
    if not (isinstance(url, str) and url.startswith("https://") and len(url) > len("https://")):
        problems.append("source_url")
    if verified is None or verified > today:
        problems.append("verified_on")
    if valid_from is None:
        problems.append("valid_from")
    if price_in is None:
        problems.append("input_usd_per_mtok")
    if price_out is None:
        problems.append("output_usd_per_mtok")
    if problems:
        logger.warning("llm_price_entry_ignored fields=%s", ",".join(problems))
        return None
    assert isinstance(provider, str) and isinstance(model, str) and isinstance(url, str)
    assert verified is not None and valid_from is not None and price_in is not None and price_out is not None
    return PriceEntry(provider, model, price_in, price_out, url, verified, valid_from)


def load_prices() -> tuple[PriceEntry, ...]:
    """Las entradas válidas **hoy**. Se cachea por día, no para siempre: una entrada con `verified_on` de
    mañana (UTC) se descarta hoy y vale mañana sin reiniciar el proceso."""
    return _load(datetime.now(UTC).date())


@lru_cache(maxsize=4)
def _load(today: date) -> tuple[PriceEntry, ...]:
    try:
        raw = json.loads(PRICES_PATH.read_text(encoding="utf-8"))
        items = raw.get("prices", []) if isinstance(raw, dict) else []
    except (OSError, ValueError):
        logger.warning("llm_prices_unreadable path=%s", PRICES_PATH)
        return ()
    if not isinstance(items, list):
        logger.warning("llm_prices_not_a_list path=%s", PRICES_PATH)
        return ()
    return tuple(e for e in (parse_entry(item, today=today) for item in items) if e is not None)


load_prices.cache_clear = _load.cache_clear  # type: ignore[attr-defined]


def cost_for(
    provider: str,
    model: str | None,
    prompt_tokens: int | None,
    completion_tokens: int | None,
    *,
    when: date | None = None,
) -> tuple[Decimal, str] | None:
    """`(coste en USD, price_ref)` o `None` si no se puede calcular con un dato verificable."""
    if model is None or prompt_tokens is None or completion_tokens is None:
        return None
    when = when or datetime.now(UTC).date()
    vigentes = [
        e for e in load_prices() if e.provider == provider and e.model == model and e.valid_from <= when
    ]
    if not vigentes:
        return None
    e = max(vigentes, key=lambda x: x.valid_from)
    try:
        cost = (
            Decimal(prompt_tokens) * e.input_usd_per_mtok + Decimal(completion_tokens) * e.output_usd_per_mtok
        ) / _PER_MTOK
        if cost >= _COST_LIMIT:
            raise InvalidOperation("el coste no cabe en cost_usd")
        return cost.quantize(_COST_PLACES), e.ref
    except InvalidOperation:
        # Un precio absurdo (o unos tokens absurdos) quita el coste de esta llamada; no se inventa uno recortado.
        logger.warning("llm_cost_out_of_range provider=%s model=%s", provider, model)
        return None
