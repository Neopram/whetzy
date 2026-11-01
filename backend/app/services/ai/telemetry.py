"""Registro de las llamadas a un LLM (54.1, ADR-95 #3 y #8).

Cada intento contra un proveedor deja una fila en `llm_calls`: proveedor, modelo, tokens, latencia,
resultado y, si hay un precio verificable, coste. **No recibe ni guarda a la persona ni el texto**: el
`CallRecord` no tiene un solo campo para ello, y un test fija cuáles tiene.

Registrar jamás puede romper la respuesta al alumno: `note()` no espera a la base, no propaga ningún
error y, si no hay un bucle de eventos, solo lo anota en el log. Es fire-and-forget, con un tope de
registros en vuelo (`MAX_PENDING`) para que una base lenta no acumule tareas ni agote el pool de conexiones
que necesitan las peticiones del alumno. `drain()` los vacía al apagar la app (lo llama el `lifespan`);
un script que haga `asyncio.run(...)` y use el LLM debe llamarlo antes de terminar, o perderá los últimos.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from app.core.db import AsyncSessionLocal
from app.models.llm_call import LLMCall
from app.services.ai import llm_prices

logger = logging.getLogger("whetzy.llm")

# Para qué se llama al LLM. Se fija con `purpose()` en quien llama (tutor, content_agent, content_qa) y no por
# parámetro, para no cambiar la firma del `LLMProvider` que implementan los dobles de los tests.
_purpose: ContextVar[str] = ContextVar("llm_purpose", default="unknown")


@contextmanager
def purpose(name: str) -> Iterator[None]:
    token = _purpose.set(name)
    try:
        yield
    finally:
        _purpose.reset(token)


@dataclass(frozen=True)
class CallRecord:
    purpose: str
    provider: str
    model: str | None
    outcome: str  # ok | error | budget_exhausted
    error_kind: str | None = None  # timeout | transport | http_429 | http_5xx | http_4xx | http_other | cancelled | other
    http_status: int | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    latency_ms: int | None = None
    cost_usd: Decimal | None = None
    price_ref: str | None = None


Sink = Callable[[CallRecord], Awaitable[None]]


async def _insert(rec: CallRecord) -> None:
    async with AsyncSessionLocal() as session:
        session.add(
            LLMCall(
                purpose=rec.purpose,
                provider=rec.provider,
                model=rec.model,
                outcome=rec.outcome,
                error_kind=rec.error_kind,
                http_status=rec.http_status,
                prompt_tokens=rec.prompt_tokens,
                completion_tokens=rec.completion_tokens,
                total_tokens=rec.total_tokens,
                latency_ms=rec.latency_ms,
                cost_usd=rec.cost_usd,
                price_ref=rec.price_ref,
            )
        )
        await session.commit()


_sink: Sink = _insert
_pending: set[asyncio.Task[None]] = set()
MAX_PENDING = 200  # por encima, el registro se descarta (con aviso) antes que acumular tareas sobre la base
DRAIN_TIMEOUT_S = 5.0


def set_sink(sink: Sink) -> Sink:
    """Cambia a dónde van los registros y devuelve el anterior (los tests lo usan para no tocar la base)."""
    global _sink
    previous, _sink = _sink, sink
    return previous


def build(
    *,
    provider: str,
    model: str | None,
    outcome: str,
    error_kind: str | None = None,
    http_status: int | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    total_tokens: int | None = None,
    latency_ms: int | None = None,
) -> CallRecord:
    """Arma el registro con el `purpose` de ahora y el coste solo si hay un precio verificable."""
    priced = None
    if outcome == "ok":
        try:
            priced = llm_prices.cost_for(
                provider, model, prompt_tokens, completion_tokens, when=datetime.now(UTC).date()
            )
        except Exception:  # un precio que no se puede aplicar quita el coste, no la fila entera
            logger.warning("llm_cost_not_computed provider=%s", provider, exc_info=True)
    return CallRecord(
        purpose=_purpose.get(),
        provider=provider,
        model=model,
        outcome=outcome,
        error_kind=error_kind,
        http_status=http_status,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        latency_ms=latency_ms,
        cost_usd=priced[0] if priced else None,
        price_ref=priced[1] if priced else None,
    )


async def _deliver(rec: CallRecord) -> None:
    try:
        await _sink(rec)
    except Exception:  # un fallo al registrar nunca llega al alumno
        logger.warning("llm_call_not_recorded provider=%s outcome=%s", rec.provider, rec.outcome, exc_info=True)


def record(rec: CallRecord) -> None:
    """Encola el registro sin esperar y sin lanzar nada."""
    if len(_pending) >= MAX_PENDING:
        logger.warning("llm_call_not_recorded provider=%s reason=too_many_pending", rec.provider)
        return
    try:
        task = asyncio.get_running_loop().create_task(_deliver(rec))
    except RuntimeError:
        logger.warning("llm_call_not_recorded provider=%s reason=no_event_loop", rec.provider)
        return
    _pending.add(task)
    task.add_done_callback(_pending.discard)


def note(**fields: Any) -> None:
    """Arma el registro y lo encola; **no lanza nunca**. Es lo que llama el proveedor, dentro del camino del
    alumno: ni un precio mal formado ni un fallo del sumidero pueden cambiar la respuesta que recibe."""
    try:
        record(build(**fields))
    except Exception:
        logger.warning("llm_call_not_recorded reason=build_failed", exc_info=True)


async def flush() -> None:
    """Espera a que terminen los registros en vuelo."""
    if _pending:
        await asyncio.gather(*list(_pending), return_exceptions=True)


async def drain(timeout: float = DRAIN_TIMEOUT_S) -> None:
    """`flush()` con tope de tiempo, para el apagado: no se retiene un redeploy por una base que no responde."""
    try:
        await asyncio.wait_for(flush(), timeout)
    except TimeoutError:
        logger.warning("llm_calls_drain_timeout pending=%s", len(_pending))
