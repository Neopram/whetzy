"""Content Studio, lado lectura (Slice 2, modelo A de `docs/COMMAND_CENTER.md` §6).

Dos cosas que importan más que el happy path: que ninguna ruta pueda leer fuera de
`content/` y que el Studio no ofrezca ninguna forma de escribir.
"""

from __future__ import annotations

import json
import os

import pytest

from app.core.authz import route_policies
from app.core.security import create_access_token
from app.main import app
from app.services import content_studio as studio

API = "/api/v1/admin/content/studio"


def _mcq(**over):
    base = {
        "id": "q1",
        "type": "mcq",
        "question_es": "¿Cuál es un identificador válido en Python?",
        "question_en": "Which is a valid identifier in Python?",
        "options_es": ["2var", "my-var", "class", "_my_var"],
        "options_en": ["2var", "my-var", "class", "_my_var"],
        "correct_index": 3,
        "explanation_es": "Porque empieza con guion bajo.",
        "explanation_en": "Because it starts with an underscore.",
        "source": "docs.python.org",
        "difficulty_tier": "easy",
    }
    base.update(over)
    return base


@pytest.fixture
def raiz(tmp_path, monkeypatch):
    """Un `content/` mínimo en un directorio temporal."""
    (tmp_path / "questions" / "t1").mkdir(parents=True)
    (tmp_path / "lessons").mkdir()
    (tmp_path / "glossary").mkdir()
    (tmp_path / "curriculum").mkdir()
    (tmp_path / "curriculum" / "tracks.json").write_text("{}", encoding="utf-8")
    (tmp_path / "questions" / "t1" / "a.json").write_text(
        json.dumps([_mcq(), _mcq(id="q2")]), encoding="utf-8"
    )
    (tmp_path / "questions" / "t1" / "b.json").write_text(
        json.dumps({"questions": [_mcq(id="q3")]}), encoding="utf-8"
    )
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    return tmp_path


# ── Rutas: nada sale de content/<sección>/ ───────────────────────────────────


@pytest.mark.parametrize(
    "rel",
    [
        "",
        "/etc/passwd",
        "\\windows\\win.ini",
        "questions/../../etc/passwd",
        "questions/../curriculum/tracks.json",  # existe, pero no es una sección legible
        "curriculum/tracks.json",
        "questions/t1",  # carpeta
        "questions/t1/a.txt",
        "questions/t1/falta.json",
        "questions\x00/t1/a.json",
    ],
)
def test_resolve_file_rechaza_lo_que_no_es_contenido(raiz, rel):
    with pytest.raises(studio.StudioPathError):
        studio.resolve_file(rel)


def test_un_enlace_simbolico_no_saca_la_lectura_de_la_carpeta(raiz, tmp_path_factory):
    fuera = tmp_path_factory.mktemp("fuera") / "secreto.json"
    fuera.write_text("[]", encoding="utf-8")
    enlace = raiz / "questions" / "t1" / "enlace.json"
    try:
        os.symlink(fuera, enlace)
    except OSError:
        pytest.skip("el sistema de ficheros no permite enlaces simbólicos")
    with pytest.raises(studio.StudioPathError):
        studio.resolve_file("questions/t1/enlace.json")
    assert "questions/t1/enlace.json" not in {f.path for f in studio.list_files()}


def test_resolve_file_acepta_un_fichero_de_contenido(raiz):
    assert studio.resolve_file("questions/t1/a.json").name == "a.json"


# ── Árbol ─────────────────────────────────────────────────────────────────────


def test_list_files_cuenta_las_dos_formas_del_banco(raiz):
    by_path = {f.path: f for f in studio.list_files()}
    assert by_path["questions/t1/a.json"].items == 2  # lista
    assert by_path["questions/t1/b.json"].items == 1  # {"questions": [...]}
    assert {f.section for f in by_path.values()} == {"questions"}


def test_un_fichero_ilegible_se_muestra_no_se_esconde(raiz):
    (raiz / "questions" / "t1" / "roto.json").write_text("{no es json", encoding="utf-8")
    roto = {f.path: f for f in studio.list_files()}["questions/t1/roto.json"]
    assert roto.items == -1


def test_el_bom_del_banco_no_rompe_la_lectura(raiz):
    p = raiz / "questions" / "t1" / "bom.json"
    p.write_bytes(b"\xef\xbb\xbf" + json.dumps([_mcq(id="qb")]).encode("utf-8"))
    assert studio.read_file("questions/t1/bom.json")["items"][0]["item"]["id"] == "qb"


# ── Validación ────────────────────────────────────────────────────────────────


def _codes(item):
    return {i["code"] for i in studio.validate_item(item)["issues"]}


