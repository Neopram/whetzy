"""54.1: el registro de llamadas a un LLM (ADR-95 #3 y #8).

Lo que más importa no es que guarde, sino lo que NO hace: no guarda a la persona ni el texto, no
convierte un dato que falta en un 0, no inventa un coste, y no puede romper la respuesta al alumno.
"""

from __future__ import annotations

import dataclasses

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.llm_call import LLMCall
from app.services.ai import telemetry
from app.services.ai.provider import GroqProvider, GuardedProvider, NullProvider

URL = "https://api.test/v1"
OK = {"choices": [{"message": {"content": " hola "}}], "usage": {"prompt_tokens": 120, "completion_tokens": 30, "total_tokens": 150}}


def _http(monkeypatch: pytest.MonkeyPatch, handler):
    """Hace que `httpx.AsyncClient` hable con `handler` en vez de con la red."""
    real = httpx.AsyncClient
    calls: list[httpx.Request] = []

    def routed(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return handler(request)

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(routed), **kw))
    return calls


def _guarded(fallback: bool = False, limit: int = 10) -> GuardedProvider:
    fb = None
    if fallback:
        fb = GroqProvider("k2", "modelo-b", URL)
        fb.name = "fallback-llm"
    return GuardedProvider(GroqProvider("k", "modelo-a", URL), fb, limit)


async def _ask(p: GuardedProvider):
    out = await p.complete_named("sistema", "usuario", max_tokens=10)
    await telemetry.flush()
    return out


# ── Lo que se registra ────────────────────────────────────────────────────────


async def test_una_llamada_buena_guarda_proveedor_modelo_tokens_y_latencia(monkeypatch, llm_calls):
    _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
    assert await _ask(_guarded()) == ("hola", "groq", 150)
    (rec,) = llm_calls
    assert (rec.provider, rec.model, rec.outcome, rec.error_kind, rec.http_status) == ("groq", "modelo-a", "ok", None, None)
    assert (rec.prompt_tokens, rec.completion_tokens, rec.total_tokens) == (120, 30, 150)
    assert isinstance(rec.latency_ms, int) and rec.latency_ms >= 0
    assert rec.cost_usd is None and rec.price_ref is None  # sin precio verificable, sin coste


@pytest.mark.parametrize(
    ("usage", "esperado"),
    [
        (None, (None, None, None)),  # la API no manda `usage`
        ({}, (None, None, None)),
        ({"total_tokens": 150}, (None, None, 150)),  # solo el total: entrada y salida no se inventan
        ({"prompt_tokens": "120", "completion_tokens": -3, "total_tokens": True}, (None, None, None)),  # basura
        ("raro", (None, None, None)),
    ],
)
async def test_un_dato_que_falta_o_es_basura_queda_en_null_no_en_cero(monkeypatch, llm_calls, usage, esperado):
    body = {"choices": OK["choices"], **({} if usage is None else {"usage": usage})}
    _http(monkeypatch, lambda r: httpx.Response(200, json=body))
    _, _, tokens = await _ask(_guarded())
    (rec,) = llm_calls
    assert (rec.prompt_tokens, rec.completion_tokens, rec.total_tokens) == esperado
    # El cupo del tutor sigue recibiendo un entero (0 si no hay dato): eso no cambia.
    assert tokens == (esperado[2] or 0)


@pytest.mark.parametrize(("usage", "total"), [(None, 0), ({"total_tokens": 150}, 150), ({"prompt_tokens": 1}, 0)])
async def test_complete_with_tokens_sigue_dando_un_entero_al_cupo_aunque_la_api_no_lo_de(monkeypatch, usage, total):
    """El registro guarda NULL cuando falta el dato; el cupo del tutor sigue necesitando un entero (41.17)."""
    body = {"choices": OK["choices"], **({} if usage is None else {"usage": usage})}
    _http(monkeypatch, lambda r: httpx.Response(200, json=body))
    assert await GroqProvider("k", "modelo-a", URL).complete_with_tokens("s", "u") == ("hola", total)


# ── Los errores, incluidos los que hoy se tragan ──────────────────────────────


@pytest.mark.parametrize(
    ("respuesta", "kind", "status"),
    [
        (lambda r: (_ for _ in ()).throw(httpx.ReadTimeout("t")), "timeout", None),
        (lambda r: (_ for _ in ()).throw(httpx.ConnectError("c")), "transport", None),
        (lambda r: httpx.Response(429), "http_429", 429),
        (lambda r: httpx.Response(503), "http_5xx", 503),
    ],
)
async def test_los_fallos_recuperables_dejan_un_registro_y_el_alumno_recibe_respuesta(monkeypatch, llm_calls, respuesta, kind, status):
    _http(monkeypatch, respuesta)
    _, provider, _ = await _ask(_guarded())
    assert provider == NullProvider.name  # cae al contexto, como siempre
    (rec,) = llm_calls
    assert (rec.outcome, rec.error_kind, rec.http_status) == ("error", kind, status)
    assert rec.provider == "groq" and rec.model == "modelo-a"
    assert rec.total_tokens is None and rec.cost_usd is None


async def test_un_4xx_se_registra_y_se_propaga_como_antes(monkeypatch, llm_calls):
    _http(monkeypatch, lambda r: httpx.Response(401))
    with pytest.raises(httpx.HTTPStatusError):
        await _guarded().complete_named("s", "u")
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.error_kind, rec.http_status) == ("http_4xx", 401)


async def test_una_respuesta_mal_formada_se_registra_como_other_y_se_propaga(monkeypatch, llm_calls):
    _http(monkeypatch, lambda r: httpx.Response(200, json={"sin": "choices"}))
    with pytest.raises(KeyError):
        await _guarded().complete_named("s", "u")
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.outcome, rec.error_kind) == ("error", "other")


