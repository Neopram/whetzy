"""54.1: el registro de llamadas a un LLM (ADR-95 #3 y #8).

Lo que más importa no es que guarde, sino lo que NO hace: no guarda a la persona ni el texto, no
convierte un dato que falta en un 0, no inventa un coste, y no puede romper la respuesta al alumno.
"""

from __future__ import annotations

import dataclasses
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.llm_call import LLMCall
from app.services.ai import telemetry
from app.services.ai.provider import GroqProvider, GuardedProvider, NullProvider

URL = "https://api.test/v1"
OK = {"choices": [{"message": {"content": " hola "}}], "usage": {"prompt_tokens": 120, "completion_tokens": 30, "total_tokens": 150}}


_REAL_CLIENT = httpx.AsyncClient  # la clase de verdad, antes de que ningún test la sustituya


def _http(monkeypatch: pytest.MonkeyPatch, handler):
    """Hace que `httpx.AsyncClient` hable con `handler` en vez de con la red."""
    real = _REAL_CLIENT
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


async def test_la_latencia_es_el_tiempo_real_de_la_llamada_en_exito_y_en_error(monkeypatch, llm_calls):
    import time

    def lento(r):
        time.sleep(0.05)
        return httpx.Response(200, json=OK) if r.headers["authorization"] == "Bearer k" else httpx.Response(503)

    _http(monkeypatch, lento)
    await _ask(_guarded())
    assert llm_calls[0].latency_ms >= 45  # una `_ms` que devolviera siempre 0 no lo cumple
    llm_calls.clear()
    _http(monkeypatch, lambda r: (time.sleep(0.05), httpx.Response(503))[1])
    await _ask(_guarded())
    assert llm_calls[0].outcome == "error" and llm_calls[0].latency_ms >= 45


@pytest.mark.parametrize(
    ("usage", "esperado"),
    [
        (None, (None, None, None)),  # la API no manda `usage`
        ({}, (None, None, None)),
        ({"total_tokens": 150}, (None, None, 150)),  # solo el total: entrada y salida no se inventan
        ({"prompt_tokens": "mucho", "completion_tokens": -3, "total_tokens": True}, (None, None, None)),  # basura
        ({"prompt_tokens": "120", "completion_tokens": "3.5", "total_tokens": "150"}, (120, None, 150)),  # dígitos sí, decimal no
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
    # un registro con TODOS los campos rellenos, para que descartar cualquiera en `_insert` se note
    lleno = telemetry.CallRecord(
        purpose="tutor", provider="fallback-llm", model="modelo-b", outcome="ok", error_kind=None, http_status=None,
        prompt_tokens=7, completion_tokens=3, total_tokens=10, latency_ms=250,
        cost_usd=Decimal("0.00125000"), price_ref="https://precios.test/p@2026-11-01",
    )
    await telemetry._insert(lleno)
    rows = (await db_session.scalars(select(LLMCall).order_by(LLMCall.latency_ms))).all()
    sin_error, con_error = rows[0], rows[1]
    assert (con_error.outcome, con_error.error_kind, con_error.prompt_tokens, con_error.total_tokens, con_error.cost_usd) == ("error", "timeout", None, None, None)
    assert dataclasses.asdict(lleno) == {
        "purpose": sin_error.purpose, "provider": sin_error.provider, "model": sin_error.model, "outcome": sin_error.outcome,
        "error_kind": sin_error.error_kind, "http_status": sin_error.http_status, "prompt_tokens": sin_error.prompt_tokens,
        "completion_tokens": sin_error.completion_tokens, "total_tokens": sin_error.total_tokens,
        "latency_ms": sin_error.latency_ms, "cost_usd": Decimal(str(sin_error.cost_usd)).quantize(Decimal("0.00000001")),
        "price_ref": sin_error.price_ref,
    }
    assert all(r.id is not None and r.created_at is not None for r in rows)


# ── Revisión adversaria del 54.1: lo que faltaba ──────────────────────────────


async def test_una_llamada_cancelada_tambien_deja_su_registro_y_la_cancelacion_sigue(monkeypatch, llm_calls):
    import asyncio

    class Lento:
        name = "lento"

        async def complete(self, system, user, **kw):
            await asyncio.sleep(5)
            return "x"

    with pytest.raises(TimeoutError):  # asyncio.wait_for cancela por dentro y lo convierte
        await asyncio.wait_for(GuardedProvider(Lento(), None, 5).complete_named("s", "u"), 0.05)
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.provider, rec.outcome, rec.error_kind) == ("lento", "error", "cancelled")


async def test_una_redireccion_no_se_etiqueta_como_error_del_cliente(monkeypatch, llm_calls):
    _http(monkeypatch, lambda r: httpx.Response(302, headers={"location": "https://otro.test/"}))
    with pytest.raises(httpx.HTTPStatusError):
        await _guarded().complete_named("s", "u")
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.error_kind, rec.http_status) == ("http_other", 302)