def test_una_pregunta_correcta_no_trae_avisos():
    v = studio.validate_item(_mcq())
    assert v["checked"] is True and v["issues"] == []


def test_tres_opciones_es_critical():
    v = studio.validate_item(_mcq(options_es=["a1", "b2", "c3"]))
    assert {"severity": "CRITICAL", "code": "OPT_COUNT_ES"} == {
        k: next(i for i in v["issues"] if i["code"] == "OPT_COUNT_ES")[k] for k in ("severity", "code")
    }


def test_sin_nivel_o_expert_no_es_un_nivel_malo_pero_uno_inventado_si():
    # Medido el 2026-11-01: 5335 preguntas sin `difficulty_tier` y 158 `expert`; el loader
    # las acepta (por defecto `medium`, `expert` en ELO_TIER_PRIOR).
    sin_nivel = _mcq()
    del sin_nivel["difficulty_tier"]
    assert "BAD_DIFFICULTY_TIER" not in _codes(sin_nivel)
    assert "BAD_DIFFICULTY_TIER" not in _codes(_mcq(difficulty_tier="expert"))
    assert "BAD_DIFFICULTY_TIER" in _codes(_mcq(difficulty_tier="imposible"))


@pytest.mark.parametrize("tipo", ["fill_blank_exec", "code_output", "true_false", "sql_exec", "fix_bug"])
def test_lo_que_no_se_puede_validar_se_dice_no_se_da_por_bueno(tipo):
    v = studio.validate_item({"id": "x", "type": tipo})
    assert v == {"checked": False, "reason": "no_validator_for_type", "issues": []}


def test_multiple_choice_se_valida_igual_que_mcq():
    assert studio.validate_item(_mcq(type="multiple_choice"))["checked"] is True


def test_el_resto_de_secciones_no_lleva_validacion(raiz):
    (raiz / "glossary" / "g.json").write_text(json.dumps([{"id": "g1", "term_es": "x"}]), encoding="utf-8")
    assert studio.read_file("glossary/g.json")["items"][0]["validation"] is None


# ── API: solo dueño con 2FA, y solo lectura ──────────────────────────────────


def _bearer(u):
    return {"Authorization": f"Bearer {create_access_token(u.id)}"}


@pytest.mark.asyncio
async def test_sin_sesion_o_sin_ser_dueno_o_sin_2fa_no_se_lee(client, user, owner):
    assert (await client.get(f"{API}/tree")).status_code in (401, 403)
    assert (await client.get(f"{API}/tree", headers=_bearer(user))).status_code == 403
    r = await client.get(f"{API}/tree", headers=_bearer(owner))  # dueño sin 2FA
    assert r.status_code == 403 and "2fa_required" in r.text
    r = await client.get(f"{API}/file", params={"path": "questions/t1/a.json"}, headers=_bearer(owner))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_el_dueno_con_2fa_lee_el_arbol_y_un_fichero(client, owner2fa, raiz):
    h = _bearer(owner2fa)
    tree = (await client.get(f"{API}/tree", headers=h)).json()
    assert tree["total_files"] == 2 and tree["unreadable"] == 0
    r = await client.get(f"{API}/file", params={"path": "questions/t1/a.json"}, headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["validator"] == "content_qa.structural"
    assert [i["item"]["id"] for i in body["items"]] == ["q1", "q2"]
    assert body["items"][0]["validation"]["checked"] is True


@pytest.mark.asyncio
async def test_la_api_responde_404_a_un_recorrido_de_rutas(client, owner2fa, raiz):
    h = _bearer(owner2fa)
    for rel in ("../curriculum/tracks.json", "questions/../curriculum/tracks.json", "/etc/passwd"):
        r = await client.get(f"{API}/file", params={"path": rel}, headers=h)
        assert r.status_code == 404, rel


@pytest.mark.asyncio
async def test_un_json_roto_es_422_no_un_500(client, owner2fa, raiz):
    (raiz / "questions" / "t1" / "roto.json").write_text("{no es json", encoding="utf-8")
    r = await client.get(f"{API}/file", params={"path": "questions/t1/roto.json"}, headers=_bearer(owner2fa))
    assert r.status_code == 422


def test_el_studio_no_tiene_ninguna_ruta_que_escriba_y_todas_son_de_admin():
    """Modelo A: si alguien añade un POST/PUT/PATCH/DELETE aquí, este test lo dice."""
    rutas = {k: v for k, v in route_policies(app).items() if f" {API}/" in k}
    assert len(rutas) == 2, rutas  # /tree y /file: si cambia el número, que se mire a propósito
    assert {k.split()[0] for k in rutas} == {"GET"}, rutas
    assert set(rutas.values()) == {"admin"}, rutas
