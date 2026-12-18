"""Content Studio, borradores (Slice 3): validar un cambio, ver su efecto y obtener un parche.

Lo que más importa: (1) el parche se aplica de verdad con `git apply`, también sobre un fichero real
del banco; (2) cambia solo lo editado, sin reformatear nada; (3) nada se guarda: ni el fichero ni la base.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.core.authz import route_policies
from app.core.security import create_access_token
from app.main import app
from app.models.content import Question
from app.models.session import Response, StudySession
from app.services import content_studio as studio
from app.services.content_loader import student_view

API = "/api/v1/admin/content/studio"
REAL = "questions/track01_python_basics/mod0101_variables.json"
needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git no está instalado")


def _mcq(i: int = 1, **over):
    base = {
        "id": f"q{i}",
        "skill_id": "sk010101",
        "type": "mcq",
        "difficulty_tier": "easy",
        "question_es": "¿Cuál es un identificador válido en Python?",
        "question_en": "Which is a valid identifier in Python?",
        "options_es": ["2var", "my-var", "class", "_my_var"],
        "options_en": ["2var", "my-var", "class", "_my_var"],
        "correct_index": 3,
        "explanation_es": "Porque empieza con guion bajo.",
        "explanation_en": "Because it starts with an underscore.",
        "source": "docs.python.org",
        "expected_time_ms": 15000,
        "weight": 1.0,  # un decimal que un reserializado ingenuo escribiría como 1
    }
    base.update(over)
    return base


def _canon(payload) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def _write_canon(path: Path, payload) -> None:
    """Escribe el fichero en su forma canonica, byte a byte.

    `Path.write_text()` traduce "\n" a "\r\n" en Windows, y el estudio de
    contenido lee los bytes crudos a proposito: un fichero con los finales de
    linea cambiados no es canonico y no debe producir un parche. Escribir con
    `newline="\n"` deja el fixture igual en todas las plataformas.
    """
    path.write_text(_canon(payload), encoding="utf-8", newline="\n")


@pytest.fixture
def raiz(tmp_path, monkeypatch):
    (tmp_path / "questions" / "t1").mkdir(parents=True)
    _write_canon(tmp_path / "questions" / "t1" / "a.json", [_mcq(1), _mcq(2), {"id": "x3", "type": "fill_blank_exec", "question_es": "a", "question_en": "b"}])
    _write_canon(tmp_path / "questions" / "t1" / "b.json", {"meta": "m", "questions": [_mcq(4)]})
    # A proposito en formato NO canonico: este fichero debe ser rechazado.
    (tmp_path / "questions" / "t1" / "compacto.json").write_text(json.dumps([_mcq(5)]), encoding="utf-8", newline="\n")
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    return tmp_path


def _git_apply(patch: str, relfile: str, original: str, tmp: Path) -> str:
    """Aplica `patch` a `original` en un repo git de verdad y devuelve el fichero resultante."""
    repo = tmp / "repo"
    f = repo / "content" / relfile
    f.parent.mkdir(parents=True)
    f.write_text(original, encoding="utf-8", newline="\n")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "p.patch").write_text(patch, encoding="utf-8", newline="\n")
    subprocess.run(["git", "apply", "--check", "p.patch"], cwd=repo, check=True)
    subprocess.run(["git", "apply", "p.patch"], cwd=repo, check=True)
    return f.read_text(encoding="utf-8")


# ── El parche ─────────────────────────────────────────────────────────────────


@needs_git
def test_el_parche_se_aplica_con_git_y_deja_el_fichero_como_el_borrador(raiz, tmp_path):
    original = (raiz / "questions/t1/a.json").read_text(encoding="utf-8")
    out = studio.build_patch("questions/t1/a.json", [(1, {"explanation_es": "Ñandú: ¿por qué?", "correct_index": 0})])
    result = _git_apply(out["patch"], "questions/t1/a.json", original, tmp_path)
    expected = json.loads(original)
    expected[1]["explanation_es"], expected[1]["correct_index"] = "Ñandú: ¿por qué?", 0
    assert result == _canon(expected)


@needs_git
def test_sobre_un_fichero_real_del_banco_el_parche_aplica_y_toca_solo_lo_editado(tmp_path, monkeypatch):
    # Contenido real, pero una COPIA: si `build_patch` escribiera por error, no tocaría el repositorio
    # (una mutación de prueba sí lo hizo el 2026-11-01 sobre mod0101_variables.json).
    real = studio.content_root() / REAL
    copia = tmp_path / "content"
    (copia / REAL).parent.mkdir(parents=True)
    (copia / REAL).write_bytes(real.read_bytes())
    monkeypatch.setenv("CONTENT_DIR", str(copia))
    original = (copia / REAL).read_text(encoding="utf-8")
    first = json.loads(original)
    first = first if isinstance(first, list) else first["questions"]
    new_text = first[0]["explanation_es"] + " (revisado)"
    out = studio.build_patch(REAL, [(0, {"explanation_es": new_text})])
    result = _git_apply(out["patch"], REAL, original, tmp_path)
    changed = [
        (a, b) for a, b in zip(original.splitlines(), result.splitlines(), strict=True) if a != b
    ]
    assert len(changed) == 1 and new_text in changed[0][1]  # una línea, ninguna otra reformateada
    assert out["changes"][0]["fields"] == ["explanation_es"]


def test_un_decimal_o_la_acentuacion_no_se_reescriben(raiz):
    out = studio.build_patch("questions/t1/a.json", [(0, {"source": "otra fuente"})])
    lines = out["patch"].splitlines()
    assert "\\u" not in out["patch"]
    # El decimal sigue siendo `1.0` (un reserializado ingenuo lo escribiría `1`): sale como contexto, no como cambio.
    assert any(l.startswith(" ") and '"weight": 1.0' in l for l in lines)
    assert [l for l in lines if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))] == [
        '-    "source": "docs.python.org",',
        '+    "source": "otra fuente",',
    ]


def test_diff_clasifica_el_impacto_por_dimension_sin_cambiar_el_bump_legacy(raiz):
    presentation = studio.build_patch(
        "questions/t1/a.json", [(0, {"explanation_es": "Explicación revisada"})]
    )["changes"][0]["revision_impact"]
    assert presentation["presentation"]["changed"] is True
    assert presentation["grader"]["changed"] is False
    assert presentation["model"]["changed"] is False
    assert presentation["delivery"]["changed"] is False
    assert presentation["provenance"]["changed"] is False

    grader = studio.build_patch(
        "questions/t1/a.json", [(0, {"correct_index": 1})]
    )["changes"][0]["revision_impact"]
    assert grader["grader"]["changed"] is True
    assert grader["presentation"]["changed"] is False
    assert grader["model"]["changed"] is False
    assert grader["delivery"]["changed"] is False


def test_un_borrador_que_no_cambia_nada_no_genera_parche(raiz):
    out = studio.build_patch("questions/t1/a.json", [(0, {"source": "docs.python.org"})])
    assert out == {"patch": "", "changes": []}


def test_un_fichero_con_envoltorio_se_edita_dentro_de_su_clave(raiz):
    out = studio.build_patch("questions/t1/b.json", [(0, {"explanation_en": "New"})])
    assert out["changes"][0]["id"] == "q4" and '"explanation_en": "New"' in out["patch"]


# ── Lo que no se acepta ───────────────────────────────────────────────────────


@pytest.mark.parametrize("campo", ["id", "skill_id", "type", "difficulty_tier", "expected_time_ms", "no_existe"])
def test_solo_se_editan_los_campos_permitidos(raiz, campo):
    with pytest.raises(studio.StudioEditError) as e:
        studio.build_patch("questions/t1/a.json", [(0, {campo: "x"})])
    assert e.value.code == "field_not_editable"


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        ({"options_es": "no es lista"}, "bad_value"),
        ({"options_es": ["a", 1, "c", "d"]}, "bad_value"),
        ({"options_es": [str(n) for n in range(9)]}, "bad_value"),
        ({"correct_index": True}, "bad_value"),
        ({"correct_index": "2"}, "bad_value"),
        ({"question_es": 5}, "bad_value"),
        ({"explanation_es": "x" * (studio.MAX_FIELD_CHARS + 1)}, "too_long"),
        ({}, "empty_edit"),
    ],
)
def test_valores_malos_se_rechazan_con_un_codigo_estable(raiz, fields, code):
    with pytest.raises(studio.StudioEditError) as e:
        studio.build_patch("questions/t1/a.json", [(0, fields)])
    assert e.value.code == code


def test_indice_tipo_formato_y_duplicados(raiz):
    def code(path, edits):
        with pytest.raises(studio.StudioEditError) as e:
            studio.build_patch(path, edits)
        return e.value.code

    assert code("questions/t1/a.json", [(9, {"source": "x"})]) == "bad_index"
    assert code("questions/t1/a.json", [(2, {"source": "x"})]) == "type_not_editable"  # ejecutable
    assert code("questions/t1/a.json", [(0, {"source": "x"}), (0, {"source": "y"})]) == "duplicate_index"
    assert code("questions/t1/compacto.json", [(0, {"source": "x"})]) == "not_canonical_format"
    with pytest.raises(studio.StudioPathError):
        studio.build_patch("curriculum/tracks.json", [(0, {"source": "x"})])


# ── Validación del borrador ───────────────────────────────────────────────────


def test_validar_un_borrador_usa_la_pregunta_como_quedaria(raiz):
    assert studio.validate_edit("questions/t1/a.json", 0, {"source": "otra"})["issues"] == []
    v = studio.validate_edit("questions/t1/a.json", 0, {"options_es": ["a1", "b2", "c3"]})
    assert {"OPT_COUNT_ES"} <= {i["code"] for i in v["issues"]}


# ── Qué pasa al desplegar ─────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("campo", "valor", "sube"),
    [
        ("question_es", "otro enunciado largo", True),
        ("question_en", "another long stem", True),
        ("options_es", ["a1", "b2", "c3", "d4"], True),
        ("options_en", ["a1", "b2", "c3", "d4"], True),
        ("correct_index", 1, True),
        ("explanation_es", "otra explicación", True),
        ("explanation_en", "another explanation", True),
        ("source", "otra fuente", False),  # la fuente no es lo que ve el alumno: no sube versión
    ],
)
def test_sube_la_version_exactamente_cuando_el_loader_la_subiria(raiz, campo, valor, sube):
    out = studio.build_patch("questions/t1/a.json", [(0, {campo: valor})])
    assert out["changes"][0]["bumps_version"] is sube
    # y es lo mismo que decide el loader: el campo está o no en lo que él compara
    assert (campo in student_view(_mcq())) is sube


def test_los_efectos_dicen_version_respuestas_y_calibracion():
    cambio = {"fields": ["question_es", "correct_index"], "bumps_version": True}
    e = studio.effects(cambio, {"content_version": 2, "elo_updates": 5, "responses": 3})
    assert (e["from_version"], e["to_version"], e["responses"], e["elo_updates"]) == (2, 3, 3, 5)
    assert e["notes"] == ["version_bump", "old_responses_keep_old_version", "calibration_not_reseeded", "answer_key_changed"]
    solo_fuente = studio.effects({"fields": ["source"], "bumps_version": False}, {"content_version": 2, "elo_updates": 5, "responses": 3})
    assert solo_fuente["notes"] == [] and solo_fuente["to_version"] == 2
    nueva = studio.effects(cambio, None)
    assert nueva["in_database"] is False and nueva["from_version"] is None and nueva["to_version"] is None
    sin_datos = studio.effects(cambio, {"content_version": 1, "elo_updates": 0, "responses": 0})
    assert sin_datos["notes"] == ["version_bump", "answer_key_changed"]


# ── API ───────────────────────────────────────────────────────────────────────


def _bearer(u):
    return {"Authorization": f"Bearer {create_access_token(u.id)}"}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.mark.asyncio
async def test_la_api_de_borradores_exige_dueno_con_2fa(client, user, owner, raiz):
    body = {"path": "questions/t1/a.json", "index": 0, "fields": {"source": "x"}}
    for path, payload in (("validate", body), ("diff", {"path": body["path"], "edits": [{"index": 0, "fields": body["fields"]}]})):
        assert (await client.post(f"{API}/{path}", json=payload)).status_code in (401, 403)
        assert (await client.post(f"{API}/{path}", json=payload, headers=_bearer(user))).status_code == 403
        r = await client.post(f"{API}/{path}", json=payload, headers=_bearer(owner))  # dueño sin 2FA
        assert r.status_code == 403 and "2fa_required" in r.text


@pytest.mark.asyncio
async def test_diff_devuelve_parche_y_efectos_y_no_guarda_nada(client, owner2fa, raiz, db_session, content_seed):
    # La pregunta de la base comparte id con la del fichero, con respuestas reales detrás.
    q = await db_session.get(Question, content_seed["question_id"])
    q.content_version, q.elo_updates = 2, 7
    path = raiz / "questions" / "t1" / "a.json"
    _write_canon(path, [_mcq(1, id=content_seed["question_id"])])
    s = StudySession(user_id=owner2fa.id, mode="study")
    db_session.add(s)
    await db_session.flush()
    db_session.add_all(
        Response(session_id=s.id, question_id=q.id, correct=True, grade=3, response_time_ms=1) for _ in range(3)
    )
    await db_session.commit()
    antes = (_sha(path), await db_session.scalar(select(func.count()).select_from(Response)), q.content_version)

    r = await client.post(
        f"{API}/diff",
        json={"path": "questions/t1/a.json", "edits": [{"index": 0, "fields": {"correct_index": 1}}]},
        headers=_bearer(owner2fa),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["patch"].startswith("--- a/content/questions/t1/a.json")
    eff = body["changes"][0]["effects"]
    dimensions = body["changes"][0]["revision_impact"]
    assert dimensions["grader"]["changed"] is True
    assert dimensions["presentation"]["changed"] is False
    assert dimensions["model"]["changed"] is False
    assert dimensions["delivery"]["changed"] is False
    assert (eff["from_version"], eff["to_version"], eff["responses"], eff["elo_updates"]) == (2, 3, 3, 7)
    assert eff["notes"] == ["version_bump", "old_responses_keep_old_version", "calibration_not_reseeded", "answer_key_changed"]

    v = await client.post(
        f"{API}/validate", json={"path": "questions/t1/a.json", "index": 0, "fields": {"correct_index": 1}}, headers=_bearer(owner2fa)
    )
    assert v.status_code == 200 and v.json()["checked"] is True

    await db_session.refresh(q)
    despues = (_sha(path), await db_session.scalar(select(func.count()).select_from(Response)), q.content_version)
    assert despues == antes  # ni el fichero ni la base cambiaron


@pytest.mark.asyncio
async def test_los_errores_salen_como_422_con_codigo_y_la_ruta_fuera_de_content_como_404(client, owner2fa, raiz):
    h = _bearer(owner2fa)
    r = await client.post(f"{API}/diff", json={"path": "questions/t1/a.json", "edits": [{"index": 0, "fields": {"id": "otra"}}]}, headers=h)
    assert r.status_code == 422 and r.json()["detail"] == {"code": "field_not_editable", "detail": "id"}
    r = await client.post(f"{API}/diff", json={"path": "../etc/passwd", "edits": [{"index": 0, "fields": {"source": "x"}}]}, headers=h)
    assert r.status_code == 404
    r = await client.post(f"{API}/diff", json={"path": "questions/t1/a.json", "edits": [], "extra": 1}, headers=h)
    assert r.status_code == 422  # lista vacía y campo de más


@pytest.mark.asyncio
async def test_el_fichero_trae_lo_que_la_base_sabe_de_cada_pregunta(client, owner2fa, raiz, db_session, content_seed):
    _write_canon(raiz / "questions" / "t1" / "a.json", [_mcq(1, id=content_seed["question_id"]), _mcq(2)])
    r = await client.get(f"{API}/file", params={"path": "questions/t1/a.json"}, headers=_bearer(owner2fa))
    rows = r.json()["items"]
    assert rows[0]["db"] == {"content_version": 1, "elo_updates": 0, "responses": 0}
    assert rows[1]["db"] is None  # la base no la tiene


def test_rutas_del_studio_son_de_admin_y_los_unicos_post_son_calculos():
    rutas = {k: v for k, v in route_policies(app).items() if f" {API}/" in k}
    assert set(rutas) == {f"GET {API}/tree", f"GET {API}/file", f"POST {API}/validate", f"POST {API}/diff"}
    assert set(rutas.values()) == {"admin"}
