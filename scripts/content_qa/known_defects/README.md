# Banco de defectos conocidos (lotes 3 y 4 de ADR-85, 2026-10-30/31)

Preguntas de práctica de certificación con defectos REALES que un revisor humano o de IA encontró
mientras se escribían los lotes 1 a 4. Sirve para medir, antes de producir contenido nuevo,
si un revisor barato detecta lo mismo que uno de referencia (puerta G1 del plan de contenido
con revisión automática). Nació en el scratchpad efímero de la sesión coordinadora; se guarda
aquí para que cualquier sesión lo use.

## Ficheros

| Fichero | Qué contiene | Recuento |
|---|---|---|
| `antes_de_reescribir.json` | La versión DEFECTUOSA de cada pregunta reescrita en sitio, sacada del historial de git (el padre del commit que la reescribió). Clave = id; `familia` dice de qué lista de ids sale | 232 |
| `borradores_revisados.json` | Salida del ESCRITOR en un Workflow más los defectos que el REVISOR marcó sobre ese borrador (`severity` = blocker, major o minor, con `note` y `fix`) | 369 filas (311 ids distintos); 81 con blocker o major |
| `etiquetas_revisor.json` | Veredictos del revisor por id, tomados de otra fuente (los ficheros de resultados de la sesión). Sus 227 ids están todos en `borradores_revisados.json`: sirve para cruzar y detectar discrepancias | 227 ids |
| `gemelas_certificaciones.json` | Parejas de gemelas halladas por el juez (id nuevo, id con el que choca y el hecho común) | 23 ids |
| `gemelas_pcep_candidatas.json` | Candidatas a gemela de PCEP con su vecino y la similitud TF-IDF | 38 ids |
| `gemelas_pcep_ids.json` | Ids de PCEP que se descartaron por gemelas | 21 ids |
| `pcep_rechazadas.json` | Salida del lote 2 (PCEP) con borradores, gemelas, revisión y corrección | 15 skills |
| `cola_saco_ids.json` | Ids de la cola de saco de AZ-900, AI-901 y DP-900 (≥ 2 distractores de 3 palabras o menos): 76, medidos el 2026-10-31. Primer lote del plan de revisión con Haiku (más las 113 de coletilla de 39.47). Línea base `TAIL_BASELINE` en `test_no_template_distractors.py` | 76 ids |
| `resumen.json` | Cifras del último volcado | — |
| `build_bank.py` | Cómo se construyó. Se ejecutó una vez, en el contenedor de origen; no se ejecuta en CI | — |

## Cómo usarlo
- **Positivos:** `borradores_revisados.json` (borrador + defectos reales) y `antes_de_reescribir.json`
  (la pregunta tal como estaba en el banco con plantilla, una palabra genérica, español en
  `options_en`, etc.). La etiqueta de familia está en el campo `familia`.
- **Negativos (controles limpios):** NO están en este directorio. Hay que tomarlos de
  `content/questions` entre las preguntas que pasaron un §7 CONFIRMADA y que no figuren en ningún
  fichero de aquí. Los borradores con solo `minor` sirven como casi limpios.
- **Gemelas:** la pregunta nueva está en `content/questions` (HEAD); su pareja, en el mismo árbol.
  Comprobar contra los tracks 08-11 y 40-46 enteros, incluidas las reservadas.

## Huecos conocidos (no los rellenes inventando)
- Las **gemelas de PCEP** no tienen versión «antes» en git: nacieron en el lote 2 y nunca estuvieron
  en `master` con ese defecto. Solo existe la versión rechazada, en `pcep_rechazadas.json`.
- `borradores_revisados.json` solo recoge los workflows que devolvieron las preguntas dentro del
  resultado. Los workflows que escribían a fichero (lote 1 de AIF-C01 y reposiciones) no están: no
  se recuperó su borrador.
- Una pregunta puede salir en varios workflows (varias pasadas): cada fila lleva su `wf` y su `paso`.
- Los veredictos son de revisores de IA, no de personas. Cuando un §7 independiente los contradijo
  (lote 4: siete rondas REFUTADAS), la fuente de verdad es el estado final del banco.
- Se quitaron los textos copiados de la documentación oficial (`quote`) y no hay ficheros de
  fragmentos: ADR-46 deja el corpus abierto fuera del repo. Quedan ids de fragmento (`fragment_id`).
- Algunas notas de los revisores pueden citar frases cortas del fragmento. No se ha revisado una a una.
- No hay identificadores de modelo. La palabra «GPT» aparece en una pregunta sobre modelos de lenguaje.

## Commits de referencia (rama `claude/youthful-allen-i8k7zb-track44`)
`03c7d4d6` (122 de plantilla) · `a160dceb` (34 + 5 con español) · `cbd71109` (56) ·
`0208c0ab` (23 gemelas) · `8e2d14b7` (5) · `74231abf` (14) · `bfbb3646` (2) ·
`cb11e17b` (7) · `ca500cea` (28 de una línea).
