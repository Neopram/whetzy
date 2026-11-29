# 51.2–51.3 — El motor frente a alumnos simulados

**Estado: alumnos simulados, no personas.** Mide la coherencia interna del motor
(Elo, BKT, FSRS, la banda y la prueba de nivel de producción) con alumnos cuyo
conocimiento real se conoce. No calibra nada: eso espera a la cohorte de H.10.

Reproducible:

```
cd backend
python scripts/simulate_engine.py --learners 20 --days 45 --report ../docs/ml/engine-sim.json
python -m pytest -m slow tests/unit/test_engine_sim_gate.py
```

## Cómo se simula (`backend/app/ml/simulator.py`)

- **El motor es el de verdad.** `_apply_engines` (Elo, BKT y FSRS de una
  respuesta), `pick_skill_by_mastery` y `pick_question_by_elo` (sacadas de
  `_select_skill` y `_select_question` para que las usen la app y el simulador)
  y `evidence_band` (51.1). La prueba de nivel usa `_next_item` de
  `services/placement.py` y `PlacementEngine.update_ability`.
- **Los alumnos, con otro modelo.** Acierto IRT 3PL (BKT supone «sabe o no
  sabe»), aprendizaje con rendimientos decrecientes y olvido exponencial cuya
  vida media crece con cada repaso espaciado (FSRS usa una curva de potencia).
- **Cuatro perfiles:** principiante, experto, adivinador (contesta al azar y
  deprisa: el caso que a FSRS le da «Easy» sin saber nada) y olvidadizo.
- **Banco compartido, como en producción:** 4 skills × 10 preguntas (ADR-54),
  Elo de partida 1500 y la cohorte intercalada día a día.
- **No cubre:** el desbloqueo de módulos, las lecciones previas, los duelos ni
  el contenido real.

## Cifras (semillas 1–5, 20 alumnos por perfil, 45 días; 2026-10-28)

Los rangos son los de esas cinco semillas, no cotas: el verificador §7 midió
las semillas 11 y 12 y algunas cifras caen fuera (anotado entre paréntesis).
Por eso las puertas dejan margen. Revisado en su 2.ª vuelta (2026-10-28): el
rango del Elo de las preguntas decía 0,02–0,26 y la semilla 5 da 0,45; el del
grupo de control decía 0,91–0,97 y la semilla 4 da 0,98. Corregidos.

| Métrica | Medido | Puerta (`test_engine_sim_gate.py`) |
|---|---|---|
| «Fuerte» a quien no recuerda (`recall < 0,6`) | 0,4–0,8 % (semilla 12: 0,28 %) | ≤ 3 % |
| Skills del adivinador en «Fuerte» estable (5 seguidas) | 0 | 0 |
| Respuestas hasta «Fuerte» estable: experto / principiante | 7 / 10–20 (semilla 12: 22) | experto ≤ principiante |
| Acierto cuando FSRS manda repasar (principiante, olvidadizo) | 0,87–0,91 (semilla 12, olvidadizo: 0,85) | 0,80–0,97 |
| ECE de `predict_correct` de BKT | 0,107–0,112 (semilla 11: 0,105) | ≤ 0,15 |
| Prueba de nivel: preguntas / RMSE de θ | 20 / 0,53–0,60 | 20 / ≤ 0,75 |
| Elo de las preguntas frente a su dificultad real (Spearman) | 0,07–0,45, media 0,18 (semillas 11 y 12: −0,07 y −0,03) | sin puerta con esta cohorte: es de 51.4 |
| El mismo Elo con el grupo de control (alumnos que no aprenden) | 0,91–0,98 | ≥ 0,8 |

Mutaciones vistas en rojo: quitar el tope de acierto de la banda (51.1) tumba
dos pruebas de la puerta; quitar el tope de nota de FSRS del mismo día (32.7)
tumba la del adivinador y la de `test_engine_simulator.py` que mide el primer
intervalo; dejar el Elo inerte tumba las tres del grupo de control.

**Lo que la puerta no vigila: la política de selección.** Con
`pick_question_by_elo` roto (siempre la primera candidata en vez de sortear
entre las cinco más cercanas) la puerta sigue en verde, 9 de 9 (medido el
2026-10-28): los umbrales son anchos. La selección la vigilan los tests
unitarios (`test_pick_question_by_elo_sortea_entre_las_cinco_mas_cercanas` y
`TestSelectSkill::test_weaker_skill_is_favoured`).

## Hallazgos para 51.4 (con estos supuestos; se miden antes y después de tocar nada)

1. **El Elo de las preguntas no aprende su dificultad.** Tras más de 500
   respuestas por pregunta, su orden apenas se parece al real (ρ 0,07–0,45, media 0,18), y
   todas bajan (1215–1389) porque el alumno aprende más deprisa de lo que sube
   su Elo por skill: gana más de lo esperado y la pregunta «pierde». Con
   selección adaptativa, el error observado por pregunta va incluso al revés
   (ρ −0,77): las difíciles solo se sirven a quien ya sabe. En producción la
   prueba de nivel saca la dificultad de ese Elo, así que su error real será
   mayor que el RMSE de arriba, medido con dificultades ya conocidas [Likely].
   Diagnóstico (3 semillas): con alumnos que no aprenden, el mismo Elo ordena
   bien las preguntas (ρ 0,91–0,98); sin el adivinador, 0,40–0,56; solo con
   adivinadores, entre −0,28 y 0,63. Lo rompen sobre todo las respuestas que no
   dependen de la pregunta (adivinar) y, en menor medida, el aprendizaje rápido.
   Que la pregunta solo aprenda de usuarios con ≥ 10 respuestas lo empeora
   (ρ −0,20 a 0,10). Subir la K estable de 12 a 24 apenas cambia nada
   (ρ 0,06–0,17); a 40, algo (0,24–0,33), sin tocar las demás cifras. La K sola
   no lo arregla.
   **Filtro de adivinación medido (51.4, 2026-10-28; decisión del dueño):** que
   una respuesta en menos de una fracción del tiempo esperado no mueva el Elo de
   la pregunta. Media de ρ en 5 semillas: sin filtro 0,18; con 0,2 (3 s) 0,21;
   con 0,3 0,20; con 0,5 0,59. Solo funciona con un corte de 0,5, que también
   deja fuera la mayoría de las respuestas rápidas y correctas del experto, y su
   efecto depende del tiempo que mi simulador le pone al adivinador (25 % del
   esperado), que es un supuesto. **No se aplica**: el corte se elige con la
   distribución real de `response_time_ms` de producción, que está en la base de
   datos y no he podido leer (el conector de Railway pide autorización).
2. **BKT está descalibrado** (ECE ≈ 0,11): lo que cree que va a pasar se aleja
   once puntos de lo que pasa. Es el salto 0,23 → 0,97 de ADR-60 visto en cifras.
3. **El adivinador roza «Fuerte» por suerte**: en algunas semillas, una
   respuesta suelta (1 de 8180) con 5 de 7 aciertos al azar. Nunca se sostiene
   cinco respuestas.
4. **Al experto se le repasa de más**: acierta el 97–99 % de los repasos (semilla 12: 96 %) cuando
   FSRS apunta al 90 %. Los repasos le llegan antes de hacer falta.


## Relación con WCE C0/C9 y D06 — 2026-11-29

Los resultados de esta simulación describen alumnos sintéticos y coherencia interna, no calibración, retención ni desempeño de usuarios reales. WCE debe conservarlos como baseline sintético separado de evaluación productiva y no mezclar ambos datasets. El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` define las métricas de ciencia del aprendizaje.
