# Piloto de lecciones largas con Sonnet (ADR-99 #4) — 2026-11-06

**Resultado: NO SUPERADO.** Criterio fijado antes de correr (mensaje de la coordinadora y plan del carril):
8 de 10 lecciones sin `blocker`/`major` confirmado (≥ 2 revisores), código 10/10 que ejecuta y coincide,
copia de fuente ≤ 8 palabras seguidas. Aplicado a la lección tal como la escribe Sonnet, sin corrector.
No se corrige la regla. Regla de parada de ADR-59 (> 3 de 10 con `blocker`/`major`): **superada** (5 de 10).

## Ejecución
- Fuente: `cpython-docs` (PSF-2.0, `reusar`), rama principal de cpython (docs 3.15), `Doc/tutorial`, sha real
  **3c92a06e0d08** (el índice anota 80f9aa0b; no se toca el índice). Licencia aceptada por `verify_license`.
- Workflow `wf_9a6fd88a-599`: 10 escritores + 30 revisores (3 independientes por lección, focos: hechos y
  ejecución / pedagogía y coherencia / formato, copia y relleno), todos Sonnet. 40 agentes, 0 errores tras el
  reintento. La primera pasada de revisores murió entera por el límite de uso de 5 h (30 fallos); se relanzó
  **una vez** (instrucción del usuario, aviso a la coordinadora), con los escritores en caché.
- Tokens de subagente: pasada 1 (escritores) **1.639.107**; pasada 2 (reanudada) **3.855.636**. El informe del
  workflow no dice si esa cifra incluye los escritores servidos de caché: total entre **3,86 M y 5,49 M**, bajo el
  tope de 8 M en ambos casos. Por fase: escritores ≈ 164 k por lección; revisores entre ≈ 74 k y ≈ 129 k cada uno
  (según lo anterior). Tiempo de pared: 627 s (escritores) + 883 s (revisores) + la espera del límite.
- Formato probado: 10–11 bloques tipados (escenario, 2–3 conceptos, ejemplo con pasos, visual como datos, errores,
  mini-preguntas, resumen, fuentes), 1.261–1.515 palabras ES, 3 a 6 programas ejecutables por lección (media 4,1).

## Medidas a máquina (`medir.py`, copia adaptada; `out/medicion.json`)
| Lección | Código 3.12 y 3.13 | Palabras ES / EN | Copia máx. ES / EN | Mini-preguntas existen |
|---|---|---|---|---|
| pl01 | ok | 1468 / 1459 | 5 / 6 | sí |
| pl02 | ok | 1440 / 1428 | 2 / 4 | sí |
| pl03 | ok | 1460 / 1455 | 4 / 7 | sí |
| pl04 | ok | 1450 / 1471 | 2 / **10** | sí |
| pl05 | ok | 1376 / 1358 | 2 / 8 | sí |
| pl06 | ok | 1410 / 1414 | 2 / 7 | sí |
| pl07 | ok | 1515 / 1473 | 2 / 7 | sí |
| pl08 | ok | 1400 / 1390 | 4 / 6 | sí |
| pl09 | ok | 1261 / 1217 | 4 / 5 | sí |
| pl10 | ok | 1429 / 1412 | 10 / **10** | sí |

Código: **10/10 ejecuta en Python 3.12 y 3.13 y su salida coincide** (cada programa, ambos intérpretes).
Copia: pl04 y pl10 pasan de 8 (10 y 10) → **fallan el criterio de copia**; pl05 está justo en 8 (cumple).
Cuenta de palabras por el contador de `medir.py` (regex); un revisor contó 1.111–1.188 en pl09 con otro método.

## Defectos graves por revisor y agrupación (texto completo en `out/plNN.revision-rK.json`)
Ningún revisor marcó `blocker`; hay `major` en 8 de 10 lecciones (27 en total, contados con un script). «Confirmado» = ≥ 2 revisores
describen el mismo fallo (agrupación hecha a mano, como en el piloto Haiku; las citas resumidas están abajo).
«Reproducido» = lo comprobé yo con una orden en esta sesión.

