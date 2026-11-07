# Auditoría de contenido — 2026-10-31

**Clase: histórico.** Registro fechado de lo que hizo la sesión `claude/g1-run-1` el 2026-10-31. No manda
sobre nada: las decisiones siguen en `docs/DECISIONS.md` y las firmas son del dueño. Todo lo que aquí se
afirma tiene su comando o fichero de comprobación, en §9.

## 1. Mandato recibido

El dueño, el 2026-10-31: «hazlo únicamente con Haiku, toma todas las decisiones por mí, déjalo todo
documentado; al final con toda tu documentación haré auditoría».

## 2. Qué existe hoy (verificado)

| Pieza | Dónde | Estado |
|---|---|---|
| ADR-90, 91, 92 (propuestas, sin firmar) | `docs/DECISIONS.md` | en `master` desde #386 (`532d2b61`) |
| Arnés de la prueba G1 | `scripts/content_qa/deteccion/` | en `master` (`build_set.py`, `g1_revision.js`, `score.py`, `umbrales_g1.json`) |
| Test del arnés | `backend/tests/content/test_deteccion_score.py` | 9 pasan |
| Veredictos crudos de G1 | `scripts/content_qa/deteccion/resultados/tanda-{1,2,3}/` | en `claude/g1-run-1` |
| Clave de G1 (etiquetas) | `scripts/content_qa/deteccion/resultados/key.json` | en `claude/g1-run-1` |
| Puntuación de G1 | `scripts/content_qa/deteccion/resultados/puntuacion.json` | en `claude/g1-run-1` |
| PR del informe G1 | #389, borrador | abierto |

## 3. Resultado de G1 (verificado)

Conjunto: 457 ítems, 337 positivas y 120 controles «casi limpios». Los 288 «casi limpia» (solo `minor`) no
se revisaron. Tres revisores de voto y uno de referencia; mapeo rol → modelo fuera del repo.

| Métrica | Voto (3) | Referencia (1) |
|---|---|---|
| Detección (positivas) | 0,786 | 0,721 |
| Falsos positivos (controles) | 0,292 | 0,225 |

Regla fijada en `umbrales_g1.json`, versionada antes de correr:
- detección del voto ≥ 0,90 × detección de la referencia → **1,09, cumple**;
- FP del voto ≤ FP de la referencia + 0,03 → **+0,067, no cumple**.

**G1 = ROJO.** Por la misma regla, Haiku no revisa sin Sonnet (Plan A).

Tokens de subagente, según el workflow: 5.251.791 + 5.309.087 + 4.251.561 = **14.812.439**. Coste en
dólares: **no medido**. El workflow no separa tokens por modelo ni da precio.

## 4. Conflicto que la sesión no resuelve

El mandato («únicamente con Haiku») pide que Haiku escriba **y** revise. La regla que el dueño fijó el
2026-10-31 dice lo contrario cuando G1 sale rojo. Esa regla no puede cambiarse después de ver resultados
(texto del propio `umbrales_g1.json`).

**Estado: no aplicado.** Ninguna pregunta, lección ni término nuevo se ha producido. Solo se ha medido.

## 5. Decisiones que la sesión sí tomó (delegadas, reversibles, en ramas)

Tomadas por mandato del dueño y documentadas aquí para auditoría. Ninguna toca `master`.

1. Umbrales de G1: 0,90 y +0,03, fijados antes de correr.
2. Procedencia: roles `revisor-1`, `revisor-2`, `revisor-3` y `auditor`, con el mapeo a modelos fuera del repo.
3. Lote de revisión: 15 ítems por agente (cuatro revisores por lote).
4. Controles: 120 de las 11 certificaciones fuera del banco de defectos, primero el lote 1 de AIF-C01.
5. Los ítems «casi limpia» no se revisan.
6. Renumeración a 90–92: el número 89 lo reclama #382, que aún no está en master.

## 6. Decisiones que la sesión NO tomó, y por qué

- **Firmar ADR-90–92.** La firma es del dueño. Aparecen como propuestas.
- **Cambiar la tabla de modelos de `CLAUDE.md`.** H.57 y ADR-52 la reservan al dueño.
- **Publicar o fusionar en `master`.** ADR-45: solo el dueño fusiona.
- **Cambiar los umbrales de G1 tras el resultado.** Lo prohíbe la propia regla.
- **Lanzar producción masiva con la puerta en rojo.** Es el conflicto de §4; requiere su confirmación.
- **Esquema, migraciones, UI, capturas (serie 53).** Requieren `[S1] NECESITO` en #89 y no se han tocado.

## 7. Estado del contenido (verificado con `scripts/catalog_coverage.py`)

- Tracks: 45 en el plan. 24 construidos, 2 en cuarentena (track24, track25) y 19 planificados por demanda.
- En los 24 construidos, pendiente: 261 skills, 261 lecciones, 252 términos y 2.610 preguntas.
- Práctica de certificación pendiente: 38. Reservadas pendientes: 821, sin contar track44–46 (examen sin
  número publicado).
