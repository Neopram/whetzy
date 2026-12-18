# Piloto v2 de lecciones largas con Sonnet (PLAN_CONTENIDO §5.5) — 2026-11-06

**Resultado: NO SUPERADO, y peor que el v1.** Criterio idéntico al del v1, fijado antes de correr (commit
`feat(contenido): preparación del piloto v2…` en esta rama) y medido sobre la lección tal como la escribe Sonnet,
antes de cualquier corrector: 8 de 10 sin `blocker`/`major` confirmado por ≥ 2 de 3 revisores, copia ≤ 8 palabras
seguidas medida a máquina, código 10/10 en Python 3.12 y 3.13. Regla de parada (más de 3 de 10 con grave
confirmado): **superada, 7 de 10**. No se lanzó el corrector.

## Diseño que se aplicó (el de «Si se repite» del v1)
Rama 3.12 de la documentación de cpython (sha **3d6d2a63a23e**, PSF-2.0, `verify_license` ACEPTADA; el índice no
se tocó). Un fragmento de fuente por bloque (cada bloque declara `fuentes_fid` y escritor y revisores solo ven
esas secciones). Una sola regla de respaldo, con el mismo texto en escritor y revisores. Versión de Python
declarada. Visual con datos bilingües. Límite de copia 8. Verificador local `check_leccion.py` que el escritor
ejecuta en bucle hasta OK. Mismas 10 lecciones; prompt general, sin citar defectos de la primera vuelta.
Ejecución: workflow `wf_ffcb7cce-ab0`, 40 agentes Sonnet, 0 errores tras el reintento.

## Fragmentos exactos por lección (frente al v1, que daba el capítulo entero)
| Lección | Capítulo | Secciones asignadas | Palabras de fuente |
|---|---|---|---|
| pl01 | introduction | f04 Text | 1.162 |
| pl02 | controlflow | f03 for, f04 range, f05 break/continue, f06 else en bucles | 1.052 |
| pl03 | datastructures | f02 More on Lists, f03 Stacks, f04 Queues | 767 |
| pl04 | modules | f01 Modules, f02 More on Modules, f03 Executing as scripts, f04 Search Path | 1.315 |
| pl05 | inputoutput | f07 Reading and Writing Files, f08 Methods of File Objects | 1.107 |
| pl06 | errors | f03 Exceptions, f04 Handling Exceptions, f08 Clean-up Actions | 1.558 |
| pl07 | classes | f06 Class Definition Syntax, f07 Class Objects, f08 Instance Objects, f09 Method Objects, f10 Class and Instance Variables | 1.271 |
| pl08 | stdlib | f07 Mathematics, f09 Dates and Times, f11 Performance Measurement, f12 Quality Control, f13 Batteries Included | 754 |
| pl09 | stdlib2 | f02 Output Formatting, f06 Logging, f08 Tools for Working with Lists, f09 Decimal Floating-Point | 971 |
| pl10 | floatingpoint | f01 Floating-Point Arithmetic, f02 Representation Error | 1.899 |

**pl08 tiene el paquete ampliado**: la sección Mathematics del tutorial tiene 127 palabras, así que se le
añadieron cuatro secciones de otros temas de la biblioteca estándar, y su banco de mini-preguntas es la unión de
sk011203 y sk011202. Ampliar la fuente no la hizo pasar: pl08 falla. Ninguna otra lección tiene un paquete mayor
que el del v1; todos son subconjuntos del capítulo.

## Medidas a máquina (`out/medicion.json`)
| Lección | Código 3.12 y 3.13 | Palabras ES / EN | Copia máx. ES / EN | Programas |
|---|---|---|---|---|
| pl01 | ok | 1780 / 1792 | 2 / 8 | 5 |
| pl02 | ok | 1569 / 1586 | 3 / 7 | 5 |
| pl03 | ok | 1785 / 1774 | 3 / 8 | 5 |
| pl04 | ok | 1757 / 1799 | 5 / 8 | 6 |
| pl05 | ok | 1770 / 1795 | 2 / 7 | 3 |
| pl06 | ok | 1798 / 1760 | 4 / 8 | 6 |
| pl07 | ok | 1795 / 1754 | 2 / 8 | 5 |
| pl08 | ok | 1792 / 1789 | 4 / 7 | 2 |
| pl09 | ok | 1791 / 1723 | 7 / 7 | 4 |
| pl10 | ok | 1788 / 1775 | 6 / 8 | 8 |

Código **10/10** (cada programa en 3.12 y 3.13 con su salida exacta) y copia **≤ 8 en las 10** (cumple, a
diferencia del v1, que tuvo 10 en pl04 y pl10). Observación: 6 de 10 llegan exactamente a 8 y casi todas están
a 1.750–1.800 palabras ES, pegadas al techo del rango: el bucle del verificador empuja la lección contra el
límite, no por debajo.

