"""Las explicaciones no citan «el fragmento» (fila 39.47, 2026-11-06).

Las preguntas escritas desde un fragmento de fuente (ADR-59) dejaron frases como «El fragmento define el
rehost…» o «The passage states…»: el alumno no ve ningún fragmento, solo la pregunta. La explicación afirma el
hecho; la cita vive en el campo `source`. Guarda a cero en la práctica de AZ-900, AI-901 y DP-900.
"""

from __future__ import annotations

import json
import re

from app.services.content_loader import _content_root

FRAGMENT = re.compile(
    r"\b(el|este|del|al|dicho|ese)\s+(fragmento|pasaje|extracto)\b|\bfragmento\s+(dice|define|indica|afirma|describe|menciona)"
    r"|\b(the|this|that)\s+(fragment|passage|excerpt)\b|\baccording\s+to\s+the\s+(fragment|passage|excerpt)\b",
    re.IGNORECASE,
)
TRACKS = ("track44", "track45", "track46")


def fragment_mentions() -> list[str]:
    hits: list[str] = []
    root = _content_root() / "questions"
    for qfile in sorted(root.rglob("*.json")):
        if not qfile.parent.name.startswith(TRACKS) or "reservadas" in qfile.name:
            continue
        payload = json.loads(qfile.read_text(encoding="utf-8"))
        items = payload if isinstance(payload, list) else payload.get("questions", [])
        for q in items:
            if any(
                FRAGMENT.search(str(q.get(k) or ""))
                for k in ("explanation_es", "explanation_en")
            ):
                hits.append(str(q.get("id")))
    return sorted(set(hits))


def test_explanations_do_not_cite_the_fragment() -> None:
    hits = fragment_mentions()
    assert not hits, f"{len(hits)} explicaciones citan el fragmento: {hits[:15]}"


def test_the_guard_sees_the_phrases_it_exists_for() -> None:
    for frase in (
        "El fragmento define el rehost",
        "The fragment defines rehost",
        "Este pasaje dice que",
        "According to the excerpt",
    ):
        assert FRAGMENT.search(frase), frase
    assert not FRAGMENT.search("Un fragmento de código no es una consulta SQL")