| Lección | Grupo | Revisores | Fallo | Veredicto |
|---|---|---|---|---|
| pl03 | A | r1, r2 | «por eso se escribe cafe sin tilde»: causa falsa, el orden no cambiaría por la tilde | **confirmado** |
| pl03 | B | r2 | «siete métodos de lista», el programa c1 usa ocho (append, count, extend, index, insert, pop, remove, sort) | 1 revisor, **reproducido** |
| pl03 | C | r2 | un ítem de errores mezcla `index` con `sort`/`sorted` | 1 revisor, no verificado |
| pl04 | A | r1, r3 | 10 palabras seguidas copiadas de la fuente («adds the function name to the module's global namespace») | **confirmado** y medido (10) |
| pl04 | B | r2 | datos de la visual solo en español | 1 revisor, **reproducido** |
| pl05 | A | r1, r2, r3 | «fija `encoding='utf-8'` para que el resultado no dependa del ordenador»; la fuente (docs 3.15) dice que el valor por defecto es UTF-8 | **confirmado** (ver matiz) |
| pl05 | B | r2 | copia de 8 palabras (el revisor aplicó el límite de 7 de mi prompt) | cumple el criterio (≤ 8) |
| pl05 | C | r2 | «al leer el riesgo es menor»: no está en la fuente | 1 revisor |
| pl08 | A | r1, r2, r3 | ceil, floor, randint, shuffle, seed, isclose, sqrt no están en la fuente asignada (los hechos son ciertos y ejecutan) | **confirmado** |
| pl08 | B | r2 | datos de la visual solo en español | 1 revisor, **reproducido** |
| pl09 | A | r1, r2, r3 | `Counter` y `most_common` no están en la fuente (solo `deque`) | **confirmado** |
| pl09 | B | r1, r2, r3 | `quantize`, modos de redondeo, `prec` 28, `TypeError` con `float` no están en la fuente | **confirmado** |
| pl09 | C | r1 | la lección remite al «primer programa» (c1), que ningún bloque referencia | 1 revisor, **reproducido** |
| pl09 | D | r3 | por debajo de 1.200 palabras ES | disputado: `medir.py` da 1.261 |
| pl06 | A | r3 | `ZeroDivisionError`/`ArithmeticError` no están en la fuente (cierto en Python) | 1 revisor |
| pl02 | A | r3 | «con `return` se sale de varios niveles», promesa «más adelante verás» no respaldada | 1 revisor |
| pl10 | A | r2 | «J de exactamente 53 bits … 3602879701896397 / 2**55»: ese entero tiene 52 bits (7205759403792794 tiene 53) | 1 revisor, **reproducido** |
| pl01, pl07 | — | — | solo `minor` | sin graves |

**Matiz de pl05.** Los 3 revisores lo marcan porque la fuente (rama 3.15) dice que UTF-8 es el valor por
defecto. En Python 3.12/3.13 (los intérpretes donde corre el Playground y mis pruebas) el valor por defecto
depende de la configuración regional, así que la afirmación de la lección es correcta ahí. El conflicto es entre
la versión de la fuente y la de ejecución; el revisor lo cuenta contra la lección y yo lo mantengo como confirmado.

## Veredicto por lección (criterio estricto: sin grave confirmado + código ok + copia ≤ 8)
- **Pasan 4**: pl01, pl02, pl06, pl07.
- **Fallan 6**: pl03 (grave confirmado), pl04 (grave confirmado y copia 10), pl05 (grave confirmado),
  pl08 (grave confirmado), pl09 (grave confirmado), pl10 (copia 10).
- Solo por revisores (sin contar la copia medida): pasan 5 (pl10 entra), fallan 5. Con cualquiera de las dos
  lecturas **no se llega a 8 de 10**. Con un solo revisor reproducido por mí (pl03-B, pl04-B, pl08-B, pl09-C,
  pl10-A) quedaría peor, no mejor.

## Lectura, con sus límites
- **El grueso de los graves es «cierto pero no está en la fuente».** pl08 y pl09 (y parte de pl05/pl06) enseñan
  hechos correctos y ejecutados que el fragmento asignado no contiene. Es una incoherencia de mi diseño antes de
  correr: la regla 1 del escritor decía «respaldado por la fuente **o** por la ejecución», y los revisores
  aplicaron «respaldado por la fuente». Eso no cambia el veredicto (el criterio ya estaba fijado), pero explica el
  patrón y sugiere que una versión definitiva debe dar al escritor un fragmento por bloque, no un capítulo entero.
- **Errores reales de contenido** (no de respaldo): pl03 (justificación de la tilde, «siete» frente a ocho),
  pl10 (53 bits), pl09 (referencia a un programa ausente). Son 3 de 10 lecciones con un error de contenido
  reproducido (pl03, pl09, pl10); el piloto Haiku tuvo 3 con grave confirmado y 1 con copia fuera de regla.
- **Copia**: pl04 y pl10 en 10 palabras; el límite de 8 no se cumplió en 2 de 10, igual que Haiku (1 de 10).
- **Formato**: la visual como datos salió monolingüe (ES) en 2 de 10 lecciones; mi especificación pedía alt ES/EN
  pero no datos bilingües. Vacío de la especificación, no solo del escritor.
- **No medido**: con corrector, cuántas pasarían (no se lanzó: la coordinadora prohíbe más gasto sin su orden y el
  criterio se aplica antes del corrector). Coste en dólares: no medido.
- Ningún revisor humano; los veredictos son de modelos y mi agrupación es manual.

## Qué no se hizo
No se tocó esquema, cargador, pantalla, `content/` ni cifras compartidas. No se empezó track15 (orden de la
coordinadora). Pendiente de decisión de la coordinadora/dueño: repetir el piloto con la corrección de diseño de
arriba o dejar las lecciones largas fuera del calendario.

## Si se repite (propuesta, sin ejecutar; no la ha decidido el dueño)
Cambios de diseño que atacan lo observado, no la regla de aprobación (que no se toca):
1. **Un fragmento de fuente por bloque.** En vez de darle al escritor el capítulo entero, se corta antes por
   encabezados (como ya hace el pipeline de preguntas) y cada bloque `concepto` y el `ejemplo` llevan su
   fragmento. Ataca los graves de pl08 y pl09 («cierto pero fuera del fragmento»): el escritor solo ve lo que
   puede enseñar. Si el tema pide un hecho que no está en el fragmento, se pide otro fragmento, no se escribe.
2. **Una sola regla de respaldo para escritor y revisores**, escrita igual en los dos prompts: un hecho vale si
   está en el fragmento del bloque; la ejecución comprueba el código y su salida, no sustituye a la fuente. La
   discrepancia de este piloto («fuente o ejecución» frente a «fuente») no se repite.
3. **Versión de Python declarada.** La fuente es 3.15 y el Playground corre 3.12: el prompt dice qué comportamientos
   dependen de la versión (caso pl05: UTF-8 por defecto) y pide marcarlos, no afirmar uno solo.
4. **Visual con datos bilingües** en el formato (`columnas_es/en`, celdas `es/en`), no solo `alt_es/alt_en`.
5. **Límite de copia en el prompt = el del criterio (8)**, no 7, y una comprobación local de racha antes de los
   revisores, para no gastar revisores en lo que un script ya mide (pl04, pl10).
6. **Comprobación a máquina previa** de lo contable, antes de gastar revisores: referencias `codigo_ref` sin
   mostrar (pl09) y, si es viable con un patrón simple, el número de elementos que anuncia el texto frente al
   código (pl03). El tamaño en bits de cifras citadas (pl10) no se comprueba por script y queda a los revisores.
7. **Un solo pase de corrector** tras los 3 revisores, y la medición del criterio se hace antes y después, por
   separado.

**Estimación de tokens por lección, con un pase de corrector** (solo orden de magnitud; los tres primeros
términos salen de este piloto, el corrector no se midió y se supone igual que un escritor, `[Guessing]`):
escritor ≈ 164 k; 3 revisores ≈ 222–387 k (74–129 k cada uno, según si la cifra de la segunda pasada incluye o no
a los escritores en caché); corrector ≈ 160 k. Total ≈ **550–710 k por lección**, es decir, **≈ 5,5–7,1 M para
10 lecciones**, dentro del tope de 8 M pero sin margen para una segunda ronda. Un fragmento por bloque podría
bajar el contexto del escritor; no hay medida que lo respalde, así que no lo cuento en la estimación.