async def test_el_cupo_sigue_contando_un_total_en_texto_de_digitos(monkeypatch):
    """Antes del 54.1 `int(...)` lo aceptaba; si dejara de contar, el cupo del tutor se saltaría."""
    body = {"choices": OK["choices"], "usage": {"total_tokens": "15"}}
    _http(monkeypatch, lambda r: httpx.Response(200, json=body))
    assert await GroqProvider("k", "modelo-a", URL).complete_with_tokens("s", "u") == ("hola", 15)


async def test_un_precio_absurdo_quita_el_coste_pero_conserva_la_fila(monkeypatch, llm_calls):
    from datetime import date

    from app.services.ai import llm_prices as lp

    e = lp.parse_entry(
        {"provider": "groq", "model": "modelo-a", "input_usd_per_mtok": 1e30, "output_usd_per_mtok": 1,
         "source_url": "https://precios.test/p", "verified_on": "2026-01-01", "valid_from": "2026-01-01"},
        today=date(2026, 11, 1),
    )
    assert e is not None  # el cargador lo acepta: es un número finito no negativo
    monkeypatch.setattr(lp, "load_prices", lambda: (e,))
    assert lp.cost_for("groq", "modelo-a", 10, 10, when=date(2026, 11, 1)) is None  # no cabe en cost_usd
    _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
    await _ask(_guarded())
    (rec,) = llm_calls  # la fila sigue, con sus tokens y su latencia
    assert (rec.outcome, rec.total_tokens, rec.cost_usd, rec.price_ref) == ("ok", 150, None, None)


async def test_si_calcular_el_coste_falla_la_fila_sobrevive_sin_coste(monkeypatch):
    from app.services.ai import llm_prices as lp

    monkeypatch.setattr(lp, "cost_for", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("precio roto")))
    rec = telemetry.build(provider="groq", model="m", outcome="ok", prompt_tokens=1, completion_tokens=1, total_tokens=2)
    assert (rec.total_tokens, rec.cost_usd, rec.price_ref) == (2, None, None)


async def test_deliver_se_traga_el_fallo_del_sumidero():
    """Directo: `flush()` ya ignora excepciones y taparía un `_deliver` sin su `try/except`."""
    async def roto(rec):
        raise RuntimeError("la base no responde")

    previous = telemetry.set_sink(roto)
    try:
        await telemetry._deliver(telemetry.build(provider="groq", model="m", outcome="ok"))
    finally:
        telemetry.set_sink(previous)


async def test_con_demasiados_registros_en_vuelo_se_descarta_en_vez_de_acumular(monkeypatch, llm_calls):
    import asyncio

    colgadas = [asyncio.ensure_future(asyncio.sleep(30)) for _ in range(telemetry.MAX_PENDING)]
    monkeypatch.setattr(telemetry, "_pending", set(colgadas))
    try:
        telemetry.note(provider="groq", model="m", outcome="ok")
        await asyncio.sleep(0)
        assert llm_calls == []  # no se encoló: la base va lenta y no se apilan más tareas sobre ella
    finally:
        for c in colgadas:
            c.cancel()
        await asyncio.gather(*colgadas, return_exceptions=True)


async def test_drain_espera_a_los_registros_en_vuelo_y_no_retiene_el_apagado(monkeypatch, llm_calls):
    import asyncio

    entregados = []

    async def lento(rec):
        await asyncio.sleep(0.05)
        entregados.append(rec)

    previous = telemetry.set_sink(lento)
    try:
        telemetry.note(provider="groq", model="m", outcome="ok")
        assert entregados == []
        await telemetry.drain()
        assert len(entregados) == 1  # sin `drain`, el cierre del bucle los perdía

        async def nunca(rec):
            await asyncio.sleep(30)

        telemetry.set_sink(nunca)
        telemetry.note(provider="groq", model="m", outcome="ok")
        inicio = asyncio.get_running_loop().time()
        await telemetry.drain(timeout=0.05)
        assert asyncio.get_running_loop().time() - inicio < 1  # una base muda no retiene el redeploy
    finally:
        telemetry.set_sink(previous)
        for task in list(telemetry._pending):
            task.cancel()
        await asyncio.gather(*list(telemetry._pending), return_exceptions=True)


