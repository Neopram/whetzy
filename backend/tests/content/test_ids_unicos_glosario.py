"""Los IDs explícitos y sintetizados del glosario deben ser únicos en todo el corpus.

El loader genera `gl{track_num}_{order:02d}` para entradas sin `id`.
Esta guarda replica esa regla para detectar colisiones antes de cargar el corpus.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any


GLOSARIO = Path(__file__).resolve().parents[3] / "content" / "glossary"


def _ids_por_fichero(directorio: Path) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fichero in sorted(directorio.rglob("*.json")):
        payload = json.loads(fichero.read_text(encoding="utf-8"))
        is_list = isinstance(payload, list)
        terminos = payload if is_list else payload.get("terms", [])
        file_track_id = None if is_list else payload.get("track_id")

        for order, term in enumerate(terminos, start=1):
            if not isinstance(term, dict):
                continue
            track_id = term.get("track_id", file_track_id)
            if "id" in term:
                term_id = term["id"]
            else:
                track_num = track_id.replace("track", "") if track_id else "00"
                term_id = f"gl{track_num}_{order:02d}"
            relative_path = fichero.relative_to(directorio).as_posix()
            ids[str(term_id)].append(relative_path)
    return ids


def repetidos(directorio: Path) -> dict[str, list[str]]:
    return {term_id: files for term_id, files in _ids_por_fichero(directorio).items() if len(files) > 1}


def test_ningun_id_explicito_ni_sintetizado_se_repite_en_el_corpus() -> None:
    malos = repetidos(GLOSARIO)
    assert not malos, (
        f"{len(malos)} IDs de glosario repetidos (prefijo recomendado: glNN_): "
        + "; ".join(f"{term_id} en {files}" for term_id, files in list(malos.items())[:5])
    )


def test_la_guarda_detecta_un_id_explicito_repetido(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_text(
        json.dumps({"terms": [{"id": "glos001"}]}),
        encoding="utf-8",
    )
    (tmp_path / "b.json").write_text(
        json.dumps({"terms": [{"id": "glos001"}, {"id": "gl22_01"}]}),
        encoding="utf-8",
    )
    assert repetidos(tmp_path) == {"glos001": ["a.json", "b.json"]}


def test_la_guarda_detecta_colisiones_de_ids_sintetizados(tmp_path: Path) -> None:
    (tmp_path / "track16-a.json").write_text(
        json.dumps([{"track_id": "track16", "term_en": "A"}]),
        encoding="utf-8",
    )
    (tmp_path / "track16-b.json").write_text(
        json.dumps([{"track_id": "track16", "term_en": "B"}]),
        encoding="utf-8",
    )
    assert repetidos(tmp_path) == {"gl16_01": ["track16-a.json", "track16-b.json"]}


def test_la_guarda_separa_ids_sintetizados_de_tracks_distintos(tmp_path: Path) -> None:
    (tmp_path / "track16.json").write_text(
        json.dumps([{"track_id": "track16", "term_en": "A"}]),
        encoding="utf-8",
    )
    (tmp_path / "track21.json").write_text(
        json.dumps([{"track_id": "track21", "term_en": "B"}]),
        encoding="utf-8",
    )
    assert repetidos(tmp_path) == {}
