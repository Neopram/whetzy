"""51.1: una sola regla de la banda de una skill, en el servidor (ADR-60, ADR-63).

Dueño, 2026-10-28: para la banda solo cuenta la práctica, como para la puerta de
`is_mastered`; un duelo mueve el dominio pero no da banda por sí solo. Los casos
viven en `frontend/src/lib/evidenceBand.cases.json` y los lee también la app
(`evidenceBand.paridad.test.ts`): si una de las dos reglas cambia, una de las
dos suites se pone en rojo.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core.mastery import evidence_band, is_mastered

CASES = json.loads(
    (Path(__file__).resolve().parents[3] / "frontend" / "src" / "lib" / "evidenceBand.cases.json").read_text("utf-8")
)["cases"]


@pytest.mark.parametrize("case", CASES, ids=[c["why"] for c in CASES])
def test_banda_de_la_tabla_compartida(case: dict[str, object]) -> None:
    assert (
        evidence_band(
            p_known=float(case["p_known"]),  # type: ignore[arg-type]
            practice_attempts=int(case["practice_attempts"]),  # type: ignore[call-overload]
            attempts=int(case["attempts"]),  # type: ignore[call-overload]
            correct_count=int(case["correct_count"]),  # type: ignore[call-overload]
        )
        == case["band"]
    )


def test_fuerte_implica_dominada() -> None:
    for c in CASES:
        if c["band"] == "strong":
            assert is_mastered(c["p_known"], c["practice_attempts"])


def test_la_tabla_cubre_las_tres_bandas_y_el_caso_de_los_duelos() -> None:
    assert {c["band"] for c in CASES} == {"strong", "developing", "insufficient"}
    assert any(c["practice_attempts"] == 0 and c["attempts"] >= 7 for c in CASES)