- Estimación del propio script: 3.469 preguntas pendientes ≈ 7 sesiones de 518 preguntas. Es una
  estimación, no una medida mía.

## 8. Lo que no está verificado

- Ningún revisor humano. Los veredictos son de modelos.
- Posible fuga de formato entre positivos (de `git show`) y controles (de `content/questions`).
- Controles no limpios: los revisores marcan entre 22 % y 29 % de ellos.
- Tipo de defecto por heurística: 40 positivos en «otro». Once de ellos son ítems rotos (sin enunciado ni
  `correct_index`). Sin esos once, el veredicto no cambia (ratio 1,09; delta +0,067).
- Coste en dólares: no medido.
- Estado del nivel 2 de CI: sin veredicto. Actions sin runner (H.66).

## 9. Cómo auditar (comandos de solo lectura)

```bash
python scripts/content_qa/deteccion/score.py --key scripts/content_qa/deteccion/resultados/key.json --veredictos scripts/content_qa/deteccion/resultados --umbrales scripts/content_qa/deteccion/umbrales_g1.json --haiku revisor-1,revisor-2,revisor-3 --sonnet auditor
python -m pytest backend/tests/content/test_deteccion_score.py -q --noconftest
python scripts/catalog_coverage.py
python scripts/ledger.py blocked
```

El primero reproduce la puntuación completa desde los veredictos crudos.

## 10. Lo que necesita el dueño (una sola pregunta)

¿Confirmas que Haiku escribe **y** revisa la producción pese al G1 rojo? Esa regla no la puede cambiar la
sesión. Sin tu «sí» explícito, no hay lotes.

## 11. Decisiones del 2026-11-01 (registro, no firma)

- **Tu respuesta:** «ok procede únicamente Haiku». Tomo esto como tu confirmación de §10: Haiku escribe y revisa
  sin Sonnet, pese al G1 rojo. Esta sección registra la decisión; no firma ADR ni cambia la tabla de modelos de
  `CLAUDE.md` (H.57 y ADR-52 siguen como están).
- **Presupuesto del piloto (decisión de la sesión por delegación):** tope orientativo de 3 M de tokens de
  subagente para las 40 llamadas del piloto. El workflow no aplica tope automático; lo informo al terminar.
- **Criterios de éxito del piloto (decisión de la sesión por delegación, fijados antes de ver resultados):**
  8 de 10 lecciones sin defecto `blocker` ni `major` confirmado, y código que ejecuta y coincide con su salida
  en las 10. Si no se cumple, se para y se informa; no se corrige la regla.
- **Fuente:** corpus `cpython-docs` (PSF-2.0, `reusar`) descargado en `corpus/` (ignorado por git, ADR-46). Desbloquea
  parte de H.50 para este piloto; no resuelve el resto del corpus.
- **Lo que sigue sin decidir el dueño:** firma de ADR-90–92, procedencia fuera del repo, muestra de 40 marcas (§Fase 1).

## 12. Resultado del piloto de lecciones (2026-11-01): NO SUPERADO

- **Ejecución:** 10 lecciones (track01, fuente `cpython-docs` tutorial), escritas y revisadas por Haiku (3 revisores
  de voto). Workflow `wf_2550f9e2-312`: 40 agentes, 0 errores.
- **Coste real:** 4.439.087 tokens de subagente. **Supera el tope de 3 M que la sesión fijó en §11 en 1,44 M.**
  El workflow no aplica topes; lo registro como incumplimiento de mi propia decisión.
- **Criterio fijado antes (§11):** 8 de 10 sin defecto `blocker` ni `major` confirmado, y código que ejecuta y
  coincide con su salida en las 10.
- **Código:** 10 de 10 ejecutan y coinciden (medido con `medir.py`, `python3 -I` con límite de 5 s).
- **Copia de fuente:** `pl02` tiene una racha de 10 palabras seguidas copiadas (regla: máximo 8). Medido.
- **Defectos graves confirmados (≥ 2 revisores, juicio mío al leer los textos):**
  - `pl01`: el ejemplo no responde al escenario (3 de 3).
  - `pl03`: métodos de lista descritos mal (3 de 3).
  - `pl04`: ejemplo de `math.py` falso en el intérprete usado (2 de 3).
- **Resultado:** 6 de 10 pasan (`pl05`, `pl06`, `pl07`, `pl08`, `pl09`, `pl10`). Falla el criterio de 8 de 10.
- **Limitación de medida:** la agrupación de defectos la hice a mano, porque el texto de cada revisor cambia
  aunque describa el mismo fallo. Un clasificador automático la subcontaría.
- **Lectura:** con Haiku escribiendo y revisando, 4 de 10 lecciones tienen un error grave confirmado o una copia
  fuera de regla. Es evidencia contra la producción Haiku-only, no a favor.

Ficheros: `scripts/content_qa/piloto_lecciones/out/` (lecciones y revisiones), `out/medicion.json` (métricas),
`scripts/content_qa/piloto_lecciones/medir.py` (medida automática; la agrupación manual de arriba no está en el script).
