"""La puerta del motor con alumnos simulados (51.3).

Varias semillas y umbrales anchos (el patrón de `test_irt_parameter_recovery`):
no calibra nada, vigila que un cambio del motor no empeore lo que el alumno
ve. Las cifras de partida, medidas el 2026-10-28 con 5 semillas, están en
`docs/ml/engine-sim.json`; cada umbral deja margen sobre ellas.
"""

from __future__ import annotations

from typing import Any

import pytest

from app.ml.engine_metrics import elo_spearman, report
from app.ml.simulator import simulate

SEEDS = (1, 2, 3)


@pytest.fixture(scope="module")
def reports() -> list[dict[str, Any]]:
    return [report(simulate(seed=s, learners_per_profile=20, days=45), placement_seed=s) for s in SEEDS]


pytestmark = pytest.mark.slow


def test_el_adivinador_no_se_queda_en_fuerte(reports: list[dict[str, Any]]) -> None:
    for r in reports:
        assert r["perfiles"]["adivinador"]["skills_fuertes_estables"] == 0


def test_casi_nunca_dice_fuerte_a_quien_no_recuerda(reports: list[dict[str, Any]]) -> None:
    # Medido: 0,4–0,8 %.
    for r in reports:
        assert r["fuerte_falso_total"] <= 0.03, r["fuerte_falso_total"]


def test_el_experto_no_tarda_mas_que_el_principiante(reports: list[dict[str, Any]]) -> None:
    for r in reports:
        p = r["perfiles"]
        assert p["experto"]["respuestas_hasta_banda_estable"] <= p["principiante"]["respuestas_hasta_banda_estable"]


def test_el_repaso_llega_cuando_aun_se_recuerda(reports: list[dict[str, Any]]) -> None:
    """FSRS apunta a recordar el 90 %; medido 0,87–0,91 en quien aprende y olvida (semilla 12: 0,85)."""
    for r in reports:
        for name in ("principiante", "olvidadizo"):
            assert 0.8 <= r["perfiles"][name]["acierto_en_repaso"] <= 0.97, (name, r["perfiles"][name])


def test_bkt_no_se_descalibra_mas(reports: list[dict[str, Any]]) -> None:
    # Medido: ECE 0,107–0,112. Mejorarlo es de 51.4; empeorarlo, no.
    for r in reports:
        assert r["ece_bkt"] <= 0.15, r["ece_bkt"]


def test_la_prueba_de_nivel_son_20_preguntas_y_acota_theta(reports: list[dict[str, Any]]) -> None:
    # Medido: RMSE 0,53–0,60 (sin preguntas, el prior N(0, 1) daría ~1).
    for r in reports:
        pn = r["prueba_de_nivel"]
        assert pn["preguntas_max"] == 20
        assert pn["theta_rmse"] <= 0.75, pn


@pytest.mark.parametrize("seed", SEEDS)
def test_el_elo_de_las_preguntas_aprende_su_dificultad_con_el_grupo_de_control(seed: int) -> None:
    """Verificador §7: con la cohorte normal el Elo de las preguntas apenas
    ordena (es de 51.4), así que la puerta no lo veía. Con alumnos que no
    aprenden, sí: medido 0,91–0,98. Un Elo inerte lo deja cerca de 0."""
    rho = elo_spearman(simulate(seed=seed, learners_per_profile=80, days=45, profiles=("control",)))
    assert rho is not None and rho >= 0.8, rho
