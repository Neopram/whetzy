# Piloto v3 de lecciones largas (PLAN_CONTENIDO §5.6)

Verificador mecánico de la tercera vuelta. No sustituye a `check_leccion.py` del v2: se ejecutan los
dos. Las cinco comprobaciones nuevas están descritas en el docstring de `check_leccion_v3.py`.

    python check_leccion_v3.py LECCION.json FRAGMENTOS.json BANCO.json HECHOS.json [--python PY]
    python -m pytest scripts/content_qa/piloto_lecciones_v3/test_check_leccion_v3.py -q

## Regresión contra el piloto v2 (2026-11-14)

Se corrieron las comprobaciones 1, 2 y 4 sobre las 10 lecciones del v2 con los fragmentos de
`cpython-docs-312` (sha `3d6d2a63a23e`) y el banco de track01. Las comprobaciones 3 y 5 no se pueden
regresar contra el v2 porque sus lecciones no tienen `hechos.json` ni `variante`.

| Lección | v2 | Lo que ve el verificador v3 |
|---|---|---|
| pl01 | pasa | — |
| pl02 | falla (consejos fuera del fragmento) | — (lo cubre la comprobación 3 en el v3) |
| pl03 | falla (`TypeError`) | `token_fuera`: `TypeError` |
| pl04 | pasa | `token_fuera`: `NameError` (está en su propio código, no en el fragmento: regla estricta) y una mini-pregunta con 2 palabras en común |
| pl05 | falla («cuatro formas» con cinco filas) | 4 `cifra`: título y resumen, ES y EN |
| pl06 | falla (mapeo falso y ejemplo que no demuestra) | — (lo cubren la 3 y la 5 en el v3) |
| pl07 | falla (`TypeError`, `NameError`, `AttributeError`) | 3 `token_fuera` y una mini-pregunta EN con 2 palabras |
| pl08 | falla (consejo sobre `random.choice` fuera del fragmento) | — (lo cubre la comprobación 3 en el v3) |
| pl09 | falla (`Counter` en la mini-pregunta) | `mini_pregunta_ajena`: `Counter` |
| pl10 | pasa | una mini-pregunta ES con 2 palabras en común |

Lectura: las comprobaciones 1, 2 y 4 atrapan 4 de las 7 lecciones que fallaron en el v2 (pl03, pl05,
pl07, pl09) sin tocar las dos que pasaban limpias (pl01; pl10 solo cae por el umbral de 3 palabras).
Los otros dos fallos del v2 son de las clases que atacan la 3 (hechos sin cita) y la 5 (variante), que
solo existen a partir de este piloto. Que pl04 quede marcada es el coste previsto de la regla estricta:
`NameError` sale en su código de ejemplo, pero no en el fragmento asignado.
