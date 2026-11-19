"""Los ids del glosario son únicos en TODO el corpus, no solo dentro de cada fichero.

Por qué existe: track22 (#463) numeró sus términos `glos001…glos027`, igual que track18, que ya estaba en
`master`. Cada PR pasaba solo; al juntarlos, `glossary_terms.id` (único) reventaba la carga del corpus real
y fallaban 14 tests de la suite entera que `tests/content` no ve. Esta guarda lo detecta en segundos y con el
nombre de los dos ficheros implicados.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

GLOSARIO = Path(__file__).resolve().parents[3] / "content" / "glossary"


def _ids_por_fichero(directorio: Path) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fichero in sorted(directorio.rglob("*.json")):
        payload = json.loads(fichero.read_text(encoding="utf-8"))
        terminos = payload if isinstance(payload, list) else payload.get("terms", [])
        for t in terminos:
            if isinstance(t, dict) and "id" in t:
                ids[t["id"]].append(fichero.name)
    return ids


def repetidos(directorio: Path) -> dict[str, list[str]]:
    return {i: fs for i, fs in _ids_por_fichero(directorio).items() if len(fs) > 1}


def test_ningun_id_de_glosario_se_repite_entre_ficheros():
    malos = repetidos(GLOSARIO)
    assert not malos, (
        f"{len(malos)} ids de glosario repetidos (use el prefijo glNN_ de su track): "
        + "; ".join(f"{i} en {fs}" for i, fs in list(malos.items())[:5])
    )


def test_la_guarda_ve_un_repetido_inventado(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps({"terms": [{"id": "glos001"}]}), encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps({"terms": [{"id": "glos001"}, {"id": "gl22_01"}]}), encoding="utf-8")
    assert repetidos(tmp_path) == {"glos001": ["a.json", "b.json"]}