def test_el_lifespan_vacia_los_registros_antes_de_cerrar_la_base():
    """Los tests corren sin `lifespan`, así que se comprueba el orden en su código: tras el `yield`,
    `telemetry.drain()` antes de `close_db()` (el sumidero necesita la base)."""
    import ast
    import inspect

    from app.main import lifespan

    fn = ast.parse(inspect.getsource(lifespan.__wrapped__ if hasattr(lifespan, "__wrapped__") else lifespan)).body[0]
    cuerpo = fn.body
    i = next(n for n, s in enumerate(cuerpo) if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield))
    esperas = [ast.unparse(s.value.value.func) for s in cuerpo[i + 1 :] if isinstance(s, ast.Expr) and isinstance(s.value, ast.Await)]
    assert esperas == ["telemetry.drain", "close_db"]


async def test_ni_en_error_ni_en_presupuesto_ni_en_los_logs_aparece_el_texto(monkeypatch, llm_calls, caplog):
    import logging

    caplog.set_level(logging.DEBUG)
    _http(monkeypatch, lambda r: httpx.Response(503))
    p = _guarded(limit=1)
    await p.complete_named("SECRETO-SISTEMA", "SECRETO-USUARIO")  # error 503
    await p.complete_named("SECRETO-SISTEMA", "SECRETO-USUARIO")  # presupuesto agotado
    await telemetry.flush()
    assert {r.outcome for r in llm_calls} == {"error", "budget_exhausted"}
    assert all("SECRETO" not in str(v) for rec in llm_calls for v in dataclasses.astuple(rec))
    assert "SECRETO" not in caplog.text



class _SharedDailyCounter:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}
        self.expiries: dict[str, int] = {}

    async def eval(self, script: str, numkeys: int, key: str, expires_at: int, limit: int):
        assert numkeys == 1
        current = self.values.get(key, 0)
        if current >= int(limit):
            return 0
        count = current + 1
        self.values[key] = count
        if count == 1:
            self.expiries[key] = int(expires_at)
        return 1


async def test_el_presupuesto_llm_de_produccion_se_comparte_entre_instancias(monkeypatch, llm_calls):
    """Dos instancias representan dos workers: el cupo de una se consume en común."""
    from datetime import UTC, datetime, timedelta

    import app.services.ai.provider as provider_module

    store = _SharedDailyCounter()
    monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "production")
    monkeypatch.setattr(provider_module, "get_shared_redis", lambda: store)
    calls = _http(monkeypatch, lambda r: httpx.Response(200, json=OK))
    first = _guarded(limit=1)
    second = _guarded(limit=1)

    _, provider1, _ = await first.complete_named("s", "u")
    _, provider2, _ = await second.complete_named("s", "u")
    await telemetry.flush()

    assert provider1 == "groq"
    assert provider2 == NullProvider.name
    assert len(calls) == 1
    (key, count), = list(store.values.items())
    reset = datetime.combine(
        datetime.now(UTC).date() + timedelta(days=1), datetime.min.time(), tzinfo=UTC
    )
    assert key == f"whetzy:production:llm:daily_calls:{datetime.now(UTC).date().isoformat()}"
    assert count == 1  # los rechazos no inflan el contador de llamadas permitidas
    assert store.expiries[key] == int(reset.timestamp())


async def test_si_redis_no_responde_el_presupuesto_llm_falla_cerrado(monkeypatch, llm_calls):
    import app.services.ai.provider as provider_module

    class _Unavailable:
        async def eval(self, *args, **kwargs):
            raise OSError("redis unavailable")

    monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "production")
    monkeypatch.setattr(provider_module, "get_shared_redis", lambda: _Unavailable())
    calls = _http(monkeypatch, lambda r: httpx.Response(200, json=OK))

    _, used_provider, _ = await _guarded(limit=1).complete_named("s", "u")
    await telemetry.flush()

    assert used_provider == NullProvider.name
    assert calls == []
    assert len(llm_calls) == 1
    assert llm_calls[0].outcome == "budget_exhausted"