async def test_cada_intento_de_la_cadena_deja_su_fila(monkeypatch, llm_calls):
    def handler(r: httpx.Request) -> httpx.Response:
        return httpx.Response(500) if r.headers["authorization"] == "Bearer k" else httpx.Response(200, json=OK)

    _http(monkeypatch, handler)
    _, provider, _ = await _ask(_guarded(fallback=True))
    assert provider == "fallback-llm"
    assert [(r.provider, r.model, r.outcome) for r in llm_calls] == [("groq", "modelo-a", "error"), ("fallback-llm", "modelo-b", "ok")]


async def test_el_presupuesto_agotado_se_registra_y_no_llama_al_proveedor(monkeypatch, llm_calls):
    calls = _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
    p = _guarded(limit=1)
    await _ask(p)
    llm_calls.clear()
    _, provider, _ = await _ask(p)  # la segunda ya no tiene presupuesto
    assert provider == NullProvider.name and len(calls) == 1
    (rec,) = llm_calls
    assert (rec.outcome, rec.provider, rec.model, rec.total_tokens, rec.latency_ms) == ("budget_exhausted", "groq", "modelo-a", None, None)


async def test_sin_llm_no_hay_registro(llm_calls):
    assert (await NullProvider().complete("s", "CONTEXTO: hola")).startswith("💡")
    await telemetry.flush()
    assert llm_calls == []


async def test_con_proveedores_de_prueba_sin_modelo_el_registro_sigue_funcionando(llm_calls):
    class Falso:  # como los dobles de test_llm_guard: solo `name` y `complete`
        name = "doble"

        async def complete(self, system, user, **kw):
            return "ok"

    await GuardedProvider(Falso(), None, 5).complete_named("s", "u")
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.provider, rec.model, rec.outcome, rec.total_tokens) == ("doble", None, "ok", None)


# ── Registrar no puede romper la respuesta ────────────────────────────────────


async def test_un_fallo_al_registrar_no_llega_al_alumno(monkeypatch):
    async def roto(rec):
        raise RuntimeError("la base no responde")

    previous = telemetry.set_sink(roto)
    try:
        _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
        assert (await _ask(_guarded()))[0] == "hola"
    finally:
        telemetry.set_sink(previous)


async def test_un_fallo_al_armar_el_registro_tampoco_llega_al_alumno(monkeypatch):
    """No solo el sumidero: calcular el coste también va por el camino del alumno."""
    def roto(**_):
        raise RuntimeError("precio mal formado")

    monkeypatch.setattr(telemetry, "build", roto)
    _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
    assert (await _ask(_guarded()))[0] == "hola"


def test_sin_bucle_de_eventos_registrar_no_lanza():
    telemetry.note(provider="groq", model="m", outcome="ok")
    telemetry.record(telemetry.build(provider="groq", model="m", outcome="ok"))


# ── Para qué se llamó ─────────────────────────────────────────────────────────


async def test_el_proposito_viaja_con_la_llamada_y_se_restaura(monkeypatch, llm_calls):
    _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
    await _ask(_guarded())
    with telemetry.purpose("tutor"):
        await _ask(_guarded())
        with telemetry.purpose("content_qa"):
            await _ask(_guarded())
        await _ask(_guarded())
    await _ask(_guarded())
    assert [r.purpose for r in llm_calls] == ["unknown", "tutor", "content_qa", "tutor", "unknown"]


# ── Privacidad: qué campos tiene el registro ──────────────────────────────────

PERMITIDOS = {
    "purpose", "provider", "model", "outcome", "error_kind", "http_status", "prompt_tokens",
    "completion_tokens", "total_tokens", "latency_ms", "cost_usd", "price_ref",
}


def test_el_registro_no_tiene_ni_persona_ni_texto():
    assert {f.name for f in dataclasses.fields(telemetry.CallRecord)} == PERMITIDOS
    assert set(LLMCall.__table__.columns.keys()) == PERMITIDOS | {"id", "created_at"}


async def test_nada_del_prompt_ni_de_la_respuesta_acaba_en_el_registro(monkeypatch, llm_calls):
    _http(monkeypatch, lambda r: httpx.Response(200, json={**OK, "choices": [{"message": {"content": "SECRETO-RESPUESTA"}}]}))
    await GuardedProvider(GroqProvider("k", "modelo-a", URL), None, 5).complete_named("SECRETO-SISTEMA", "SECRETO-USUARIO")
    await telemetry.flush()
    assert all(
        "SECRETO" not in str(v) for rec in llm_calls for v in dataclasses.astuple(rec)
    )


# ── La inserción real ─────────────────────────────────────────────────────────


async def test_la_insercion_real_guarda_la_fila_y_respeta_el_null(monkeypatch, db_engine, db_session):
    monkeypatch.setattr(telemetry, "AsyncSessionLocal", async_sessionmaker(bind=db_engine, expire_on_commit=False))
    await telemetry._insert(telemetry.build(provider="groq", model="m", outcome="error", error_kind="timeout", latency_ms=31000))
    await telemetry._insert(telemetry.build(provider="groq", model="m", outcome="ok", prompt_tokens=7, completion_tokens=3, total_tokens=10, latency_ms=250))
    rows = (await db_session.scalars(select(LLMCall).order_by(LLMCall.latency_ms))).all()
    assert [(r.outcome, r.error_kind, r.prompt_tokens, r.total_tokens, r.cost_usd) for r in rows] == [
        ("ok", None, 7, 10, None),
        ("error", "timeout", None, None, None),
    ]
    assert all(r.id is not None and r.created_at is not None and r.purpose == "unknown" for r in rows)
