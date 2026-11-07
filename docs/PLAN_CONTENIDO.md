# Plan de producción de contenido (ADR-59)

> Normativo vivo desde el 2026-10-03. Manda sobre cómo se escribe contenido nuevo para el
> alumno: preguntas, lecciones y términos. Las metas siguen siendo las de ADR-54. Las cifras
> pendientes no se copian aquí: salen de `python scripts/catalog_coverage.py`.

## 1. Qué falta y por qué hace falta un método

El 2026-10-03, tras fusionar el #99, `catalog_coverage.py` sobre `master` daba **4.522 preguntas pendientes**:

- 2.610 para llevar los 24 tracks construidos a la forma 32 × 10, con +261 skills, +261 lecciones
  y +266 términos;
- 872 de práctica de certificación;
- 1.040 reservadas.

`question_diversity_baseline.json` suma además 3.903 preguntas cuya fuente no está indexada
(fila 39.8).

El 2026-10-04, con el track44 (#119) y el track46 (#137) ya en `master` (`e70313d`), el mismo
script da **4.118 preguntas pendientes**:

- 2.610 para llevar los 24 tracks construidos a la forma 32 × 10 (+261 skills, +261 lecciones y
  +252 términos; el 2026-10-03 eran +266 términos);
- 468 de práctica de certificación (el AI-901, track45, se lleva 224; el MLA-C01, track43, 131);
- 1.040 reservadas, sin contar track44, track45 y track46, porque sus exámenes no publican un
  número de preguntas.

Su «≈ 8 sesiones» sale de una tasa supuesta de 518 preguntas por sesión, que nadie ha medido. Lo
medido está en §7 (≈ 164 k tokens por pregunta en el track46).

Ese volumen no se escribe a mano en una sesión. Escribirlo «de memoria» con un modelo ya falló
dos veces, las dos con Haiku 4.5:

- **Piloto de track28 (2026-09-26):** 7 de 10 lecciones con relleno, errores técnicos o fuentes
  que no respaldaban el texto (ADR-52, «Riesgo»).
- **Piloto de 39.37 (track20):** en la ronda 1, `correct_index` era siempre 0; en la ronda 2,
  6 de 10 preguntas eran redundantes (`STATUS.md`). Con Sonnet como autor, la fila quedó DONE.

## 2. Decisiones (ADR-59, dueño, 2026-10-03)

1. La autoría masiva va por **`Workflow`**.
2. **Escribe Sonnet 5.** Revisa y corrige Sonnet 5. Haiku 4.5 solo hace lecturas, inventarios
   y diffs.
3. **Primero el piloto de 10 ítems** (fila 37.25). Si más de 3 de 10 salen con problema
   `blocker` o `major`, se para y decide el dueño.
4. El contenido corre **en paralelo** al piloto con alumnos (31.8).
5. **Un solo motor.** La producción nueva la lleva la sesión coordinadora. S2 cierra sus PRs en
   curso y no empieza autoría nueva.
6. **ADR-99 (dueño, 2026-11-06), aceptación en bloque de 18 decisiones:** ADR-90 retirada (Sonnet
   escribe y revisa; ids en `CLAUDE.md`), ADR-91 solo para track01–03, orden y topes de §5 y §6,
   exenciones «con código», longitud de trabajo de los exámenes de Microsoft (50) y el resto de
   la tabla de ADR-99. El detalle está en `DECISIONS.md`; aquí solo lo que cambia el método.

## 3. Método: escribir desde la fuente

Ninguna pregunta se escribe de memoria. Cada pregunta sale de un **fragmento concreto** de una
fuente marcada `reusar` en `content/sources/index.json`. Las licencias permitidas son MIT,
Apache, BSD, CC BY, CC0 y PSF (ADR-11, 46 y 47). CC BY-SA, NC y propietarias **no** se
reutilizan: se citan y se enlazan.

1. **Corpus fuera del repo** (`corpus/` está en `.gitignore`, ADR-46). El pipeline de
   `scripts/corpus/` es este:
   ```bash
   python -m scripts.corpus.fetch --name <n> --kind git --url <url> [--sparse <carpetas>]
   python -m scripts.corpus.verify_license --name <n>
   python -m scripts.corpus.clean --name <n> --track <trackNN>
   python -m scripts.corpus.index --name <n> [--alias <url>]   # solo si la fuente es nueva
   ```
   El contenedor de una sesión en la nube es efímero: hay que descargar el corpus en cada
   sesión. Para no repetirlo, el dueño puede añadir el paso al setup script del entorno
   (cola humana).
   **Corte en fragmentos (local, sin agentes, desde el track44):** un script parte cada
   artículo por encabezados `##`/`###` en trozos de 40 a 600 palabras, con
   `{id, repo, file, title, url, heading, text}`. A cada escritor le llega en el prompt solo el
   paquete de fragmentos de su skill; ningún agente lee artículos enteros.
2. **Escritor (Sonnet 5):** recibe la skill, el fragmento (texto limpio de
   `corpus/<n>/clean/`) y su URL. Primero decide `correct_index` y solo después escribe las
   opciones. Así no se repite el bug de 39.37. La respuesta correcta tiene que poder deducirse
   del fragmento, sin saber nada más. El campo `source` lleva la URL indexada. No se añaden
   campos al esquema de `content/questions/`.
3. **Revisor (Sonnet 5), revisión adversaria completa, no por muestreo:** contrasta cada
   pregunta con su fragmento. Etiqueta cada defecto como `blocker`, `major` o `minor`: respuesta
   no respaldada, distractor correcto, redundancia con otra pregunta, relleno o error técnico.
4. **Corrector (Sonnet 5):** arregla lo marcado. Lo que no se pueda arreglar se descarta; no se
   rebaja la etiqueta.
   **Comprobación literal (local):** cada frase del `fragment` que cita la pregunta tiene que
   aparecer en el fragmento fuente. Un script lo comprueba antes de integrar; el campo
   `fragment` no entra en el banco.
   **Variante `cita` (AWS, ADR-59 «Fuentes `cita`»):** el escritor redacta con sus palabras a
   partir del fragmento, sin copiar frases; el revisor marca `major` cualquier copia de más de
   8 palabras seguidas; `source` enlaza `docs.aws.amazon.com`. La comprobación literal se
   invierte: falla si hay copia.
5. **Puerta de `CATALOGO_MAESTRO.md` §7**, completa y ejecutada:
   - `scripts/content_qa/*` (`check_key_drift`, `check_expl_key`, `check_only_fields` y
     `check_urls`);
   - `pytest backend/tests/content` (los ejecutables con su fill en
     `exec_reference_solutions.json` o `sql_exec_reference_fills.json`);
   - `scripts/check_question_bank.py`;
   - `scripts/question_diversity.py` (en track nuevo, umbrales exactos; en track con baseline,
     no empeorar ninguna métrica);
   - `scripts/catalog_coverage.py --check`;
   - `scripts/check_docs.py`.

## 4. Piloto (fila 37.25)

- **Hecho el 2026-10-03** (ver §7): 10 ítems de una sola skill de track44 (AZ-900). La
  restricción sobre track43, track40 y track01 decayó al fusionarse #99, #102 y #106.
- **Se mide:** defectos por etiqueta antes y después del corrector, ítems aceptados, coste en
  tokens por ítem aceptado y tiempo de pared.
- **Resultado:** en la descripción del PR del piloto y en el #89. La cifra de coste se anota
  aquí, en §7.
- **Regla de parada:** si más de 3 de 10 salen `blocker`/`major` tras la revisión, se para, se
  anota en el ledger y decide el dueño. No se cambia de modelo ni de método por cuenta propia.

## 5. Orden de producción (ADR-85 #3 y ADR-99 #5–#9, #11, #17)

1. **37.10, certificaciones: hecho.** Práctica ≥ 300 en las 11 (lotes 1–3 de ADR-85, §7).
2. **39.47, coletillas:** 113 preguntas de AZ-900, AI-901 y DP-900 más la cola de 76 de saco
   (`known_defects/cola_saco_ids.json`). Es el lote siguiente: son defectos que el alumno ve hoy.
3. **Piloto de lecciones largas** (punto 4 de abajo). Decide si las largas entran en el calendario.
4. **37.6, tracks construidos a la forma 32 × 10, A → B → C.** Orden dentro de A: 02, 03 (corpus
   `cpython` ya indexado), 12, 14, 18, 22, 26, 27, 28, 30, 15; luego B (19, 23) y C. Cada skill
   nueva lleva su lección corta y su término. track22 y track23 completan antes su temario (37.1).
   «Con código»: exentos con razón escrita 18, 19, 22, 23, 26, 27 y 30; 16, 17, 20, 21, 28 y 29
   deben llegar a ≥ 3 por skill en su lote. **Limpieza intercalada:** tras cada track, un lote
   de 37.17 (ejecutables con inglés o atajo), 39.43 (cuarta familia de coletillas) y 39.33.
5. **37.24, reservadas, en paralelo:** desde las 986 ya escritas, por el orden del README de
   `scripts/content_qa/reservadas_37_24/` (265 menores → 188 graves → 373 sin revisar → 54 sin
   escribir), una certificación por lote; la bandera del pool se enciende por certificación al
   llegar a 2 × L. Para AZ-900, AI-901 y DP-900, L de trabajo = 50 (ADR-99 #15).
6. **37.15:** indexar primero la fuente de las preguntas de certificación; después el resto.
7. **37.7 y 37.8** (track24/25 y tracks nuevos por demanda) cuando los 24 construidos estén en
   la forma.

4. **Lecciones (decisión del dueño, 2026-10-04; ADR-92 firmada el 2026-11-06):** cada lección
   tendrá dos versiones y el alumno elegirá cuál leer: una corta y otra extensa de 15 a 20 minutos.
   Hoy solo existe la corta: las 730 tienen una mediana de 217 palabras en ES y 205 en EN (mínimo
   151, máximo 300). La larga es un campo nuevo en la misma fila; la corta no se toca. Primero va
   un piloto de 10 lecciones extensas, con la misma regla de parada de §4 y su coste anotado en
   §7, y solo después el plan maestro les da prioridad. **Escribe y revisa Sonnet** (ADR-59;
   ADR-90 retirada por ADR-99 #1). **Piloto (ADR-99 #3–#4):** 10 lecciones de track01 desde
   `cpython-docs`, criterio 8 de 10 sin `blocker` ni `major` confirmado y código 10/10 ejecutado,
   tope de 8 M de tokens de subagente fijado por delegación antes de correr; formato de partida,
   las propuestas de ADR-92, y el piloto fija el definitivo. El piloto Haiku 5.5 del 2026-11-01 (6 de
   10, criterio 8 de 10; rama `claude/haiku-piloto-2026-11-01`, sin integrar) no vale como el
   piloto de esta fila. Formato de bloques, tamaño en palabras y visuales son propuestas de la
   sesión en ADR-92: los fija el piloto. El campo nuevo del esquema y su pantalla son de S1
   (`[S1] NECESITO` en #89).

## 5.5 Repetición del piloto de lecciones largas (dueño, 2026-11-06)

El primer piloto con Sonnet (carril 5, PR #434) no se superó: 4 de 10 con el criterio estricto, regla de
parada superada (§7). El dueño ordenó repetirlo **con el diseño corregido**. Todo lo que sigue queda fijado
**antes de correr** y no se cambia después de ver resultados.

- **Diseño corregido** (el de la sección «Si se repite» de `scripts/content_qa/piloto_lecciones_sonnet/INFORME.md`):
  un fragmento de fuente por bloque; una sola regla de respaldo, «la fuente», igual en el escritor y en los
  tres revisores; versión de Python declarada (la documentación de `cpython` viene de la rama principal,
  3.15, y el alumno ejecuta 3.12: usar la rama 3.12 de la documentación si `scripts/corpus` la permite);
  datos de visual bilingües; límite de copia de 8 palabras en el prompt con comprobación local previa;
  comprobación a máquina de referencias huérfanas y de conteos anunciados («siete métodos»).
- **Mismas 10 lecciones** (los mismos ficheros de `Doc/tutorial` de track01) para poder comparar. Riesgo
  asumido: el carril ya vio los defectos de esas lecciones. El prompt debe ser general, **sin citar ningún
  defecto concreto de la primera vuelta**.
- **Criterio, idéntico al de la primera vuelta:** 8 de 10 lecciones sin `blocker`/`major` confirmado por ≥ 2
  de 3 revisores independientes, con copia ≤ 8 palabras seguidas medida a máquina; y código 10/10 que
  ejecuta y coincide en Python 3.12 y 3.13. **El veredicto se mide sobre la lección tal como la escribe
  Sonnet, antes de cualquier corrector**; si no, la comparación con la primera vuelta no vale.
- **Parada y tope:** más de 3 de 10 con grave confirmado, o 8 M de tokens de subagente para el veredicto
  (10 escritores y 30 revisores): se para y decide el dueño. Un solo reintento ante el límite de uso.
- **Corrector (solo si el veredicto pasa):** un único pase de corrector sobre las 10, con tope aparte de
  2 M de tokens y comprobación a máquina del resultado. No cuenta para el veredicto.
- **Salida:** `scripts/content_qa/piloto_lecciones_sonnet_v2/` (el v1 no se toca), sin esquema, cargador ni
  pantalla (de S1). Informe con el mismo formato: graves por revisor y su agrupación con el texto de cada
  uno, copia máxima, código, y tokens por fase y por lección.
- **Si vuelve a fallar con el diseño ya corregido,** mi recomendación al dueño es sacar las largas del
  calendario y quedarse con las cortas; la decisión es suya.

## 6. Organización

- **Rama y PR por track:** `claude/youthful-allen-i8k7zb-<trackNN>`, con unas 100 preguntas o
  más por PR. Un bloque que no pasa la puerta no existe.
- **Fusiones de una en una.** Cada PR actualiza las líneas de cifras que comprueba
  `check_docs.py`: la fila «Contenido» del ledger, `docs/ARCHITECTURE.md` (cifras del banco),
  `CATALOGO_MAESTRO.md` §1 y `frontend/src/lib/catalog.ts`. La cifra real la da
  `scripts/project_snapshot.py`.
- **Nivel 2** como tarea gestionada (`ci_local.sh --carril <track>`), y LISTO en el #89 solo
  con VERDE (regla 7d). Fusiona el dueño (ADR-45).
- **Paralelo por dentro, en serie por fuera:** el `Workflow` escribe varias skills o tracks a la
  vez sobre ficheros disjuntos, y se fusiona un PR detrás de otro.
- **Autorización en bloque de los 11 tracks A de 37.6 (ADR-99 #6, enmienda ADR-85 #4):** no hace
  falta un «sí» por track; cada uno tiene un tope de 60 M de tokens de subagente (≈ 300 Q × 200 k)
  y un informe al cierre. Un track que supere el tope o la regla de 3/10 para y vuelve al dueño.
  Los lotes B y C siguen pidiendo «sí». **Motor único:** la sesión coordinadora (ADR-59 #5).

## 8. Carriles de producción (enmienda de ADR-99, 2026-11-06)

Un coordinador y carriles de autoría con ficheros disjuntos. El coordinador es la sesión
«Plan exhaustivo de contenido»: verifica cada lote, lleva el registro de costes de §7, es dueño de
los ficheros compartidos (ledger, cifras de `ARCHITECTURE.md`, `CATALOGO_MAESTRO.md` §1 y
`frontend/src/lib/catalog.ts`, `STATUS.md`, `CHANGELOG.md`, este plan) y archiva cada carril cuando
el dueño fusiona su último PR. El «100 %» se mide con `python scripts/catalog_coverage.py`: cero
pendientes en los 24 tracks construidos y en las 11 certificaciones (práctica y reservadas).

| Carril | Contenido | Estado |
|---|---|---|
| 1 · Contenido · Certificaciones y reservadas | 39.47 (146 preguntas: 114 con coletilla o «fragmento» y la cola de saco de 76, con solapes), después 37.24 (reservadas desde las 986 escritas) y 37.15 (fuentes de certificación) | **Creado 2026-11-06** (`claude/cert-39-47`) |
| 2 · Contenido · Python y datos | 37.6 **nivel A**: track02, 03, 12. **Nivel C, autorizados el 2026-11-06 (dueño):** 20, 21, 16 | **Creado 2026-11-06** (`claude/python-track02`) |
| 3 · Contenido · Web, backend y NoSQL | 37.6 **nivel A**: track14, 26, 27, 28. **Nivel C, autorizados el 2026-11-06 (dueño):** 29, 05, 04 | **Creado 2026-11-06** (`claude/web-track14`) |
| 4 · Contenido · Nube y DevOps | 37.6 **nivel A**: track18, 22 (completa antes su temario, 37.1), 30. **Nivel B, autorizados el 2026-11-06 (dueño):** 19, 23 | **Creado 2026-11-06** (`claude/nube-track18`) |
| 5 · Contenido · Sistemas, seguridad e IA | Primero el piloto de lecciones largas (§5.4); luego 37.6 **nivel A**: track15. **Nivel C, autorizados el 2026-11-06 (dueño):** 17, 13, 06, 07 | **Creado 2026-11-06** (`claude/sistemas-piloto-largas`) |

Los 11 tracks de nivel A suman +1.280 preguntas; los 2 de B y los 10 de C (+1.330) quedaron autorizados
con el «sí» explícito del dueño el 2026-11-06 (ADR-99 #6), con los mismos topes. El «sí» no cambia el ritmo:
ningún carril empieza un track nuevo sin que la coordinadora lo escriba (regla del límite de uso, más abajo).

Reglas de todo carril:

- **Método de §3** sin atajos; escribe y revisa Sonnet por `Workflow` (ADR-59); Haiku solo lee.
- **Un track = una rama = un PR borrador.** Nombre de rama: `claude/<carril>-<id>` (por ejemplo
  `claude/cert-39-47`, `claude/python-track02`); cada lote nuevo parte del `master` más reciente.
- **Puerta §7 completa** y revisión adversaria antes de proponer un PR; sin `--no-verify`.
- **`check_docs.py` debe dar «All checks PASSED»** (medido el 2026-11-06). Los fallos de Alembic y de
  API↔OpenAPI que daba en un contenedor recién creado eran dependencias del backend sin instalar, no
  un fallo ignorable: crea un venv fuera del repo (`python3 -m venv <scratchpad>/venv-docs`), instala
  `backend/requirements.txt` sin `pywebpush` ni `http-ece` (no compilan) y ejecuta el script con ese
  Python. No instales en el Python del sistema: deja un `ruff` 0.16.9 que el hook de push rechaza
  frente al 0.16.8 de CI.
- **Paradas** (se avisa al coordinador por `send_message`): un track por encima de 60 M de tokens,
  más de 3 de 10 con `blocker`/`major`, o cualquier mensaje de límite de uso. Con el límite semanal
  se pausan todos los carriles.
- **Límite de uso de 5 horas (medido el 2026-11-06).** Cuatro carriles lo alcanzaron a la vez
  (reinicios a las 17:20 y 22:20 UTC). Reglas desde entonces: **un solo reintento** por carril, con
  caché del `Workflow`; ante otro mensaje de límite se para y se espera a la coordinadora, y nunca
  se reanuda solo en el siguiente reinicio. Al cerrar un lote o track, el carril informa y **no
  empieza el siguiente hasta que la coordinadora lo escriba**, para medir el coste real antes de
  sostener varios carriles a la vez. El carril 4 queda en pausa hasta nueva orden.
- **Fuentes versionadas (Python).** `cpython-docs` es la rama principal (docs 3.15) y el código del
  alumno corre en Python 3.12 (Pyodide). Lo que cambió entre versiones (por ejemplo, UTF-8 como valor
  por defecto) se prohíbe al escritor o se contrasta con 3.12 y 3.13; el piloto de lecciones largas lo
  encontró en pl05.
- **Informe al cerrar cada lote** (al coordinador): preguntas escritas, integradas y descartadas;
  defectos por etiqueta antes y después del corrector; tokens de subagente y por pregunta
  integrada; tiempo de pared; si hubo choque con el límite de uso.
- **Cifras compartidas (autorizado por el dueño el 2026-11-06).** `check_docs.py` y el hook de push
  exigen que los totales de preguntas, skills, lecciones, términos y cursos del ledger (fila
  «Contenido»), de `docs/ARCHITECTURE.md`, de `CATALOGO_MAESTRO.md` §1 y de `frontend/src/lib/catalog.ts`
  coincidan con el banco. **Cada carril cambia, en su PR de contenido, solo esos números**, con el
  resultado de `python scripts/project_snapshot.py`, y deja `check_docs.py` en «All checks PASSED». No
  toca el texto ni el estado de ninguna fila, ni `STATUS.md`, `CHANGELOG.md` ni este plan.
- **Peligro conocido de esas cifras.** Dos PR que parten de la misma base y suman el mismo delta editan
  las mismas líneas con el mismo valor: no chocan al fusionarse, pero dejan `master` con un total
  equivocado. Por eso se fusionan de uno en uno, y **tras cada fusión el siguiente PR hace
  `git merge origin/master` y regenera esos números** antes de que el dueño lo fusione. La coordinadora
  avisa y comprueba `check_docs.py` sobre master más ese PR.
- **Orden de fusión:** primero #418 (documentación y metas que los carriles necesitan), luego un PR
  detrás de otro.

## 7. Registro

| Fecha | Qué | Resultado |
|---|---|---|
| 2026-10-03 | Plan escrito y decisiones del dueño (ADR-59) | Piloto 37.25 pendiente |
| 2026-11-01 | **Piloto de lecciones largas con Haiku 5.5** (sesión «Plan C», rama `claude/haiku-piloto-2026-11-01`): 10 lecciones de track01 desde `cpython-docs` (PSF-2.0), escritas y revisadas por Haiku, 40 agentes | **No superado: 6 de 10** frente a un criterio de 8 de 10 fijado antes de correr; 3 con defecto grave confirmado por ≥ 2 revisores y 1 con una copia de 10 palabras seguidas (máximo 8); código 10/10 ejecuta y coincide. Coste: 4.439.087 tokens de subagente, por encima del tope de 3 M que la sesión se había fijado. Sin integrar. No sustituye al piloto de §5.4 |
| 2026-11-06 | **ADR-92 firmada por el dueño** (lección larga: campo nuevo, la corta intacta; fin de la pausa de ADR-70 #5; H.55 decidida) | Siguiente: piloto de 10 lecciones largas con Sonnet como escritor y revisor (§5.4), con coste aquí |
| 2026-11-06 | **ADR-99, aceptación en bloque de las 18 decisiones del plan** (dueño: «acepta todas tus recomendaciones y actualiza el plan») | ADR-90 retirada; ADR-91 solo track01–03; orden §5; A en bloque con tope de 60 M por track; exenciones en metas; L de Microsoft = 50 de trabajo; ids de modelos en `CLAUDE.md`; 39.48 (resembrar ids) nueva; H.50, H.55 y H.57 decididas; documentación del piloto Haiku integrada como registro |
| 2026-10-03 | **Piloto 37.25:** 10 Q de sk440203 (AZ-900, Azure Storage) desde 4 artículos de `azure-docs` (CC BY 4.0) | Revisión: **0 blocker, 1 major** (distractor defendible, corregido), 17 minor; 0 descartadas; 10/10 citas literales (comprobado con búsqueda en el texto). Puerta §7 PASS. Coste: 21 agentes Sonnet, 1.762.599 tokens de subagente según el Workflow (≈ 176 k por pregunta aceptada, casi todo relectura de artículos de ~3.400 palabras), 212 s de pared. Precio en dólares sin calcular |
| 2026-10-04 | **Producción 37.10, track44 (AZ-900):** 190 Q en 10 skills (sk440201–sk440305), desde fragmentos de 7 repos de Microsoft Learn (CC BY 4.0; `entra-docs`, MIT) | Integradas 190, 0 descartadas; posiciones 48/47/47/48. Revisión del pase que entra: **1 blocker y 17 major en 17 preguntas** (8,9 %, bajo el umbral del 30 %), 433 minor; todas corregidas; releídas a mano contra su fragmento las 7 marcadas como no literales o no respaldadas y 5 al azar. Comprobación literal: 190/190 (el script cazó una mutación a propósito). Puerta §7 PASS. **Coste: 58.358.792 tokens de subagente, ≈ 307 k por pregunta**, porque fueron **dos pases**: el primero (29,1 M) se quedó sin 18 correctores por el límite de sesión, y al reanudarlo la caché solo sirvió a los 19 escritores; revisores y correctores corrieron otra vez (29,2 M). Un pase completo habría costado ≈ 153 k por pregunta, frente a 176 k del piloto: los fragmentos casi no abaratan. Pendiente: averiguar por qué la reanudación no reutilizó a los revisores antes del próximo track |
| 2026-10-04 | **Producción 37.10, track46 (DP-900):** 208 Q en 16 skills (5–16 por skill según la fuente disponible), desde fragmentos elegidos a mano de `azure-docs` (Storage, Synapse, Data Factory, Stream Analytics), `sql-docs` (Azure SQL y tablas) y `architecture-center` (guía de datos), los tres CC BY 4.0 leído en su `LICENSE`. `azure-databases-docs` (Cosmos DB, MySQL, PostgreSQL) y `powerbi-docs` piden credenciales al clonar: no se usan, por no poder leer su licencia | 211 escritas → 208 integradas (fuera: 1 duplicada entre skills, 1 con un anuncio que caduca y 1 duplicada exacta que cazó `test_originality`). Revisión: **0 blocker y 12 major (5,8 %)**, todos corregidos; 409 minor. Cita literal 208/208 (con una mutación en rojo). `check_expl_key`: 10 sospechosas leídas; las 7 nuevas están bien y las 3 malas son de las 96 previas de plantilla (deuda aparte). La guarda de relleno cazó 2 opciones con «by default», reescritas. Puerta §7 PASS; track46 en 304/300. **Coste: 34.117.408 tokens de subagente, ≈ 164 k por pregunta** (lote A partido por el límite de uso y revisado con un workflow solo de revisión que lee las preguntas de fichero, sin reanudar). Que cada revisor lea solo su fragmento **no** abarata: el coste fijo es el contexto con el que arranca cada subagente, no el texto de la fuente |
| 2026-10-29 | **ADR-85, lote 1 de 37.10: track11 AIF-C01 (variante `cita`).** 90 preguntas, 6 por cada una de las 15 skills, desde 197 fragmentos de 66 páginas de `docs.aws.amazon.com` (CC BY-SA, se redacta con palabras propias). Un escritor, un revisor adversario y un corrector Sonnet por skill (45 agentes) | 90 escritas → **86 integradas**. Revisión del primer pase: **0 blocker y 5 major (5,6 %)**, todos corregidos; 164 minor. Luego, **gemelas**: dos §7 (10-30) cazaron preguntas con la misma situación y la misma clave que **reservadas del simulacro** de track11 o la práctica de MLA-C01, con otras palabras. Jaccard daba 0,15–0,47: **una guarda léxica no las ve**. Lo que sí: vecinas TF-IDF de todo el banco como filtro y **un juez Sonnet por skill** con toda la práctica y las reservadas de su skill. El juez marcó **31 de 76** (más las 14 que ya se habían quitado); se reescribieron 45, y la revisión de las nuevas dio 8 blocker (8 gemelas más) y 7 major, todos corregidos, 71 minor, 0 descartadas. Se quitaron 4 sobre modelos de un proveedor concreto (Grok, OpenAI, tabla de regiones de ajuste fino), que caducan con cada versión. La correcta había quedado en la cuarta opción 36 de 86 veces; se movió por un hash del id, sin tocar el orden de los distractores, a 22/22/21/21. Comprobación a máquina 86/86: esquema, 4 + 4 opciones, la correcta no es la más larga y ningún tramo de 8 palabras del corpus; la guarda cazó 3 mutaciones a propósito. Práctica 225 → 311. **Coste: 10.744.127 tokens de subagente (4,70 M el pase inicial, 2,92 M el juez y los sustitutos, 3,13 M su revisión y corrección), ≈ 125 k por pregunta integrada**; sin las gemelas habría sido ≈ 52 k por pregunta escrita. **Pista de longitud** (tercer §7): la correcta era la más corta en el 52 % / 58 % (EN/ES) de las 86 y en el 56 % / 73 % de las 116 reservadas; un Workflow (escritor, revisor, corrector) reescribió solo opciones de 26 y 53 preguntas, a 22 % / 28 % y 28 % / 28 % (no a 0, que sería otra pista); revisión 0 blocker y 12 major, corregidos; 3.216.968 + 4.316.134 tokens. El cuarto §7 vio que, al pedir «sin absolutos en los distractores», algunos se volvieron defendibles: un juez Sonnet repasó los 130 distractores cambiados, reparó 33 en 28 preguntas (0 blocker y 0 major en su revisión), 3.135.476 tokens. **Total del lote con los arreglos: 21,4 M de tokens de subagente.** **Desde el lote 2, el juez de gemelas va dentro del método** y la comprobación a máquina mide también la parte de preguntas en las que la correcta es la más corta: el paquete del escritor trae las reservadas y las vecinas del banco, y el juez corre antes del revisor |
| 2026-10-30 | **ADR-85, lote 2 de 37.10: track09 PCEP (variante `reusar`).** Fuente: documentación de Python de la rama 3.15 de cpython (la que sirve docs.python.org/3; stdtypes, functions y exceptions viven en `builtins/`), 645 fragmentos por encabezado y por directiva (`#int`, `#ValueError`). Escritor, juez de gemelas, revisor y corrector Sonnet por skill; cada pregunta con `quote` literal del fragmento y, si muestra código, `code_check` que se ejecuta | 66 escritas → **34 integradas** (29 de opción múltiple y 5 ejecutables; el §7 quitó 4 gemelas más del track01). Comprobación a máquina de las 59 de opción múltiple: cita literal, el código de 53 se ejecutó y su salida es la opción correcta, la correcta nunca la más larga, sin coletillas. Revisión: 2 blocker y 10 major en total, corregidos; 0 descartadas por el corrector. **Gemelas:** el juez dentro del Workflow (práctica y reservadas de la skill + 25 vecinas) cazó 1; un juez posterior contra **todo** el banco (8 vecinas TF-IDF por pregunta) quitó **21 de 45** y, tras reponer 14 con las 80 más parecidas como prohibidas, **5 de 14**. El track01 (Python básico) ya cubre casi todos los hechos de PCEP: **desde aquí, el juez de todo el banco va antes del revisor y la lista prohibida sale de todo el banco, no de la skill**. La correcta es la más corta en 5/33. **Suelo de ejecutables:** las 33 bajaban track09 a 13,9 % de práctica ejecutable (suelo 15 %, `check_question_bank`): 7 `fill_blank_exec` más, cada relleno ejecutado y su salida igual a la respuesta; el juez de gemelas quitó 2 (una de ellas, la trasposición de matrices, la vio la lectura y no las vecinas TF-IDF). Ejecutable 47/303 = 15,5 %. Práctica 267 → 301. **Coste: 12.829.724 tokens de subagente** (6.074.245 el pase de 45, 4.319.351 la reposición de 14, 2.132.865 las ejecutables, 303.263 los tres jueces), **≈ 377 k por pregunta integrada**: 32 de 66 se tiraron por gemelas. **Lección:** aun con juez, el §7 que lee a mano el track01 encuentra gemelas que TF-IDF no trae, y cada ronda encontraba más. **El dueño fijó el criterio (ADR-85 #5):** gemela es solo frente a la misma certificación (práctica o reservada) o a otra certificación; un hecho repetido de un track de aprendizaje es refuerzo. Con ese criterio, las 2 que marcó el tercer §7 (frente a `q010403011` y `q010302002`) se quedan |
| 2026-10-30 | **ADR-85, lote 3 de 37.10: track44 AZ-900 (variante `reusar`).** 13 artículos de `azure-docs` (CC BY 4.0) en 151 fragmentos; 5 skills de mod4402/4403 (los de fiabilidad y Azure Monitor ya no viven en `azure-docs`; mod4401 sale de la ruta de formación, fuera del índice). **Orden nuevo:** escritor (con las 60 preguntas más parecidas de todo el banco como prohibidas) → juez de gemelas contra todo el banco → revisor y corrector solo sobre las supervivientes | 10 escritas → **9 integradas** (1 gemela). Revisión: 0 blocker, 1 major, 13 minor, corregidos. Cita literal 9/9. La correcta era la más corta en 7/9 (EN) y 8/9 (ES): se alargó solo la correcta de 4, con un matiz del fragmento y revisión, sin tocar distractores → 3/9 y 4/9. AZ-900 295 → 304; **práctica de las 11 certificaciones completa**. **Coste: 1.792.582 tokens de subagente, ≈ 199 k por pregunta integrada.** Lección: la regla de longitud del escritor tiene que decir también «no la más corta» |
| 2026-10-31 | **ADR-85, lote 4 (39.44): relleno de plantilla reescrito en sitio.** 127 preguntas de práctica (MLA-C01 54, AZ-900 27, AI-901 16, DP-900 30) con los mismos ids, porque el cargador no retira preguntas; fuentes: 60 páginas de SageMaker (`cita`) y 6 repos de Microsoft Learn (`reusar`) | Primera pasada: 6 blocker, 34 major, 108 minor en 122 (28 % con blocker/major, bajo la regla de parada); segunda revisión de las 34: 0 blocker, 9 major, corregidas; 0 descartadas; §7: gemelas entre las propias reescritas → juez de gemelas sobre el lote entero, 23 + 5 reescritas (las 5, en serie); §7 n.º 3: 2.ª familia de plantilla, 56 más (+ 20 gemelas en serie); §7 n.º 4: 3.ª familia («primary function of»), 10 más y 4 gemelas antiguas, en serie por certificación (4,2 M); §7 n.º 5: 2 más de MLA-C01 con la 1.ª familia sin «del servicio» y un «MLA-C02» inexistente, desde fragmentos de Bedrock (0,6 M); §7 n.º 6: esas 2 eran gemelas de AIF-C01 (mismo corpus) y 5 de una línea llevaban español en `options_en`; 7 reescritas, 4 de ellas una segunda vez por nivel o por gemela (3,7 M); §7 n.º 7: 28 definiciones de una línea con distractores de una palabra («Database», «VM», «A web server») repetidos en 5–12 preguntas, reescritas en serie con las preguntas de los tracks 08–11 y 40–46 como prohibidas (≈ 9 M, cota alta: la reanudación tras el límite de uso puede repetir el cómputo de los agentes en caché). **232 preguntas, ≈ 65 M de tokens, ≈ 282 k por pregunta** **§7 n.º 8 (REFUTADA): 45 preguntas más (36 con distractores de saco con sufijo, `q4401053` con `options_en` en español y 8 gemelas entre ellas y el banco), ≈ 15,8 M de tokens; lección: la guarda de saco no quitaba «by default / per the specification» y la de idioma no veía listas idénticas a las ES.** |
| 2026-11-06 | **Carriles de contenido autorizados** (enmienda de ADR-99: el dueño delegó en la sesión de progreso; respuesta «autorizo con cambios») | Carriles 1 y 2 primero; ante el «autoriza todo completo» del dueño (15:59 UTC) se crean también el 3, el 4 y el 5 a las 16:12. Los lotes B y C siguen esperando su «sí». Choque abierto con el hook de push por las cifras compartidas: punto 6 de la enmienda |
| 2026-11-06 | **El dueño da el «sí» a los lotes B y C** (track19 y 23; 20, 21, 16, 29, 05, 04, 17, 13, 06 y 07), en el chat de la sesión coordinadora | Los 23 tracks pendientes de 37.6 quedan autorizados con los topes de ADR-99 #6. El ritmo lo sigue marcando la coordinadora: sin track nuevo hasta medir el coste por pregunta tras el límite de uso de 5 h |
| 2026-11-06 | **Carril 2, lote track02 (37.6, nivel A).** 8 skills nuevas (dataclasses, enum, unittest, doctest, re, contextlib, logging, glob y pathlib) en el módulo nuevo mod0207 y en mod0201 y mod0205, desde `cpython-docs` (PSF-2.0, `reusar`). Cifras del **informe del carril**, verificadas por mí al final de la fila; PR #445 | 80 escritas → **80 integradas**, 0 descartadas, 0 gemelas marcadas. Revisión: 0 blocker, 1 major (un hueco de doctest con 2 respuestas válidas) y 11 minor, todos corregidos. La comprobación a máquina cazó lo que el revisor no vio: 4 preguntas con la correcta la más larga y 8 ejecutables que no corren en el navegador. **Coste: 4.322.919 tokens de subagente (2.617.324 el pase cortado por el límite de uso y 1.705.595 el reintento), ≈ 54 k por pregunta integrada**, frente a 125–377 k de los lotes 1–4: este lote no tuvo reposiciones por gemelas. Un choque con el límite de 5 h, un solo reintento. **Defecto de producto hallado:** `frontend/public/pyodide-worker.js` bloquea el módulo `os` incluso cuando lo importa la biblioteca estándar por dentro, de modo que `unittest`, `doctest`, `pathlib`, `glob` y `tempfile` dan `ImportError` en el navegador. Esas preguntas pasaron a `code_output` (como ya lo está `pytest` en sk020501), y el botón «Ejecutar para verificar» de `QuizScreen.tsx` aparece en toda `code_output` con código y fallará en ellas. sk020506, sk020507 y sk020704 no tienen ninguna pregunta ejecutable en el navegador. `pytest backend/tests/content`: un fallo (les200203, EXPLAIN de SQLite en la lección SQL de track20) que el carril ve igual sin sus cambios. **Verificación independiente de la coordinadora (PR #445, rama `claude/python-track02`):** el lote se limita a track02 (en `tracks.json` solo cambia track02, de 6 a 7 módulos —mod0207 nuevo y dos módulos que pasan a 7 skills— y de 24 a 32 skills, con las 24 existentes sin ningún campo modificado; glosario de 43 a 51 con los existentes intactos); 80 preguntas nuevas en 8 ficheros (32 `mcq`, 8 `true_false`, 8 `fill_blank`, 10 `fill_blank_exec` y 22 `code_output`), 10 por skill, todas de práctica, con 4 con código por skill; las soluciones de referencia de los ejecutables entran en `exec_reference_solutions.json` (+40 líneas); **los 12 ids `code_output` que no corren en el navegador los reproduje por un método distinto al del carril** (análisis estático de los `import` del código del enunciado frente a su ejecución en el sandbox real): coinciden exactamente, 4 en sk020506 (`unittest`), 4 en sk020507 (`doctest`) y 4 en sk020704 (`pathlib`, `glob`, `tempfile`); `check_question_bank`, `question_diversity`, `catalog_coverage --check` y `check_docs` pasan en la rama; **suite entera de `tests/content` repetida por mí: 78.024 pasan, 1 falla (`les200203`, el mismo fallo de SQLite del entorno) y 21 xfail**; leída una muestra de 10 preguntas no ejecutables: los hechos son correctos (por ejemplo, `__hash__` queda en `None` con `eq=True` y `frozen=False`, y cada docstring de `doctest` parte de una copia de los globales) y no vi defectos (no es revisión completa). Cifras compartidas: solo números; queda sin tocar la prosa de `CATALOGO_MAESTRO.md` con 730 y 12.166 (líneas ~432, 434, 439 y 558), que `check_docs` no marca |
| 2026-11-06 | **Piloto de lecciones largas con Sonnet (carril 5, PR #434).** 10 lecciones de track01 desde `cpython-docs` (rama principal, docs 3.15, sha 3c92a06e; el índice anota 80f9aa0b); 10 escritores y 30 revisores independientes (3 por lección), todos Sonnet. Criterio fijado antes: 8 de 10 sin `blocker`/`major` confirmado por ≥ 2 revisores, código 10/10, copia ≤ 8 palabras; aplicado a la lección sin corrector | **NO SUPERADO y regla de parada superada** (más de 3 de 10 con grave confirmado). Código 10/10 en Python 3.12 y 3.13. Copia: pl04 y pl10 con 10 palabras seguidas (fallan). 0 blocker y 27 major en 8 de 10 lecciones. Graves confirmados por ≥ 2 revisores en pl03, pl04, pl05, pl08 y pl09; pasan 4 de 10 con el criterio estricto (pl01, pl02, pl06, pl07). **Reproduje dos fallos** que el carril da por reproducidos: en pl10 el entero 3602879701896397 tiene 52 bits y no 53 (`bit_length`), y pl03 anuncia «siete métodos de lista» con más de siete en su código. Lectura del propio carril: casi todos los graves son «cierto y ejecutado, pero no está en el fragmento asignado», una incoherencia de su diseño (la regla del escritor decía «fuente o ejecución» y los revisores exigieron «fuente»), no una incapacidad demostrada del modelo. No es comparable sin más con el 6/10 de Haiku, porque los revisores eran distintos. **Coste: 3,86–5,49 M de tokens de subagente** (1.639.107 los escritores y 3.855.636 la segunda pasada; el workflow no dice si esta incluye los escritores servidos de caché), 386–549 k por lección; tope de 8 M respetado. Un choque con el límite de 5 h, un reintento. **Decide el dueño** (ADR-92 y regla de parada): repetir con el diseño corregido (un fragmento por bloque y datos de visual bilingües) o sacar las largas del calendario |
| 2026-11-06 | **Carril 1, lote 39.47 (PR #440, rama `claude/cert-39-47`).** Reescritura en sitio de distractores y explicaciones de práctica de track44, 45 y 46 (AZ-900, AI-901, DP-900): 114 con coletilla o «fragmento» más la cola de saco de 76, con 44 comunes = 146 tratadas | 146 integradas, 0 descartadas, **140 cambiadas**; delta de cifras 0. Revisión (Sonnet, 14 lotes y una segunda pasada de 8): 3 blocker, 1 major y 62 minor, corregidos; sin segunda revisión tras el corrector. Guarda nueva `test_no_fragment_mentions` (mutada en rojo por el carril). **Desviación:** la cola de saco no llega a 0 por reescritura sino a **23, con una lista de excepción nominal** que solo puede encoger (nombres de servicio, cifras, listas paralelas; alargarlos crea pista de longitud). 57 de las 146 citan una guía de estudio sin fragmento verificable. **Coste (informe del carril): 5,40 M de tokens de subagente, ≈ 37 k por pregunta tratada**; no recuenta quizá los agentes servidos de caché. Un choque con el límite de 5 h, un reintento. **Verificación independiente de la coordinadora:** 140 cambiadas de 915 preguntas en 9 ficheros; solo cambian opciones (109 ES, 107 EN) y explicaciones (137); enunciado, `correct_index` y texto de la opción correcta idénticos, 0 ids añadidos o quitados; la correcta era la más corta en el 37 % de las 110 con opciones cambiadas y ahora lo es en el 6 % (ES) y 4 % (EN), y nunca la más larga; las tres guardas pasan (8 tests), `check_question_bank`, `question_diversity`, `catalog_coverage --check` y `check_docs.py` pasan en la rama del carril; leída una muestra de 12 al azar sin ver defectos (no es revisión completa). **Suite entera de `tests/content` repetida por mí sobre la rama del carril (HEAD fd348191, tras el merge de la rama del #418): 77.512 pasan, 1 falla y 21 xfail, en 2 min 23 s.** El único fallo es `les200203` (la columna `notused` de `EXPLAIN QUERY PLAN` sale 55 y la lección espera 0): falla igual en mi rama sin los cambios del carril, con SQLite 3.53.1, así que es una guarda que depende de la versión de SQLite del entorno y no del lote |
| 2026-11-06 | **Carril 3, lote track14 (37.6, nivel A).** 8 skills nuevas de JavaScript puro en dos módulos nuevos (mod1407, APIs de la plataforma web: URL, fetch sin red, JSON y `structuredClone`, expresiones regulares; mod1408, calidad, estado y rendimiento: tests, inmutabilidad, reducers, memoización). Fuentes: `react-dev` (CC BY 4.0, entrada nueva en el índice con alias), `nodejs-docs` solo como `cita` y MDN como `cita`. Cifras del **informe del carril**, verificadas por mí al final de la fila; PR #444 | 80 escritas → **80 integradas**, 0 descartadas. La comprobación a máquina rechazó 31 de 80 antes de reparar (≈ 20 con la correcta la más larga, 7 que faltaban, 3 con tramos de 8 palabras, 2 con el hueco vacío dando la respuesta, 2 con opciones de una palabra) y se repararon en un segundo Workflow. Revisión: 1 blocker, 6 major y 20 minor en el primer pase; 1 major y 7 minor en las reparadas; todos corregidos. Los jueces de gemelas marcaron 0 (el carril no pudo verificar que ejecutaran su script; contraste propio con TF-IDF: 23 pares ≥ 0,5 que a mano son hechos distintos). Los 33 `js_exec` dan la misma salida en Node y en un Worker real de Chromium. **Coste: ≤ 6,64 M de tokens de subagente, ≤ 83 k por pregunta integrada** (cota superior: incluye agentes servidos de caché; 1,43 M + 2,82 M + 2,39 M). Un choque con el límite de 5 h, un reintento. track14: 32 skills, 435 preguntas, 8 de 32 con ≥ 3 con código (las 24 existentes siguen en 0 de 24, sin convertir). Delta de cifras compartidas: +80 preguntas, +8 skills, +8 lecciones, +8 términos y +2 cursos. **Verificación independiente de la coordinadora (PR #444, rama `claude/web-track14`):** el lote se limita a track14 (en `tracks.json` solo cambia track14, de 6 a 8 módulos y de 24 a 32 skills, con las 24 existentes intactas; glosario de 40 a 48 con los existentes intactos; `index.json` gana una sola entrada, `react-dev`, sin tocar las demás, y su licencia CC BY 4.0 la contrasté yo en `LICENSE-DOCS.md` de reactjs/react.dev); 80 preguntas nuevas (33 `js_exec` y 47 de opción múltiple, 10 por skill, todas de práctica); **los 33 `js_exec` reejecutados por mí en Node 22: 66 ejecuciones (ES y EN) sin fallos, con el hueco vacío ninguno da la respuesta y ninguno usa `require`, `process`, `import` ni módulos de Node**; las cifras compartidas cambian solo en números (ledger, `ARCHITECTURE.md`, cinco filas de `CATALOGO_MAESTRO.md` §1 y `catalog.ts`); `check_question_bank`, `question_diversity`, `catalog_coverage --check` y `check_docs` pasan en la rama; **suite entera de `tests/content` repetida por mí: 77.996 pasan, 1 falla (`les200203`, el mismo fallo de SQLite del entorno) y 21 xfail**; leída una muestra de 10 preguntas de opción múltiple, hechos correctos y sin defectos a la vista (no es revisión completa). No repetí la prueba en un Worker real de Chromium que hizo el carril |
| 2026-11-06 | **El dueño ordena repetir el piloto de lecciones largas con el diseño corregido.** Criterio, tope y diseño fijados antes de correr en §5.5 | Lo ejecuta el carril 5, rama `claude/sistemas-piloto-v2`. El veredicto se mide igual que en la primera vuelta (antes de corrector) para que sean comparables; tope de 8 M de tokens |
| 2026-11-06 | **Piloto v2 de lecciones largas con Sonnet (carril 5, PR #448, rama `claude/sistemas-piloto-v2`): NO SUPERADO, 3 de 10** (el v1 fue 4). Cifras del **informe del carril** (`scripts/content_qa/piloto_lecciones_sonnet_v2/INFORME.md`) | Criterio idéntico al v1 y medido antes de corrector: código 10/10 en Python 3.12 y 3.13; copia ≤ 8 en las 10 (el v1 falló pl04 y pl10); pero **7 de 10 con grave confirmado por ≥ 2 de 3 revisores** (pl02, 03, 05, 06, 07, 08, 09), por encima de la parada (> 3); 4 `blocker` y 43 `major` frente a 0 y 27 del v1. El verificador local arregló copia, longitud, programas huérfanos o no ejecutables, visual monolingüe e ids; no arregló los hechos ciertos fuera del fragmento asignado ni errores de contenido (pl06 «un `ZeroDivisionError` acaba en el `except ValueError`», falso; pl07 «otras dos canciones» con una; pl05 «cuatro formas» con cinco filas). Ampliar la fuente de pl08 no la hizo pasar. No se lanzó corrector. Coste: ≈ 5,20 M de tokens (1.957.826 la pasada 1 cortada por el límite, 3.246.682 la 2), escritores ≈ 1,5 M; un choque con el límite, un reintento. **Recomendación del carril y de esta coordinadora: sacar las largas del calendario y quedarse con las cortas; otra vuelta sería un diseño nuevo, no una corrección. Decide el dueño.** Verificado por mí solo el hecho de Python de pl06 (`ZeroDivisionError` no entra en `except ValueError`); el resto es informe del carril |
| 2026-11-06 | **Carril 2, lote track03 (37.6, nivel A).** 8 skills nuevas (weakref, `__slots__`, contextvars, TypedDict/Literal/Final/NewType, `match`/`case`, ExceptionGroup, decimal y fractions, functools) en el módulo nuevo mod0307 y en mod0301, 0302 y 0304; PR #447 | 80 escritas → 80 integradas, 0 descartadas. Revisor: 1 `blocker`, 1 `major`, 17 `minor`, corregidos. Esta vez los escritores recibieron la lista de módulos bloqueados del sandbox: 0 `code_output` no ejecutables. Coste ≈ 3,92 M de tokens (3.195.144 + 721.740), ≈ 49 k por pregunta; un choque con el límite, un reintento. **Verificación independiente de la coordinadora (rama `claude/python-track03`):** 80 preguntas en 8 ficheros, 16 con código y ninguna importa un módulo bloqueado (análisis estático de los `import`; **no reproduje la ejecución en Pyodide**, la del carril es informe); `catalog_coverage --check`, `check_question_bank` y `ledger.py check` pasan; **suite entera de `tests/content` repetida por mí: 78.006 pasan, 1 falla (`les200203`, el mismo de SQLite) y 21 xfail**, igual que el carril. Mismo delta de cifras que el #445: el segundo que se fusione necesita `git merge origin/master` y regenerar cifras. Sin revisión de hechos por mi parte |
| 2026-11-06 | **Carril 3, lote track26 (Git, 37.6, nivel A).** 12 skills nuevas (mod2606 deshacer e historial, mod2607 configuración y referencias, mod2608 herramientas avanzadas y GitHub) × 10 `multiple_choice`, 12 lecciones y 32 términos (track exento de ejecución por escrito); PR #450, rama `claude/web-track26`. Cifras del **informe del carril**: 120 integradas tras 8 reposiciones (6 rechazadas a máquina, 3 quitadas por gemelas), revisor 1 `blocker`, 17 `major` y 41 `minor`, corregidos; ≤ 8,67 M de tokens, ≤ 72 k por pregunta, un choque con el límite y una reanudación | **Verificación independiente de la coordinadora (rama `claude/web-track26`, PR #450):** 120 preguntas en 3 ficheros, todas `multiple_choice`; la correcta es la más larga en 1 y la más corta en 1 de 120 (opciones ES); `catalog_coverage --check`, `check_question_bank`, `question_diversity` y `ledger.py check` pasan; **suite entera de `tests/content` repetida por mí: 78.426 pasan, 1 falla (`les200203`, el de SQLite) y 23 xfail**, igual que el carril tras su corrección (su primer informe decía 78.428 sin haberlo observado). Licencia de git-lfs (MIT, «Copyright (c) 2014- GitHub, Inc. and Git LFS contributors») **leída por mí en el `LICENSE.md` de `main`**; el `LICENSE` de `github/docs` es el texto de CC BY 4.0, pero la página no dice a qué material se aplica (que el contenido sea CC BY y el código MIT es del carril, no verificado). Muestra de 6 preguntas leída; **ejecuté yo en Git 2.43.0 dos de sus afirmaciones** (`git -c` vence a `GIT_CONFIG_COUNT`, y `git tag v -m` sin `-a` crea un objeto de etiqueta anotada) y coinciden; las otras 4 no las ejecuté. Los 32 términos no tuvieron pasada completa de corrector. Mismo delta de cifras de partida que el #444: lo regenera quien se fusione segundo |
| 2026-11-06 | **Carril 2, lote track12 (SQL, 37.6, nivel A).** 12 skills nuevas (CREATE TABLE y tipos, ALTER/DROP, restricciones, FOREIGN KEY, INSERT/UPDATE/DELETE, transacciones, vistas, UNION/INTERSECT/EXCEPT, self y cross join, CASE/COALESCE/NULLIF, funciones de texto y numéricas, fechas) en los módulos nuevos mod1206–mod1208; fuente `sqlite-docs` (dominio público); PR #451, rama `claude/python-track12`. Cifras del **informe del carril**: 120 escritas → 120 integradas (el juez repuso 1 gemela), revisor 1 `blocker`, 11 `major` y 31 `minor` corregidos, ≈ 5,60 M de tokens (≈ 47 k por pregunta), sin choque con el límite | **Verificación independiente de la coordinadora (rama `claude/python-track12`, PR #451):** 120 preguntas en 12 ficheros (60 `multiple_choice`, 12 `true_false`, 36 `sql_exec`, 12 `fill_blank`); en las 72 con opciones la correcta es la más larga en 8 y la más corta en 11; `catalog_coverage --check`, `check_question_bank`, `question_diversity` y `ledger.py check` pasan; **suite entera de `tests/content` repetida por mí: 78.220 pasan, 1 falla (`les200203`) y 21 xfail**, igual que el carril. **Cambio de guarda dentro del lote:** `backend/tests/test_diversidad_banco.py::test_mutacion_opciones_de_una_palabra` añadía 120 sintéticas fijas y con track12 en 420 preguntas dejaba de cruzar el umbral (la guarda no vigilaba); ahora `max(120, 2 × banco)`; leí el diff (3 líneas) y ejecuté el fichero (14 pasan), no repetí la mutación a mano. **Hallazgo sin arreglar (S1/guardas):** `test_lessons.py::_format_like_sql_worker` formatea NULL como `None` y el worker del navegador y `test_sql_exec_questions._js_str` dicen `null`; una lección SQL que muestre NULL falla el test aunque el navegador sea correcto (el carril cambió el SELECT de l120604); no lo reproduje. No re-ejecuté el SQL en sql.js. Mismo delta de cifras de partida que #445, #447 y #450 |
| 2026-11-07 | **Guarda fuera de `tests/content` que bloquea a todos los carriles: `backend/tests/integration/test_playground_contextual.py` fijaba el total de lecciones (730) y su reparto por runtime.** Hallada por la coordinadora al leer el delta de track15 (el carril 5 la subió a 750 y 142) | Reproducido por mí: en las ramas de track12 (#451) y track26 (#450) falla (`742 != 730`; sql 44, None 134), y en ninguna rama de carril se tocó el test; los carriles solo corrían `tests/content`, que no la incluye. Cada PR que añade lecciones la rompía y, con totales fijos, todos chocaban al fusionar. **Arreglo en la rama de la coordinadora (#418):** suelos (≥ 548 Python, ≥ 32 SQL, ≥ 28 JS) y un test nuevo que exige que toda lección sin runtime sea de un lenguaje que el navegador no ejecuta o no pase `ast.parse`; **mutada a propósito** (`return "python"` → `return None` en `lesson_code_runtime`): las dos guardas y el test parametrizado saltan en rojo; restaurado. Los PR de carril que toquen esa línea deben quedarse con esta versión. Pendiente: la suite de integración entera no la he pasado (necesita Postgres) |
| 2026-11-07 | **Carril 5, track15 (Linux/Bash, 37.6, nivel A).** 20 skills nuevas (comodines, comillas, find/locate, enlaces, permisos especiales y umask, disco, tar y gzip, paquetes, jobs, cron y at, estado de salida, arrays, heredocs y read, expansión de parámetros, set -euo y trap, sort/uniq/cut, vi/nano, systemd, logs, ssh) en los módulos nuevos mod1504 y mod1505; fuentes tldr-pages (CC BY 4.0), exercism-bash (MIT) y el manual de Bash como cita; PR #452, rama `claude/sistemas-track15`. Cifras del **informe del carril**: 200 integradas (80 mcq, 40 tf, 40 fill_blank, 40 code_output), juez repuso 6 gemelas, correctores sustituyeron 17; revisor 2 `blocker`, 27 `major`, 55 `minor` (≤ 14,5 % con grave; por lote 3,3 / 20 / 7 / 24 %); 12.029.502 tokens, ≈ 60 k por pregunta, 0 choques con el límite | **Verificación independiente de la coordinadora (rama `claude/sistemas-track15`, 85d383dd):** 200 preguntas en 20 ficheros, **0 con campo `code`** (no sale el botón de Pyodide); en las mcq de 4 opciones la correcta es la más corta única en 14–15 de 80 (ES/EN) y la más larga en 0–1 (los 40 tf dan empates por construcción, no sesgo); `catalog_coverage --check`, `check_question_bank`, `question_diversity`, `ledger.py check` y `check_docs` pasan; **suite entera de `tests/content` repetida por mí: 78.771 pasan, 1 falla (`les200203`) y 21 xfail**; tras el merge del arreglo, `test_playground_contextual.py` idéntico al mío y 11 pasan. **Ejecuté en bash 4 `code_output` al azar** (`false | true` con y sin `pipefail`; `sort -rn | head`; `set -e` con `f && ...`; `ex -s` con `/bee` y `d`): la salida coincide con la opción correcta en las 4. Licencias de tldr-pages y exercism-bash leídas por mí en la fuente (11-06). No leí las 200 ni ejecuté las 40 `code_output` restantes; las de systemd, paquetes y ssh no se pueden ejecutar aquí (el carril las revisó contra el fragmento, [Likely]). Dos correcciones del carril (q150108001, q150205008) sin re-revisión independiente. «Con código» de track15 sigue 0/32 por diseño. La fila de track15 de `CATALOGO_MAESTRO.md` §2 («180 Q, 3 módulos, 12 lecciones») quedó sin actualizar: pendiente |
| 2026-11-07 | **Carril 3, lote track27 (MongoDB, 37.6, nivel A; exento de ejecución).** 12 skills nuevas (BSON, operadores de consulta, read/write concerns, transacciones, replica sets, sharding, RBAC, cifrado, índices de texto/TTL/geo, cursores, validación, `$lookup`/`$unwind`/`$group`) en mod2706–mod2708; fuente `mongodb-docs` (CC BY-NC-SA 3.0, **cita**, sin copia); sk270704 cambió de backup a cifrado porque la fuente no trae mongodump; PR #453, rama `claude/web-track27` (8366420). Cifras del **informe del carril**: 120 integradas, revisor 0 `blocker`, 17 `major` y 30 `minor` corregidos, ≤ 7,73 M de tokens (≤ 64 k por pregunta), un choque con el límite y una reanudación | **Verificación independiente de la coordinadora (rama `claude/web-track27`):** 120 `multiple_choice` en 3 ficheros; en las de 4 opciones la correcta nunca es la única más larga ni la única más corta (0/120 y 0/120; regla del carril, no azar); `catalog_coverage --check`, `check_question_bank`, `question_diversity`, `ledger.py check` y `check_docs` pasan; el rama contiene `7a423260` con el test de integración idéntico (11 pasan); **suite entera de `tests/content` repetida por mí: 78.388 pasan, 1 falla (`les200203`) y 21 xfail**. Leí 6 preguntas al azar: coinciden con lo que sé de MongoDB ([Likely], sin ejecutar nada; no hay MongoDB aquí). La licencia de la fuente es la entrada de 09-26 (no la releí en origen: mi intento de leer el LICENSE de `mongodb/docs` dio 404). Mismo delta de cifras de partida que #444, #445, #447, #450, #451 y #452 |
| 2026-11-07 | **Carril 4, lote track18 (Docker y Kubernetes, 37.6, nivel A; exento de ejecución, ADR-99 #8).** 12 skills nuevas en los módulos nuevos mod1806–mod1808 (sk180803 = gestión declarativa, Kustomize y CI: el nodo GitOps no tiene fuente `reusar`, cada pregunta sale de un fragmento de kubernetes-website o docker-docs); fuentes `reusar` docker/docs y kubernetes/website; PR #437 (ya existía como copia de seguridad y se reutilizó), rama `claude/nube-track18` (c5a6cace). Cifras del **informe del carril**: 144 escritas → 120 integradas (2 gemelas, 22 excedentes), revisor 0 `blocker`, 13 `major`, 59 `minor`; 21 rechazadas a máquina; repaso de 13 reparadas: 4 `major`, 3 corregidas a mano sin re-revisión; 107 de 120 sin segunda revisión tras el corrector; ≈ 9,73 M de tokens (cota alta), ≈ 81 k por pregunta; 2 choques con el límite; pasó el aviso de 6 M sin avisar al cruzarlo | **Verificación independiente de la coordinadora (rama `claude/nube-track18`):** 120 `multiple_choice` en 3 ficheros; correcta única más larga 0 y única más corta 0 (regla del carril); posiciones A/B/C/D = 25/30/35/30; `catalog_coverage --check`, `check_question_bank`, `question_diversity`, `ledger.py check` y `check_docs` pasan; la rama contiene `7a423260` con el test de integración idéntico (11 pasan); **suite entera de `tests/content` repetida por mí: 78.388 pasan, 1 falla (`les200203`) y 21 xfail**. **Licencias leídas por mí en origen (11-07):** `docker/docs` LICENSE = Apache 2.0 y `kubernetes/website` LICENSE = CC BY 4.0 (el LICENSE de la raíz; si el contenido de docker/docs tiene otra licencia aparte no lo he comprobado). Leí 6 preguntas al azar y coinciden con lo que sé de Kubernetes y Docker ([Likely], sin ejecutar nada). **Los 12 ejemplos de lección no están ejecutados** (shell ilustrativo, `executable: false`); `test_lessons.py` exige `example_code` y `example_output` en toda lección (aviso para track22 y track30). Mismo delta de cifras de partida que #445, #447, #450, #451, #452 y #453 |
| 2026-11-07 | **Carril 1, 37.24 reservadas: MLA-C01, piloto de 10 + lote agrupado de 25 (PR #454, rama `claude/cert-37-24`, b8129e65).** Método: candidatas del wip cuyo texto no está en el banco; páginas `docs.aws.amazon.com` que ya citan las 331 de práctica de track43, reconstruidas por TF-IDF; un agente por skill y fase en el lote agrupado. Cifras del **informe del carril**: 35 escritas = 35 integradas (3 → 38 de 130), revisor 0 `blocker` y 7 `major` (3 residuales tras corrector, corregidos por el carril), 19 «corregidas» y 16 «nuevas» (46 %); piloto ≈ 340 k tokens por integrada, lote agrupado ≈ 142 k, acumulado 6,85 M (196 k por integrada); extrapolación del carril para el resto de reservadas ≈ 140–160 M de tokens | **Verificación independiente de la coordinadora (rama `claude/cert-37-24`):** el PR contiene mi rama (`7a423260`) y añade 35 preguntas `pool: simulacro` en `reservadas_mod4301–4303.json`, más el README del método; `catalog_coverage --check`, `check_question_bank`, `question_diversity`, `ledger.py check` y `check_docs` pasan; test de integración 11 pasan; **suite entera de `tests/content` repetida por mí: 77.719 pasan, 1 falla (`les200203`) y 21 xfail** = informe. Leí 2 preguntas y contrasté 1 con su página de origen: «no lock-in … built on open source DeeQu» está en `docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html`. **No pude verificar a máquina la cita literal:** el campo `fragment` está vacío en el repo (ADR-46), así que su comprobación 35/35 es del carril contra páginas descargadas fuera del repo. El PR incluye cambios de `CLAUDE.md`, docs y metas de #418 porque depende de él. **Decisión de presupuesto pendiente del dueño:** reservadas restantes a ≈ 142 k por pregunta ≈ 140–160 M de tokens (estimación del carril) frente a ≈ 50–80 k por pregunta de los lotes de tracks; carril 1 en espera hasta que el dueño decida |
