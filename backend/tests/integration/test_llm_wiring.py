"""54.1: los tres sitios que llaman a un LLM dejan su registro con su propósito.

Con un `GuardedProvider` de verdad sobre un transporte HTTP simulado: lo que se comprueba es el cableado
(que `purpose` se fije donde toca), no el proveedor, que ya prueba `tests/unit/test_llm_telemetry.py`.
"""

from __future__ import annotations

import httpx
import pytest

from app.models.content import Question
from app.services import content_agent
from app.services.ai import provider as provider_mod
from app.services.ai import telemetry
from app.services.ai import tutor as tutor_service
from app.services.ai.provider import GroqProvider, GuardedProvider
from app.services.content_qa import _llm_check

BASE = "/api/v1/tutor"
USO = {"prompt_tokens": 200, "completion_tokens": 40, "total_tokens": 240}


@pytest.fixture
def groq_simulado(monkeypatch):
    """Un `GuardedProvider` con Groq simulado; devuelve las peticiones que llegaron al transporte.

    Lo que contesta el modelo se cambia con `llegaron.contenido` (el control de calidad espera un objeto
    JSON y el generador una lista)."""
    real = httpx.AsyncClient

    class Llegaron(list):
        contenido = "texto de la respuesta"

    llegaron = Llegaron()

    def handler(request: httpx.Request) -> httpx.Response:
        llegaron.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": llegaron.contenido}}], "usage": USO})

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    guarded = GuardedProvider(GroqProvider("k", "modelo-a", "https://api.test/v1"), None, 50)
    monkeypatch.setattr(tutor_service, "get_provider", lambda: guarded)
    monkeypatch.setattr(provider_mod, "get_provider", lambda: guarded)
    monkeypatch.setattr(content_agent, "get_provider", lambda: guarded)
    return llegaron


async def test_el_tutor_deja_su_registro_con_proposito_tutor(client, plus_auth_headers, content_seed, groq_simulado, llm_calls):
    res = await client.post(f"{BASE}/explain", json={"question_id": content_seed["question_id"]}, headers=plus_auth_headers)
    assert res.status_code == 200, res.text
    await telemetry.flush()
    assert len(groq_simulado) == 1
    (rec,) = llm_calls
    assert (rec.purpose, rec.provider, rec.model, rec.outcome) == ("tutor", "groq", "modelo-a", "ok")
    assert (rec.prompt_tokens, rec.completion_tokens, rec.total_tokens) == (200, 40, 240)


async def test_el_control_de_calidad_deja_su_registro_con_proposito_content_qa(db_session, content_seed, groq_simulado, llm_calls):
    groq_simulado.contenido = '{"distractor_quality": "ok", "difficulty_ok": true, "source_grounded": true}'
    q = await db_session.get(Question, content_seed["question_id"])
    await _llm_check(q, None)
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.purpose, rec.outcome) == ("content_qa", "ok")


async def test_el_generador_de_contenido_deja_su_registro_con_proposito_content_agent(db_session, content_seed, groq_simulado, llm_calls):
    groq_simulado.contenido = "[]"
    await content_agent.generate_questions(db_session, content_seed["skill_id"], "texto de la fuente", "Fuente", n=1)
    await telemetry.flush()
    (rec,) = llm_calls
    assert (rec.purpose, rec.outcome) == ("content_agent", "ok")
