"""Pruebas del verificador v3 con lecciones sintéticas.

Cada caso reproduce una clase de fallo que costó una lección en el piloto v2: un token de código
inventado, una cifra que contradice su tabla, una cita que no está en el fragmento, una mini-pregunta
ajena y un ejemplo que no demuestra nada. Si el verificador deja de verlos, estas pruebas fallan.

    python -m pytest scripts/content_qa/piloto_lecciones_v3/test_check_leccion_v3.py -q
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_leccion_v3 as v3  # noqa: E402

FRAGMENTOS: list[dict[str, Any]] = [
    {
        "fid": "f01",
        "encabezado": "Reading and writing files",
        "texto": (
            "open returns a file object. It raises ValueError when the file is missing. "
            "Use the with statement to read a text file."
        ),
    }
]

BANCO: list[dict[str, Any]] = [
    {
        "id": "q1",
        "q_es": "¿Para qué sirve open al leer un fichero de texto?",
        "q_en": "Why use open when reading a text file?",
    }
]

HECHOS: list[dict[str, Any]] = [
    {
        "id": "h1",
        "tipo": "definición",
        "texto": "open devuelve un objeto de fichero",
        "fuente_fid": "f01",
        "cita": "open returns a file object",
        "token_clave": "open",
    },
    {
        "id": "h2",
        "tipo": "nombre_api",
        "texto": "ValueError cuando el fichero no existe",
        "fuente_fid": "f01",
        "cita": "raises ValueError when the file is missing",
        "token_clave": "ValueError",
    },
]


def leccion_base() -> dict[str, Any]:
    return {
        "id": "plX",
        "skill_id": "sk010901",
        "titulo_es": "Leer un fichero",
        "titulo_en": "Reading a file",
        "bloques": [
            {
                "tipo": "escenario",
                "titulo_es": "Dos pasos",
                "titulo_en": "Two steps",
                "texto_es": "Abres un fichero de texto y lees su contenido.",
                "texto_en": "You open a text file and read its content.",
                "fuentes_fid": ["f01"],
            },
            {
                "tipo": "concepto",
                "titulo_es": "open y ValueError",
                "titulo_en": "open and ValueError",
                "texto_es": "Usa `open` para leer un fichero de texto y captura `ValueError` si falta.",
                "texto_en": "Use `open` to read a text file and catch `ValueError` if it is missing.",
                "fuentes_fid": ["f01"],
            },
            {
                "tipo": "ejemplo",
                "titulo_es": "El ejemplo",
                "titulo_en": "The example",
                "texto_es": "El programa abre un fichero y lo lee.",
                "texto_en": "The program opens a file and reads it.",
                "pasos": [
                    {"es": "Paso uno", "en": "Step one"},
                    {"es": "Paso dos", "en": "Step two"},
                ],
                "fuentes_fid": ["f01"],
            },
            {
                "tipo": "visual",
                "titulo_es": "Las cuatro formas de leer",
                "titulo_en": "The four ways to read",
                "visual": {
                    "forma": "tabla",
                    "datos": {
                        "columnas": [{"es": "Forma", "en": "Way"}],
                        "filas": [
                            [{"es": "read", "en": "read"}],
                            [{"es": "readline", "en": "readline"}],
                            [{"es": "for", "en": "for"}],
                            [{"es": "list", "en": "list"}],
                        ],
                    },
                },
            },
            {
                "tipo": "errores",
                "titulo_es": "Errores típicos",
                "titulo_en": "Typical mistakes",
                "items": [
                    {
                        "es": "Leer fuera del with y capturar ValueError.",
                        "en": "Reading outside the with and catching ValueError.",
                    }
                ],
                "fuentes_fid": ["f01"],
            },
            {"tipo": "mini_preguntas", "ids": ["q1"]},
            {
                "tipo": "resumen",
                "titulo_es": "Qué te llevas",
                "titulo_en": "What you take away",
                "puntos_es": ["open abre un fichero de texto.", "ValueError aparece si falta."],
                "puntos_en": ["open opens a text file.", "ValueError appears if it is missing."],
                "fuentes_fid": ["f01"],
            },
        ],
        "codigos": [
            {
                "id": "c1",
                "codigo": "print('leido')",
                "salida_esperada": "leido",
                "demuestra": "que el fichero se lee",
                "variante": "pass",
            }
        ],
    }


def revisar(leccion=None, hechos=None, banco=None, fragmentos=None) -> list[str]:
    return v3.revisar(
        leccion if leccion is not None else leccion_base(),
        fragmentos if fragmentos is not None else FRAGMENTOS,
        banco if banco is not None else BANCO,
        hechos if hechos is not None else HECHOS,
        sys.executable,
    )


def codigos(problemas: list[str]) -> set[str]:
    return {p.split("]")[0].lstrip("[") for p in problemas}


def test_base_pasa() -> None:
    assert revisar() == []


def test_token_inventado_fuera_del_fragmento() -> None:
    L = leccion_base()
    L["bloques"][1]["texto_es"] += " También puede lanzar TypeError."
    problemas = revisar(L)
    assert "token_fuera" in codigos(problemas)
    assert any("TypeError" in p for p in problemas)


def test_pascalcase_en_comillas_fuera_del_fragmento() -> None:
    L = leccion_base()
    L["bloques"][1]["texto_es"] += " Para contarlos usa `Counter`."
    problemas = revisar(L)
    assert "token_fuera" in codigos(problemas)
    assert any("Counter" in p for p in problemas)


def test_cifra_contra_su_tabla() -> None:
    L = leccion_base()
    L["bloques"][3]["visual"]["datos"]["filas"].append([{"es": "leer", "en": "read"}])
    problemas = revisar(L)
    assert "cifra" in codigos(problemas)
    assert any("cuatro" in p and "5" in p for p in problemas)


def test_cita_que_no_esta_en_el_fragmento() -> None:
    hechos = copy.deepcopy(HECHOS)
    hechos[0]["cita"] = "open creates a socket"
    problemas = revisar(hechos=hechos)
    assert "cita_falsa" in codigos(problemas)


def test_cita_demasiado_larga() -> None:
    hechos = copy.deepcopy(HECHOS)
    hechos[0]["cita"] = "open returns a file object and it raises ValueError when missing again"
    problemas = revisar(hechos=hechos)
    assert "cita_larga" in codigos(problemas)


def test_cita_sin_el_token_clave() -> None:
    hechos = copy.deepcopy(HECHOS)
    hechos[0]["token_clave"] = "ValueError"
    problemas = revisar(hechos=hechos)
    assert "token_fuera_de_cita" in codigos(problemas)


def test_hecho_sin_cita() -> None:
    hechos = copy.deepcopy(HECHOS)
    hechos[0]["cita"] = ""
    problemas = revisar(hechos=hechos)
    assert "hecho_sin_cita" in codigos(problemas)


def test_mini_pregunta_ajena() -> None:
    banco = copy.deepcopy(BANCO)
    banco[0]["q_es"] = "¿Qué módulo sirve para contar elementos con Counter?"
    problemas = revisar(banco=banco)
    assert "mini_pregunta_ajena" in codigos(problemas)


def test_mini_pregunta_inexistente() -> None:
    L = leccion_base()
    L["bloques"][5]["ids"] = ["q999"]
    problemas = revisar(L)
    assert "mini_pregunta_inexistente" in codigos(problemas)


def test_variante_que_no_cambia_la_salida() -> None:
    L = leccion_base()
    L["codigos"][0]["variante"] = "print('leido')"
    problemas = revisar(L)
    assert "variante_igual" in codigos(problemas)


def test_programa_sin_variante() -> None:
    L = leccion_base()
    del L["codigos"][0]["variante"]
    problemas = revisar(L)
    assert "sin_variante" in codigos(problemas)


def test_programa_sin_demuestra() -> None:
    L = leccion_base()
    L["codigos"][0]["demuestra"] = ""
    problemas = revisar(L)
    assert "sin_demuestra" in codigos(problemas)


def test_literales_true_false_none_no_se_marcan() -> None:
    L = leccion_base()
    L["bloques"][1]["texto_es"] += " El valor es `True` o `False`, nunca `None`."
    L["bloques"][1]["texto_en"] += " The value is `True` or `False`, never `None`."
    assert revisar(L) == []


def test_cifra_de_resumen_no_se_compara_con_una_tabla_que_no_la_nombra() -> None:
    L = leccion_base()
    L["bloques"][3]["titulo_es"] = "Formas de leer"
    L["bloques"][3]["titulo_en"] = "Ways to read"
    L["bloques"][6]["puntos_es"].append("Hay dos formas de leer un fichero.")
    L["bloques"][6]["puntos_en"].append("There are two ways to read a file.")
    assert revisar(L) == []


def test_mini_pregunta_con_codigo_ajeno() -> None:
    L = leccion_base()
    banco = copy.deepcopy(BANCO)
    banco[0]["q_es"] = (
        "¿Qué imprime este código?\n```python\nfrom collections import Counter\nprint(Counter('a'))\n```"
    )
    banco[0]["q_en"] = (
        "What does this code print?\n```python\nfrom collections import Counter\nprint(Counter('a'))\n```"
    )
    problemas = revisar(L, banco=banco)
    assert "mini_pregunta_ajena" in codigos(problemas)
    assert any("Counter" in p for p in problemas)
