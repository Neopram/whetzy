"""LLM provider abstraction.

Whetzy starts on Groq's free tier (Llama 3.3) and can swap to Claude later
without touching any caller — everything goes through `get_provider()`.
When no API key is configured the NullProvider returns a graceful,
content-grounded fallback so the tutor endpoint always responds.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any, Protocol

from app.core.config import settings
from app.core.shared_redis import get_shared_redis
from app.services.ai import telemetry

logger = logging.getLogger("whetzy.llm")


@dataclass(frozen=True)
class LLMResult:
    """La respuesta de un LLM y lo que el proveedor dijo haber gastado. Los tokens son `None` cuando
    la API no los da: nunca 0 ni estimados (ADR-95 #3)."""

    text: str
    model: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None


def _count(v: Any) -> int | None:
    """Un recuento de tokens válido (entero no negativo), o `None`. Un booleano no lo es. Un texto de solo
    dígitos sí: es un entero inequívoco, y antes del 54.1 el cupo del tutor ya lo contaba (`int(...)`)."""
    if isinstance(v, float) and v.is_integer() or isinstance(v, str) and v.isascii() and v.isdigit():
        v = int(v)
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def _ms(started: float) -> int:
    return max(0, round((time.perf_counter() - started) * 1000))


def _note_error(provider: Any, model: str | None, started: float, kind: str, status: int | None) -> None:
    telemetry.note(
        provider=provider.name,
        model=model,
        outcome="error",
        error_kind=kind,
        http_status=status,
        latency_ms=_ms(started),
    )


class LLMProvider(Protocol):
    name: str

    async def complete(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> str: ...


class NullProvider:
    """Fallback used when no LLM API key is configured. Returns the grounding
    context itself so the user still gets a useful, source-accurate answer."""

    name = "fallback"

    async def complete(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> str:
        return (
            "💡 " + _extract_grounding(user)
        ).strip()

    async def complete_with_tokens(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> tuple[str, int]:
        """41.17: nunca llama a un LLM real, así que su coste es 0."""
        text = await self.complete(system, user, max_tokens=max_tokens, history=history)
        return text, 0


class GroqProvider:
    """Groq's OpenAI-compatible chat completions (Llama 3.x)."""

    name = "groq"

    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        self._api_key = api_key
        self._model = model
        self.model = model
        self._base_url = base_url.rstrip("/")

    async def complete(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> str:
        text, _ = await self.complete_with_tokens(
            system, user, max_tokens=max_tokens, history=history
        )
        return text

    async def complete_with_tokens(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> tuple[str, int]:
        """41.17: `usage.total_tokens` del propio Groq -- nada se estimaba antes, así que el cupo por
        tokens no tenía ninguna cifra real que comprobar. 0 si la API no lo da (el cupo lo necesita
        como entero); el registro de 54.1 guarda `None` en ese caso, no 0."""
        r = await self.complete_detailed(system, user, max_tokens=max_tokens, history=history)
        return r.text, r.total_tokens or 0

    async def complete_detailed(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> LLMResult:
        """54.1: la respuesta con el detalle del uso (entrada, salida y total) tal como lo da la API."""
        import httpx

        messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user})

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self._base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": self._model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": 0.4,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"].strip()
            usage = data.get("usage")
            usage = usage if isinstance(usage, dict) else {}
            return LLMResult(
                text=text,
                model=self._model,
                prompt_tokens=_count(usage.get("prompt_tokens")),
                completion_tokens=_count(usage.get("completion_tokens")),
                total_tokens=_count(usage.get("total_tokens")),
            )


def _extract_grounding(user_prompt: str) -> str:
    """Pull the explanation/context block out of the built prompt for the
    fallback path so the answer stays grounded in real material."""
    marker = "CONTEXTO:"
    if marker in user_prompt:
        return user_prompt.split(marker, 1)[1].strip()
    return user_prompt.strip()


_DAILY_BUDGET_SCRIPT = """
local current = tonumber(redis.call('GET', KEYS[1]) or '0')
if current >= tonumber(ARGV[2]) then
    return 0
end
local updated = redis.call('INCR', KEYS[1])
if updated == 1 then
    redis.call('EXPIREAT', KEYS[1], ARGV[1])
end
return 1
"""


class GuardedProvider:
    """Primary LLM behind a daily call budget and an optional fallback (39.11, 39.12).

    In staging/production, Redis INCR + EXPIREAT runs atomically on one
    environment-wide UTC-day key, so all workers and replicas share the cap.
    Development/tests keep the lightweight per-instance counter. If the
    production counter is unavailable, the primary provider is not called.
    """

    def __init__(
        self,
        primary: LLMProvider,
        fallback: LLMProvider | None,
        daily_limit: int,
    ) -> None:
        self._primary = primary
        self._fallback = fallback
        self._daily_limit = daily_limit
        self._day: str | None = None
        self._calls = 0
        self.name = primary.name

    async def _take_budget(self) -> bool:
        from datetime import UTC, datetime, timedelta

        if self._daily_limit <= 0:
            return True

        now = datetime.now(UTC)
        today = now.date()
        if settings.ENVIRONMENT in {"staging", "production"}:
            key = f"whetzy:{settings.ENVIRONMENT}:llm:daily_calls:{today.isoformat()}"
            reset_at = datetime.combine(today + timedelta(days=1), datetime.min.time(), tzinfo=UTC)
            try:
                allowed = await get_shared_redis().eval(
                    _DAILY_BUDGET_SCRIPT,
                    1,
                    key,
                    int(reset_at.timestamp()),
                    self._daily_limit,
                )
                return bool(allowed)
            except Exception:
                # A local fallback would multiply the cost ceiling by workers.
                logger.error("llm_daily_budget_unavailable; refusing primary provider call")
                return False

        day = today.isoformat()
        if day != self._day:
            self._day, self._calls = day, 0
        if self._calls >= self._daily_limit:
            return False
        self._calls += 1
        return True

    async def complete_named(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> tuple[str, str, int]:
        import httpx

        if not await self._take_budget():
            logger.warning("llm_daily_budget_exhausted limit=%s", self._daily_limit)
            telemetry.note(
                provider=self._primary.name,
                model=getattr(self._primary, "model", None),
                outcome="budget_exhausted",
            )
            text, tokens = await NullProvider().complete_with_tokens(
                system, user, max_tokens=max_tokens, history=history
            )
            return text, NullProvider.name, tokens
        chain = [self._primary] + ([self._fallback] if self._fallback else [])
        for provider in chain:
            started = time.perf_counter()
            model: str | None = getattr(provider, "model", None)
            detailed = getattr(provider, "complete_detailed", None)
            complete_with_tokens = getattr(provider, "complete_with_tokens", None)
            try:
                usage: tuple[int | None, int | None, int | None]
                if detailed is not None:
                    r = await detailed(system, user, max_tokens=max_tokens, history=history)
                    text, tokens = r.text, r.total_tokens or 0
                    usage = (r.prompt_tokens, r.completion_tokens, r.total_tokens)
                    model = r.model or model
                elif complete_with_tokens is not None:
                    text, tokens = await complete_with_tokens(
                        system, user, max_tokens=max_tokens, history=history
                    )
                    usage = (None, None, tokens or None)
                else:
                    text = await provider.complete(system, user, max_tokens=max_tokens, history=history)
                    tokens = 0
                    usage = (None, None, None)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                kind = "timeout" if isinstance(exc, httpx.TimeoutException) else "transport"
                _note_error(provider, model, started, kind, None)
                logger.warning("llm_provider_unavailable provider=%s error=%s", provider.name, exc)
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                kind = (
                    "http_429" if status == 429
                    else "http_5xx" if status >= 500
                    else "http_4xx" if status >= 400
                    else "http_other"  # una redirección u otro no-2xx: no es un error del cliente
                )
                _note_error(provider, model, started, kind, status)
                if status < 500 and status != 429:
                    raise
                logger.warning("llm_provider_error provider=%s status=%s", provider.name, status)
            except asyncio.CancelledError:
                # Un alumno que cierra la pestaña o un timeout del servidor cancelan la llamada, y el proveedor
                # puede haberla cobrado igualmente: se registra y se deja seguir la cancelación.
                _note_error(provider, model, started, "cancelled", None)
                raise
            except Exception:
                _note_error(provider, model, started, "other", None)
                raise
            else:
                telemetry.note(
                    provider=provider.name,
                    model=model,
                    outcome="ok",
                    prompt_tokens=usage[0],
                    completion_tokens=usage[1],
                    total_tokens=usage[2],
                    latency_ms=_ms(started),
                )
                return text, provider.name, tokens
        text, tokens = await NullProvider().complete_with_tokens(
            system, user, max_tokens=max_tokens, history=history
        )
        return text, NullProvider.name, tokens

    async def complete(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 600,
        history: list[dict[str, Any]] | None = None,
    ) -> str:
        text, _, _ = await self.complete_named(system, user, max_tokens=max_tokens, history=history)
        return text


_provider: LLMProvider | None = None


def get_provider() -> LLMProvider:
    global _provider
    if _provider is not None:
        return _provider
    if settings.GROQ_API_KEY:
        fallback: LLMProvider | None = None
        if settings.LLM_FALLBACK_BASE_URL and settings.LLM_FALLBACK_API_KEY and settings.LLM_FALLBACK_MODEL:
            fallback = GroqProvider(
                settings.LLM_FALLBACK_API_KEY, settings.LLM_FALLBACK_MODEL, settings.LLM_FALLBACK_BASE_URL
            )
            fallback.name = "fallback-llm"
        _provider = GuardedProvider(
            GroqProvider(settings.GROQ_API_KEY, settings.GROQ_MODEL, settings.GROQ_BASE_URL),
            fallback,
            settings.LLM_DAILY_CALL_LIMIT,
        )
    else:
        _provider = NullProvider()
    return _provider