## Graves por revisor y agrupación (texto completo en `out/plNN.revision-rK.json`)
«Confirmado» = ≥ 2 revisores describen el mismo fallo (agrupación a mano). «Reproducido» = lo comprobé yo.
Totales de revisores (contados con un script): 4 `blocker` y 43 `major` (más 127 `minor`) en 8 de 10 lecciones; ninguno en pl01 y pl04. El v1 tuvo 0 `blocker` y 27 `major`.

| Lección | Grupo | Revisores | Fallo | Veredicto |
|---|---|---|---|---|
| pl02 | A | r1, r2, r3 | consejo para salir de bucles anidados («el exterior decide» / función con `return`) que f05–f06 no dicen | **confirmado** |
| pl02 | B | r2, r3 | «el else del if se ejecuta en cada vuelta en que la condición falla»: semántica del else de un if no está en los fragmentos | **confirmado** |
| pl02 | C | r1 | «la tercera sentencia del cuerpo no se alcanza» (el EN dice «el resto») | 1 revisor |
| pl02 | D | r1 | variable bandera como alternativa al else, no está en f06 | 1 revisor |
| pl03 | A | r1, r2, r3 | el nombre `TypeError` al ordenar datos mezclados no aparece en f02–f04 (la fuente dice solo «doesn't sort»); repetido en concepto, tabla, errores, alt y c2 | **confirmado** |
| pl03 | B | r1 | `sort` ordena de menor a mayor / alfabético: no está en los fragmentos | 1 revisor |
| pl03 | C | r3 | comparación append(lista) frente a extend(lista) no está en f02 | 1 revisor |
| pl05 | A | r2, r3 | título y resumen dicen «cuatro formas de leer»; la tabla tiene cinco filas y el alt dice cinco | **confirmado**, **reproducido** |
| pl05 | B | r3 | «escribes open…, después with…»: orden de la sintaxis invertido | 1 revisor |
| pl05 | C | r2 | mini-pregunta q010901013 ambigua si la última línea no termina en salto | 1 revisor |
| pl05 | D | r3 | «el nombre sigue existiendo fuera del bloque» no está en f07 | 1 revisor |
| pl06 | A | r1 (blocker), r2 (blocker + major), r3 (blocker) | «un `ZeroDivisionError` acaba en el except de `ValueError`»: falso; y el ejemplo c6 no demuestra la ventaja del else (sin else imprime lo mismo; lo comprobé en 3.12 y 3.13) | **confirmado**, **reproducido** |
| pl06 | B | r1, r3 | `int(None)` lanza `TypeError` no está en f04/f08 | **confirmado** |
| pl06 | C | r1 | «cuatro reglas» donde la fuente enumera cinco | 1 revisor |
| pl06 | D | r3 | el concepto remite a «programas de abajo» que no lleva en su bloque | 1 revisor |
| pl07 | A | r1 (blocker), r2 | paso 5 ES: «lo mismo con las otras dos canciones de a», el código añade una (Sprint); el EN dice «the other song» | **confirmado**, **reproducido** |
| pl07 | B | r1, r2, r3 | los nombres `TypeError`, `NameError`, `AttributeError` no están en f06–f10 | **confirmado** |
| pl08 | A | r1, r3 | «si necesitas una elección repetible, llama a `random.choice` varias veces»: no está en f07 | **confirmado** |
| pl08 | B | r1 | dependencia de la configuración regional en `strftime`; «las cifras dependen de la máquina» | 1 revisor |
| pl08 | C | r3 | `doctest.testmod().failed` no está en f12 | 1 revisor |
| pl09 | A | r1, r2 | la mini-pregunta q010802005 examina `Counter`, que la lección no enseña ni los fragmentos contienen | **confirmado** |
| pl09 | B | r1, r2 | «Decimal('0.70') recibe el número escrito como texto… así el valor es el que has escrito» no está en f09 | **confirmado** |
| pl09 | C | r2 | «heapq garantiza el menor en la posición cero, nada más» | 1 revisor |
| pl09 | D | r3 | el error «redondear al final» no coincide con el recibo, que redondea en cada llamada | 1 revisor |
| pl10 | A | r1 | «str suele bastar» presentado como alternativa a redondear (`str(0.1+0.2)` da 17 dígitos) | 1 revisor |
| pl01, pl04 | — | — | solo `minor` | sin graves |

## Veredicto por lección
- **Pasan 3**: pl01, pl04, pl10 (pl10 solo tiene un grave de un revisor, no confirmado).
- **Fallan 7** (grave confirmado): pl02, pl03, pl05, pl06, pl07, pl08, pl09.
- Código 10/10 y copia ≤ 8 en las 10: ningún fallo viene de ahí. Criterio de 8 de 10: **no se cumple (3 de 10)**.

## Comparación lección a lección con el v1 (criterio estricto: grave confirmado, código, copia ≤ 8)
| Lección | v1 | v2 | Qué cambió |
|---|---|---|---|
| pl01 | pasa | pasa | — |
| pl02 | pasa | **falla** | nuevo: consejos fuera de f05–f06 |
| pl03 | falla (tilde, «siete») | falla | otro grave: `TypeError` fuera de fragmento |
| pl04 | falla (copia 10) | **pasa** | la copia desapareció (verificador) |
| pl05 | falla (encoding) | falla | otro grave: «cuatro» frente a cinco |
| pl06 | pasa | **falla** | 3 blockers: afirmación falsa y ejemplo que no la demuestra |
| pl07 | pasa | **falla** | ES contradice el código; nombres de excepción |
| pl08 | falla | falla | otro grave: consejo de `choice` fuera de fragmento |
| pl09 | falla | falla | `Counter` y `Decimal` desde texto fuera de fragmento |
| pl10 | falla (copia 10) | **pasa** | la copia desapareció (verificador) |
v1: pasan 4 (5 contando solo a los revisores). v2: pasan 3. **Mejoró** lo que el verificador mide (copia 2→0 lecciones
fuera de regla; visual bilingüe y referencias huérfanas sin graves) y **empeoró** lo que no mide.

## Lo que impedía el verificador frente a lo que encontraron los revisores
- Los escritores iteraron 39 veces en total (2 a 5 por lección, media 3,9). El flujo no registró qué falló en cada
  iteración, así que **no puedo cuantificar** cuántos defectos se evitaron; solo sé que cada lección salió con OK
  y que las clases que el verificador cubre no aparecen como graves de revisores: copia > 8, longitud fuera de
  rango, programas huérfanos o no ejecutables, mini-preguntas inexistentes, visual monolingüe.
- Lo que encontraron los revisores y el verificador **no** puede ver (o ve mal):
  1. **Hechos ciertos fuera del fragmento** (nombres de excepción, consejos, `Counter`, `Decimal` desde texto):
     son 6 de las 7 lecciones que fallan (pl02, pl03, pl06, pl07, pl08, pl09). La regla única de respaldo era más estricta que en el v1 y los
     revisores la aplicaron; el escritor siguió metiendo conocimiento externo aun con el fragmento a la vista.
  2. **Errores de contenido reales**: pl06 (afirmación falsa y ejemplo que no demuestra lo que dice), pl07 (ES
     contradice el código), pl05 (cifra anunciada en título y resumen, no en el escenario/ejemplo que el verificador
     comprueba).
  3. **Mini-preguntas del banco que no se corresponden con lo enseñado** (pl09, pl05): el verificador solo comprueba
     que el id exista.

## Coste
- Pasada 1 (escritores con bucle, 4 revisores hechos, 26 revisores muertos por el límite): **1.957.826** tokens.
- Pasada 2 (26 revisores): **3.246.682** tokens.
- Total **≈ 5,20 M** (en el supuesto, no confirmado por el flujo, de que la pasada 2 no repite agentes en caché; la
  cifra por revisor, ≈ 125 k, es coherente con eso). Por debajo del tope de 8 M.
- Escritores: ≈ 1,45–1,65 M en total, ≈ 145–165 k por lección (estimación: la pasada 1 menos 4 revisores de
  74–129 k cada uno); **no pasan de 3 M**. Revisores ≈ 125 k cada uno.
- Tiempo de pared: 990 s (pasada 1) + 760 s (pasada 2) más la espera del límite.
- Límite de uso: chocó una vez (reinicio 22:20 UTC); un solo reintento, ya gastado.

## Lectura, con sus límites
- El diseño corregido arregló lo que se podía arreglar con una comprobación mecánica (copia, referencias, código,
  formato) y **no** arregló lo que depende de la fidelidad al fragmento ni la verdad de lo que se explica.
- Dos de las tres lecciones que pasan (pl04, pl10) lo hacen por estar libres de afirmaciones nuevas; las demás
  dependen de un único revisor que no coincidió con los otros, lo que sugiere variabilidad entre revisores. Con tres
  revisores por lección y una agrupación manual, una misma lección con un grave de un solo revisor (pl10) puede
  pasar o fallar por azar.
- Los revisores del v2 son distintos de los del v1 (otros prompts y la regla única) y cada pasada la agrupé yo;
  la comparación v1–v2 no es una prueba controlada.
- No hay revisor humano; coste en dólares no medido.

## Recomendación (la decisión es del dueño)
Con el diseño corregido el criterio sigue lejos (3 de 10). Coincido con lo escrito en §5.5: sacar las lecciones
largas del calendario y quedarse con las cortas, salvo que el dueño prefiera otra vuelta cambiando algo más de fondo
(por ejemplo, un escritor que solo parafrasee y compruebe sus hechos contra el fragmento antes de entregar, o un
juez de respaldo por afirmación). Eso sería un diseño nuevo, no una corrección de este.
