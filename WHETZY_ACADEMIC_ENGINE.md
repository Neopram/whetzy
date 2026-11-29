> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Motor académico

Cómo aprende, evalúa y certifica Whetzy según el código. Constantes (valores del código, **Verificado** por el agente con cita de línea): BKT P(L0)=0,1, T=0,2, G=0,25, S=0,1; FSRS-6; Elo con K de 64 a 12; colocación CAT de 20 ítems; banda de evidencia: mínimo 7 respuestas, dominio 0,95, precisión fuerte 0,7, tope sin práctica 0,94.

## Diagrama 11 — Una sesión de práctica (real)

```mermaid
sequenceDiagram
    participant UI as PracticeScreen / QuizScreen
    participant E as endpoints/quiz.py
    participant Q as services/quiz.py
    participant EN as engine BKT FSRS Elo
    participant DB as PostgreSQL
    UI->>E: POST /quiz/start modo study o review, 10 preguntas
    E->>E: exam exige plus, cupo Free apagado por flag
    E->>Q: start_session
    Q->>DB: candidatos: skills fijada, FSRS vencidas, desbloqueo de módulo, puerta de lección
    Q->>Q: skill por peso 1.1 menos p_known, pregunta entre las 5 más cercanas a P=0.75
    Q->>DB: crea StudySession
    UI->>E: POST /quiz/answer event_id idempotente
    E->>Q: submit_answer corrige en servidor
    Q->>EN: Elo del ítem, BKT con guess, cota por fuente, FSRS
    Q->>DB: Response con p_known antes y después, selection_policy
    Q->>DB: XP, racha, combo, gamificación y commit
    Q-->>UI: correct, explicaciones, skill_mastery, next_question
    UI->>E: POST /quiz/end
    E->>DB: award_learning_credits
```

## Diagrama 12 — Evaluación, credencial e insignia

```mermaid
flowchart TD
    S["Inicio de intento"] --> K{"Tipo"}
    K -->|"mock simulacro"| M["/exams/mock/start<br/>exige certificación y blueprint<br/>preguntas congeladas"]
    K -->|"final de ruta"| T["/exams/track/id/start<br/>no permite certificaciones"]
    K -->|"test-out de módulo"| TO["/exams/module/id/test-out/start"]
    K -->|"certificador"| C["/exams/certification/id/start<br/>PaymentRequired 402 o NotAvailable 409"]
    M --> SUB["POST submit<br/>tarde = expired y se puntúa igual"]
    T --> SUB
    TO --> SUB
    C --> SUB
    SUB --> SC["Sin respuesta = incorrecta<br/>porcentaje bruto, sin escala"]
    SC --> V{"raw_pct >= pass_pct?<br/>70 por defecto"}
    V -->|no| FIN["Sin certificado"]
    V -->|"si, tipo final o certificador, a tiempo"| CERT["Un certificado por usuario y ruta<br/>código público, QR, badge JSON-LD"]
    V -->|"test-out aprobado"| EV["apply_exam_evidence mueve el dominio<br/>nunca emite certificado"]
    CERT --> PUB["GET /exams/certificates/code<br/>revocado = flag, nunca borrado"]
```

## Reglas de acceso (contraste importante)

- **Verificado por el agente:** `/exams/mock/start`, `/exams/track/*/start` y `/exams/module/*/test-out/start` **no comprueban plan ni paywall**; la única puerta de plan del motor es el modo `exam` de `quiz.py:37` y `certification.access`. La compuerta de pago depende de dos flags apagados hoy: `CERTIFICATION_PAYWALL` y `MOCK_EXAM_RESERVED_POOL_ENABLED`. Esto es coherente con «paywall off», pero significa que **el acceso a simulacros hoy no depende del plan** — el dueño debe saberlo antes de encender el piloto.
- **No verificado por mí:** que todo lo anterior coincida con el comportamiento de producción (las flags de Railway no se leyeron).

## Lectura de subsistema (módulos, algoritmos, tablas y tests)

Rutas relativas a la raíz del repo. `ruta:línea` = leído en esta copia. Lo no leído va al final, en «NO VERIFICADO».

## 1. Módulos y responsabilidad

**Motor (puro, sin BD)**
- `backend/app/services/engine/bkt.py`: BKT de 4 parámetros; `update` (respuesta), `update_unknown` («no lo sé»), `predict_correct`.
- `backend/app/services/engine/fsrs.py`: FSRS-6 (21 pesos) por skill; `review`, `next_interval`, `retrievability`.
- `backend/app/services/engine/elo.py`: Elo de dos lados (alumno-skill, ítem), K decreciente.
- `backend/app/services/engine/placement.py`: CAT IRT (EAP en rejilla; selección Thompson sin llamadas de producción, §7).
- `backend/app/services/engine/evidence_policy.py`: tope y suelo de `p_known` por fuente (practice, duel, test_out, placement).
- `backend/app/services/engine/domain_thresholds.py`: reexporta umbrales de `core/mastery.py`.
- `backend/app/core/mastery.py`: definición única de «dominada» y de banda de evidencia (backend).
- `backend/app/core/config.py`: constantes y flags (`Settings`).

**Servicios**
- `backend/app/services/quiz.py`: sesión de práctica/repaso: elige skill y pregunta, corrige, persiste BKT/Elo/FSRS, XP y racha.
- `backend/app/services/placement.py`: prueba de nivel (sesión `placement`, siembra por módulo al terminar).
- `backend/app/services/mock_exam.py`: sorteo ponderado por dominio y puntuación del simulacro.
- `backend/app/services/track_exam.py`: final de track, test-out de módulo y emisión de certificado.
- `backend/app/services/certification.py`: acceso al examen certificador (paywall, créditos, Paddle) y veredicto.
- `backend/app/services/domain_mastery.py`: media de `p_known` por dominio y «listo para simulacro».
- `backend/app/services/content_loader.py`: carga `content/` en BD (upsert, versión, Elo inicial, retirada con `is_active`).
- `backend/app/services/lesson_gate.py`: puerta de lección (la consume `quiz.py`; solo se leyó su llamada).

**Endpoints y modelos**
- `backend/app/api/v1/endpoints/quiz.py`, `placement.py`, `exams.py`, `content.py`.
- `backend/app/models/exam.py`, `session.py`, `user.py`, `content.py`.

**Frontend**
- `frontend/src/lib/evidenceBand.ts`: bandas (espejo del servidor).
- `frontend/src/pages/QuizScreen.tsx`, `PlacementScreen.tsx`, `PracticeScreen.tsx` (hub de modos). No existe `PreparationScreen`; la pantalla de preparación es `PracticeScreen.tsx`.
- `frontend/src/services/api.ts`: cliente HTTP.

## 3. Algoritmos y constantes

**BKT** (`engine/bkt.py`)
- P(L0)=0,1; P(T)=0,2; P(G)=0,25; P(S)=0,1: `:22-25`.
- Declarar «no lo sé»: P(dk|saber)=0,05; P(dk|no saber)=0,80: `:30-31`.
- Posterior con P(S)/P(G) (`:67-76`), luego transición `p + (1−p)·P(T)` (`:83`) y clamp (`:85`).
- Umbral de dominio `MASTERY_THRESHOLD = 0,95`: `core/config.py:414`, `core/mastery.py:22`.
- P(G) por formato: `true_false` 0,5; opciones 1/n; libre, None (`services/quiz.py:71-82`). El snapshot `engine_transition_snapshot` conserva el override efectivo por respuesta para replay/calibración.
- Un único `BKTModel()` para todos los skills (`quiz.py:58`); `set_params` sin llamadas (`engine/bkt.py:47`).

**Elo** (`engine/elo.py`)
- Rating inicial 1500; K_init 64; K_stable 12; decaimiento en 20 interacciones: `:16-20`; K lineal `:22-27`.
- Escala 400 (`:35`); esperado `1/(1+10^((ítem−alumno)/400))` (`:41-42`); alumno +K·Δ, ítem −K·Δ (`:44-60`).
- Semilla de ítem (`services/content_loader.py:191-203`): IRT → 1500 + 120·d; si no, tier easy 1350, medium 1500, hard 1650, expert 1800.
- La semilla solo se aplica si `elo_updates == 0` (`content_loader.py:262`).

**FSRS-6** (`engine/fsrs.py`; port de py-fsrs sin fuzz ni pasos de minuto, `:1-16`)
- 21 pesos `DEFAULTS` `:29-37`; `STABILITY_MIN` 0,001 (`:39`); `MAXIMUM_INTERVAL` 36500 (`:40`); retención deseada 0,9 (`:72`).
- R(t) = (1 + FACTOR·t/S)^(−w20) (`:80-89`); intervalo `:143-147`.
- Primer repaso (`:159-166`): S = w[grade−1].
- Repaso el mismo día (`:170-171`): S de corto plazo (`:135-141`).
- Fallo, grade 1 (`:172-173`): `next_forget_stability` con tope S/e^(w17·w18) (`:124-133`).
- Acierto (`:175`): `next_recall_stability` (`:109-122`).
- Grados 1 Again, 2 Hard, 3 Good, 4 Easy. `_grade_from_response` (`quiz.py:659-669`): fallo → 1; tiempo < 0,3× esperado → 4; < 1,0× → 3; si no → 2.

**Selección adaptativa** (`quiz.py:62-63`): `TARGET_SUCCESS_PROBABILITY = 0,75`, `CANDIDATE_POOL_SIZE = 5`.

**Bandas y evidencia** (`core/mastery.py`, `frontend/src/lib/evidenceBand.ts`)
- `MIN_EVIDENCE_ANSWERS = 7`: `core/config.py:420`, `core/mastery.py:23`, `evidenceBand.ts:9`.
- `STRONG_MIN_ACCURACY = 0,7`: `core/mastery.py:27`, `evidenceBand.ts:19`.
- Banda (`core/mastery.py:44-55`): `insufficient` si `practice_attempts < 7`; `strong` si `p_known ≥ 0,95` y aciertos/intentos ≥ 0,7; si no, `developing`.
- Frontend (`evidenceBand.ts:35-41`): usa `band` del servidor si llega; si no, recalcula con la misma regla. `evidenceBand.ts:32-34` dice que la tabla `evidenceBand.cases.json` la comprueban ambas suites.
- Dominada = `p_known ≥ 0,95` y `practice_attempts ≥ 7` (`core/mastery.py:32-33`; SQL en `:36-41`).
- Tope de fuente `NON_PRACTICE_MASTERY_CAP = 0,94` (`core/config.py:421`, `engine/evidence_policy.py:24`).
  - Reglas (`evidence_policy.py:37-42`): practice cuenta para la puerta y sin tope; duel, test_out y placement tienen tope; test_out y placement tienen además suelo en el valor anterior.
  - `bound` (`:45-53`).
- `DOMAIN_READY_THRESHOLD = 0,75` (`services/domain_mastery.py:40`); sin datos nunca listo (`:100-104`); simulacro listo si lo están todos los dominios (`:107-110`).
- Desbloqueo por defecto de módulo 0,7: `core/config.py:415`, `models/content.py:80`.

**Prueba de nivel** (`services/placement.py`, `engine/placement.py`)
- `PLACEMENT_LENGTH = 20` (`:59`); `PER_BAND = 5` (`:60`); `_BAND_PASS = 0,6` (`:65`).
- Siembra por módulo: `MODULE_STRONG_ACCURACY 0,70` (`:275`), `MODULE_STRONG_MIN 2` (`:276`), `SEED_STRONG 0,60` (`:277`), `SEED_PRIOR 0,10` (`:278`), `SEED_SHRINK 2` (`:279`); `_module_seed` (`:282-285`). Con historial se conserva el máximo (`:337-339`).
- Motor: rejilla theta −4…4 paso 0,05 (`engine/placement.py:32`); prior N(0,1) y EAP (`:145-178`); defaults `min 20 / max 50 / se 0,30 / skip 0,70 / skip_min 8` (`:58-61`, `:70`).

**Simulacro y track** (`services/track_exam.py`, `services/mock_exam.py`)
- Final de track: 1 pregunta por skill, entre 20 y 50 (`track_exam.py:54-56`, `:268`).
- Test-out: ≥ 2 por skill y ≥ 8 en total (`:73-74`, `:113-126`).
- Duración: 90 s por pregunta, redondeada a 5 min (`:78`, `:140-143`).
- Aprobado por defecto 70 % (`:80`). Test-out: `max(min_mastery × 100, 70)` (`:129-137`).
- Reparto por dominio con resto mayor (`mock_exam.py:93-108`); veredicto por dominio con ≥ 10 preguntas (`:39`).
- Código de certificado: `secrets.token_hex(16)` (128 bits, `track_exam.py:455`).
- Precio: 39,99 USD (`core/config.py:322`); 3000 créditos (`:328`).

## 5. Tablas implicadas

- `study_sessions` (`models/session.py:16`): `mode`, `current_question_id`, `current_selection`, `track_id`, `skill_id`, `module_id`, `domain_id`.
- `responses` (`models/session.py:66-108`): una fila por respuesta, con trazas de BKT, Elo y FSRS.
- `user_skill_states` (`models/user.py:204-242`): `p_known`, `elo_rating`, `fsrs_*`, `attempts`, `correct_count`, `unknown_count`, `practice_attempts`. Unique (user, skill).
- `questions` (`models/content.py:160-220`): `pool`, `elo_rating`, `elo_updates`, `content_version`, `discrimination`, `guessing`.
- `tracks` (`models/content.py:23-50`): `is_certification`, `exam_question_count`, `exam_duration_minutes`, `passing_score_pct`, `cert_*`, `is_active`.
- `mock_exam_attempts` (`models/exam.py:24-84`): `kind`, `module_id`, `pass_pct`, `question_ids`, `expires_at`, `report`, `status`.
- `certificates` (`models/exam.py:87-127`): `code` único, `score_pct`, `questions`, `revoked`.
- `certification_purchases` (`models/exam.py:130-156`): único (user, track) en `:139-141`.

## 6. Tests

Por nombre y, cuando lo había, por el comentario de fuente. El contenido de los tests **no se leyó**.
- Motor: `backend/tests/unit/test_engine_bkt.py`, `test_engine_elo.py`, `test_engine_fsrs.py` (dice replicar vectores de py-fsrs, `engine/fsrs.py:18`), `test_fsrs_misma_sesion.py`, `test_engine_simulator.py`, `test_engine_sim_gate.py`, `test_evidence_policy.py`, `test_evidence_band.py`, `test_domain_thresholds_guard.py` (`engine/domain_thresholds.py:20-21`), `test_domain_mastery.py`, `test_elo_learning_is_immutable.py`.
- Placement: `backend/tests/unit/test_placement_theta.py` (`engine/placement.py:151-152`), `test_placement_params.py`, `test_placement_keeps_mastery.py`; `backend/tests/integration/test_placement.py`, `test_placement_pool.py`, `test_cadena_placement_practica.py`; `backend/tests/test_placement_regla_visible.py` (`PlacementScreen.tsx:40`).
- Práctica: `backend/tests/integration/test_quiz.py`, `test_quiz_eventos.py`, `test_quiz_interactive.py`; `backend/tests/unit/test_quiz_internals.py`, `test_content_quota.py`, `test_lesson_gate.py`.
- Simulacro, track y certificado: `backend/tests/integration/test_mock_exam.py`, `test_track_exam.py`, `test_certification_exam.py`, `test_certification_credits.py`; `backend/tests/unit/test_certification_grant_race.py`, `test_certification_readiness.py`, `test_certification_schema.py`, `test_exam_pass_predictor.py`; `backend/tests/content/test_certification_blueprints.py`.
- Carga de contenido: `backend/tests/integration/test_content_loader.py`; `backend/tests/unit/test_content_loader_retire.py` (`content_loader.py:420`), `test_content_loader_version.py`.
- Frontend: `frontend/src/lib/evidenceBand.cases.json`; `frontend/src/test/evidenceBand.test.ts`, `evidenceBand.paridad.test.ts`, `quizScreen.*.test.tsx`, `placement.test.tsx`, `examSitting.test.tsx`, `components.MockExamCertifying.test.tsx`, `examenes.cifrasReales.test.tsx`, `services.api.quiz.test.ts`, `fidelidad.quiz.test.ts`, `fidelidad.certificacion.test.ts`, `components.CertificateCard.test.tsx`.

## 7. A medio hacer o apagado por flag

- `CERTIFICATION_PAYWALL = False` (`core/config.py:321`): el certificador es gratis para todos (`services/certification.py:113`, `:190`). Sin precio en Paddle (`services/paddle_billing.py:310`). `PADDLE_PRICE_CERTIFICATION` vacío por defecto (`config.py:386`).
- `MOCK_EXAM_RESERVED_POOL_ENABLED = False` (`config.py:343`):
  - El certificador no está disponible para no-staff (`certification.py:78-82`, `:112`, `:320-322`).
  - El simulacro sortea del banco de práctica (`services/mock_exam.py:128-129`; el aviso está en `certification.py:78-81`).
  - `/exams/mock/start` no comprueba la disponibilidad (`endpoints/exams.py:59-69`).
- `FREE_DAILY_QUOTA_ENABLED = False` (`config.py:332`): cupo Free apagado (`services/content_quota.py:46`).
- `DKT_AB_RATIO = 0.0` (`config.py:411`); DKT retirado de la selección (`services/quiz.py:482-484`).
- Funciones del motor de colocación sin llamadas en `backend/app`: `select_next_item` (`engine/placement.py:105`), `should_stop` (`:180`), `can_skip_module` (`:188`). Los `min_questions`, `max_questions` y `se_threshold` (`:58-60`) tampoco se usan en el flujo. El servicio usa `_next_item` (`services/placement.py:147-165`) y `_is_strong` (`:288-289`, `:483`).
- Docstring desfasado: `engine/placement.py:7-8` habla de «70 % … pool de 300+»; el código usa `skip_min_questions = 8` (`:70`).
- **Estado histórico superado por la oleada #489:** los parámetros por skill ahora se persisten en `skill_bkt_params`, `load_registry()` los instala en `BKTModel.set_params()` y `ensure_params()` carga/deriva al primer uso. Los snapshots nuevos congelan parámetros efectivos, provenance y guess override. La calibración de `p_l0/p_t` tiene collector, ajuste holdout, validación de provenance y promoción explícita; sigue sin existir prueba de calibración productiva con suficiente muestra real auditada.
- La colocación no actualiza BKT por respuesta, solo siembra al terminar (`services/placement.py:404-412`, `:429-439`). No filtra `Track.is_active` (`:83-101`), a diferencia de la práctica (`quiz.py:530`).

## NO VERIFICADO

- `lesson_gate.practice_unlocked_skill_ids` (`services/lesson_gate.py:65`) y `_passed_test_out_module_ids`: no leídos; solo su uso en `quiz.py:317`, `:355`, `:422` y `lesson_gate.py:83-85`.
- `content_quota` más allá de `applies_to` (`:46-60`) y `new_questions_left` / `enforce_new_questions` (`:97-107`).
- `learning_rewards.award_learning_credits`, `apply_quiz_event` (gamificación), `CreditsService.spend_fifo/grant_credits`, `widget_checkers.check`.
- Flujo completo del webhook de Paddle (solo `grant_paddle` y `revoke_purchase_by_external_ref`).
- `app/schemas/*` (los campos de respuesta se tomaron de los constructores en servicios y endpoints).
- Migraciones Alembic: los nombres de tabla se tomaron de `__tablename__`.
- `domain_mastery.compute_domain_mastery` (`:56-61`): solo la firma y la lógica de `is_domain_ready`.
- `app/ml/simulator.py` y `app/ml/offline_eval.py`: solo cómo llaman a `evidence_band` y `predict_correct`.
- Contenido de `evidenceBand.cases.json` y de todos los tests.
- Frontend: `QuizScreen.tsx` salvo las líneas citadas; `PlacementScreen.tsx` salvo `:41`, `:63`, `:270-277`; `TrackExamScreen`, `MockExamScreen`, `CertificateScreen`; `frontend/src/services/api.ts` solo en las rutas citadas.
- No se leyó el contenido de `content/` (bancos, `tracks.json`); la forma de `/content` se tomó de `endpoints/content.py` y de `schemas/content.py`.


## Estado de las pruebas del motor

Existen pruebas unitarias del motor y de integración del flujo (rutas listadas en la sección 6 del informe de arriba). En esta misión **no se ejecutó** la suite entera de `master`; las cifras que cito (2958–2963 backend, 2131–2135 vitest) son de **ramas** de esta sesión y se recogen en [`WHETZY_TESTING_AND_QUALITY.md`](WHETZY_TESTING_AND_QUALITY.md).

---

## Addendum 2026-11-29 — Cognitive Engine (propuesta, no implementación)

La arquitectura objetivo Whetzy Cognitive Engine se especifica en docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md. El motor actual sigue siendo el baseline: BKT por skill, FSRS-6 por skill, Elo por alumno/ítem, IRT/EAP y Thompson Sampling en placement, calibración IRT JMLE offline.

La primera inspección confirma que el estado de usuario no es todavía multidimensional: UserSkillState persiste p_known, Elo, FSRS y contadores; Response conserva snapshots y señales de respuesta. No se acreditan todavía eventos normalizados suficientes de asistencia, tutor, autonomía y transferencia. C0 continúa en curso; no se han cambiado fórmulas ni datos.

### Precisión adicional C0 — calibración (2026-11-29)

La evaluación BKT de offline_eval usa actualmente BKTModel() con defaults, sin cargar los parámetros SkillBKTParams por skill ni el guessing efectivo del ítem que usa el quiz. Por eso las métricas BKT de Academic Intelligence no deben tratarse como reproducción exacta del predictor productivo hasta añadir snapshots de predicción/parametrización y tests de equivalencia.

Placement es un CAT con probabilidad 3PL/EAP y Thompson/Fisher, pero la dificultad se deriva de Elo y la calibración JMLE disponible es offline; no hay evidencia de parámetros JMLE persistidos y activos en producción. Véase docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md §19.

### Límite de evidencia de autonomía — 2026-11-29

El evento Response no registra ayuda/pistas ni un enlace con una explicación del tutor. El endpoint tutor recibe question_id, mode e historial, pero no session_id/response_id. Por tanto, el sistema actual no puede afirmar que una respuesta fue autónoma solo porque fue correcta o porque no aparece un uso del tutor asociado. Este límite queda recogido en WCE §22.



## Product-wide capability boundary — 2026-11-29

The learning engine is one part of the product scope. See `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` for the fifteen cross-cutting domains. For this academic subsystem, the relevant domains are D01 Cognitive Digital Twin, D02 Curriculum Intelligence, D04 Scenario Engine, D05 Competency Passport, D06 Learning Science and D08 Career Intelligence. These consume academic evidence but must not be collapsed into one score or treated as implemented by the presence of BKT/FSRS/Elo/IRT. Preserve uncertainty, provenance, autonomy context and explicit validation gates.


## Addendum técnico BKT — predicción por ítem — 2026-11-29

En la rama de transformación, `BKTModel.predict_correct` acepta ahora un `p_guess` opcional con validación equivalente a `update`; `offline_eval.bkt_prediction` acepta parámetros de skill y guessing explícitos. Esto permite predicciones coherentes con el tipo de ítem cuando se dispone de snapshots. El evaluador histórico de DB sigue siendo aproximado porque las respuestas antiguas no conservan parámetros/versiones ni guessing efectivo. Tests añadidos, aún no ejecutados por falta de CI con steps reales.

## C0 — prerequisites for immutable served-question snapshots (2026-11-29)

The next implementation step is deliberately gated by three persistence findings:

1. **Historical finding — superseded by the delivery-snapshot implementation.** At the time of this audit, StudySession stored only current_question_id/current_selection and submit_answer() graded from the live Question row. The branch now freezes a delivery snapshot and grades from that frozen payload; the regression edits content after delivery and verifies the original grader remains authoritative. Tests are written but not executed.
2. **Response history is coupled to the live content row.** Response.question_id is non-null. The session-delivery migration changes its FK from ON DELETE CASCADE to ON DELETE RESTRICT: a physical Question deletion now fails while a Response exists. The loader's logical retirement remains the supported content-removal path; account purge explicitly deletes Responses before sessions.
3. **Alembic graph — source audit complete, runtime/deployed state pending.** The branch contains 89 migration files. A source-level audit of revision/down_revision metadata found one linear chain ending at 20261130_bkt_parameter_provenance. A static AST graph test now rejects duplicate revisions, missing parents, cycles and multiple heads, and a ScriptDirectory test asserts this revision is Alembic's current head. Neither test has run because Actions has no runner; the deployed database's alembic_version and PostgreSQL upgrade/downgrade remain unverified.

### Required design before schema changes

- Freeze a canonical delivery payload at the exact moment the API selects and returns a question. It must include learner-facing content, grader inputs, model inputs, skill/track identity, delivery eligibility/pool, source revision/hash, and engine/config versions needed by the relevant path.
- Store the pending delivery snapshot on the session (or a normalized delivery table) and copy the exact snapshot into the Response event when accepted. A submit-time snapshot is not evidence of what was served and must be marked legacy/unverifiable.
- Grade from the frozen payload, not from mutable answer keys or widget targets. Keep learned item state (Elo rating/update count) separate from frozen authored parameters; never write stale snapshot values back to the Question ORM row.
- Placement additionally needs effective IRT a/b/c values and CAT/EAP configuration/state required for replay, not merely the content snapshot.
- Idempotent retries must return the original response result from its immutable snapshot/event, without leaking another account's data.
- Export must include snapshot fields; account purge must remove them with the user's sessions/responses. The current generic table export serializes mapped columns and _purge_user() explicitly deletes responses before sessions, but both must be regression-tested after adding columns.
- Preserve legacy sessions with an explicit legacy_unverifiable state. Do not fabricate a delivery snapshot for an already-open session whose exact served revision was never stored.
- Change the Question→Response deletion relationship only after auditing all physical question-deletion paths and the deployed FK constraint. The present ORM ondelete=CASCADE makes a snapshot-only patch insufficient.

### Implementation status

**Current branch status (supersedes the historical audit-only statement):** delivery/question snapshots, snapshot-based grading, immutable BKT/Elo/FSRS transition capture, test-out and duel ledgers, export/purge coverage, and linked CAT+EAP replay have been implemented with migrations and regression tests. C0 is not release-verified: tests have not executed, PostgreSQL migration behavior is unverified, live candidate-pool exhaustiveness cannot be proven from a frozen pool, and legacy sessions without delivery snapshots remain explicitly unverifiable.
### Additional paths covered by the snapshot audit (2026-11-29)

- Mock exams are also mutable at scoring time: MockExamAttempt stores question IDs and blueprint timing, while score_attempt() reloads current Question and Skill rows to grade and group the report. A change to answer key, skill mapping, or domain during an active sitting can change its score.
- Quiz event_id retries are not fully immutable: the service checks session ownership, then reloads the current Question to rebuild correct_index, explanations, source, widget target and skill mastery. A retry can therefore differ from the original response presentation after an editorial update.
- Placement's delivery-ID guard is valuable but does not freeze the answer key or effective IRT parameters. Response.question_version is currently read at answer time, not copied from a delivery snapshot.

### Alembic chain clarification (2026-11-29)

The recent migrations form this observed chain: 20261128_shared_controls → 20261128_glossary_skill_id → 20261129_cert_price_numeric → 20261129_credit_ledger_lot_idx → 20261129_cert_purchase_revoked. These two recent branches are therefore connected, not independent tips. The complete graph across all 84 migration files and the deployed database's alembic_version have not yet been verified; do not infer a single head from this partial chain.
### Shared timed-exam persistence boundary (2026-11-29)

MockExamAttempt is shared by certification mocks, paid certifying attempts, track finals and module test-outs. It freezes question_ids, duration, expires_at and pass_pct, but not the selected question payload or the skill/domain mapping. Both `_serialise_mock_start()` and `_start_and_serialise()` reload current Question rows. `mock_exam.score_attempt()` reloads current Question and Skill/Domain rows; `track_exam.score_attempt()` reloads current Question and Skill rows. The test-out endpoint then reloads Question again to route mastery evidence through its current skill_id. Therefore a future snapshot implementation must cover all these paths together: delivery serialization, answer grading, domain/skill report, test-out evidence, and finished report persistence. Existing `attempt.report` protects the final report after submission, not the in-progress sitting.

## C0 — immutable snapshots for shared timed exams (2026-11-30)

### Implemented on the review branch

The shared MockExamAttempt boundary now has nullable JSON question_snapshots, created at attempt start by services/timed_exam_snapshots.py. The versioned snapshot contains, in draw order:

- The exact QuestionPublic payload returned to the learner.
- Private grader inputs (correct index/accepted answers, interactive target, explanations).
- Frozen evidence inputs (skill/domain mapping, expected time, item Elo prior/update count, discrimination, guessing, difficulty tier, content version and source).
- Frozen skill/domain labels and domain weights (including zero-draw domains), plus certification provider and blueprint version.

All four entry paths converge on this capture: certification mock and paid certifying exam through mock_exam.start_attempt(); track final and test-out through track_exam._persist_attempt(). The two start serializers now serve the saved public payload, not a second query of mutable Question rows.

Both scoring services use the frozen grader and taxonomy when the snapshot version is supported. Certification mock reports use frozen domain names/weights/provider context; track-final and test-out reports use frozen skill labels and skill IDs. Test-out evidence routes to the captured skill and passes captured item parameters into the engine through a detached proxy, so an old exam does not overwrite the live Question Elo state with stale values. The test-out evidence path no longer needs a surviving Question row once the snapshot exists.

### Legacy and API contract

An attempt without a supported snapshot is not silently backfilled. Its report is marked snapshot_status=legacy_unverifiable and evidence_eligible=false; old track test-outs do not generate new mastery evidence from reconstructed live rows. Report schema defaults preserve readability of already-persisted historical reports. New attempts report frozen_v1 and evidence_eligible=true. Legacy unverifiable certification/track-final attempts cannot mint certificates; legacy test-outs cannot create mastery evidence.

### Migration, export and deletion

Migration 20261130_exam_question_snapshots adds a nullable JSON column and extends the observed recent chain from 20261129_cert_purchase_revoked. Its downgrade refuses to discard any non-null snapshot. The full 84-file graph and deployed alembic_version are still not verified; this migration does not claim to resolve any unobserved historical head.

The generic mapped-column export includes the new field through the existing mock_exam_attempts table export. Account purge already deletes mock_exam_attempts; the snapshot is therefore removed with its owning attempt. Regression tests now assert that export includes the snapshot and account purge deletes the attempt (and therefore the snapshot); both are committed but not executed.

### Regression coverage and limits

Added integration tests that mutate a question's answer key and taxonomy after delivery, then assert that the original score and original skill/domain attribution are retained for track finals and certification mocks. A test-out regression asserts that mastery evidence still lands on the original delivered skill after reassignment. Export and account-purge regressions cover snapshot privacy lifecycle. Tests have been committed but not executed: the current Actions blocker has produced jobs with no runner and zero steps. No test pass is claimed.

C0 is partially implemented, not closed. Remaining work: schema migration upgrade/downgrade validation, full migration-head/deployed-state verification, and the separate Quiz/Placement snapshot and exact idempotent replay work. Physical Question deletion and the Response FK policy remain a distinct unresolved persistence risk.


## C0 — Quiz and Placement delivery/event snapshots (2026-11-30)

### Quiz

- StudySession.current_question_snapshot captures the exact pending item when quiz start selects it and every time the next question is selected.
- submit_answer() validates the pending snapshot version and ID, grades against its frozen correct index / accepted output / interactive target, and feeds the captured skill and model parameters to BKT/Elo/FSRS. The live Question row is only checked for existence and for a safe conditional Elo write; an editorially changed row is not overwritten by stale Elo.
- Response.question_snapshot stores the exact delivery event and question_version now comes from the delivered snapshot, not the current Question row.
- Response.result_snapshot stores the complete QuizAnswerResponse. An event_id retry returns this exact payload after checking owner and original session; legacy responses without it fail closed with 409 rather than rebuilding an answer from mutable content. Quiz and Placement answer paths lock the active StudySession row to serialize concurrent submissions.
- An already-open legacy quiz session with no pending snapshot fails closed with 409 and must be restarted. No submit-time snapshot is fabricated.

### Placement

- The same versioned item snapshot is stored on StudySession for the pending CAT item and copied onto Response when answered.
- Placement grading uses the delivered correct key. CAT state reconstruction replaces live historical item parameters with each response's frozen IRT difficulty, discrimination, guessing and skill ID. The served band/module identity is captured so selection accounting and module recommendations do not follow later editorial reassignment.
- Test-out/placement seed and strong-module lookup now use captured module/skill identity. Completed legacy results are labeled legacy_unverifiable and evidence_eligible=false; legacy open placement sessions cannot answer without a delivery snapshot.

### Response history retention

Migration 20261130_session_delivery_snapshots adds StudySession.current_question_snapshot, Response.question_snapshot and Response.result_snapshot, and changes the Response→Question FK to RESTRICT. This protects the event log against content deletion cascades. The loader already retires tracks rather than deleting them. Account purge still removes Response rows before StudySession rows, and export includes all new mapped columns. The export contract is now version 3.

Regression coverage now includes quiz grading after key/skill mutation, exact full-payload event_id replay, legacy session fail-closed, CAT grading/replay after key/skill mutation, physical question-delete rejection with response history, and export/purge of quiz/placement snapshots. These tests are committed but not executed because Actions jobs still have no runner/steps.

C0 remains partially implemented. SQLite migration upgrade/downgrade tests now cover both new revisions, including protected downgrade and FK RESTRICT behavior. Remaining work includes executing those tests, validating against PostgreSQL, complete migration graph/deployed alembic_version verification, exact replay tests for placement concurrency/retries, runner-backed end-to-end execution, and extending transition ledgers to non-Quiz evidence paths. The deterministic Quiz transition replay helper is now implemented and covered by tests that remain unexecuted. Legacy completed placement result reconstruction is still marked unverifiable rather than treated as calibration-grade evidence.


## C0 — immutable adaptive-engine transition snapshots (2026-11-30)

`Response.engine_transition_snapshot` now records the exact BKT, Elo and FSRS inputs/outputs for normal quiz answers. It is separate from `result_snapshot`, so the public API replay contract is unchanged. The versioned JSON captures the delivered skill and expected time, per-item BKT guess override, effective BKT skill parameters and pre/post mastery (including the pre-policy BKT result), Elo scale, pre-ratings, interaction counts, effective dynamic K values and expected probability, plus FSRS-6 weights, desired retention, maximum interval, base XP grade, effective scheduler grade, same-day cap flag and card pre/post state.

New practice Quiz responses persist the immutable transition in Response.engine_transition_snapshot. The two production non-Quiz writers are also covered: duel answers persist the transition in the corresponding Duel answer JSON, and approved test-outs persist a private per-question MockExamAttempt.engine_transition_ledger. Historical rows without snapshots remain NULL and unreplayable; they are not backfilled from mutable parameters.

The pure deterministic Quiz transition replay helper is now implemented and covered by tests, but tests remain unexecuted. Remaining gaps are non-Quiz evidence ledgers, a production-facing replay endpoint/job, historical placement replay, persisted BKT calibration provenance, and runner-backed validation.


A pure regression pair now verifies the previously missing edge case directly: a fast correct same-day review keeps `Response.grade=4` for XP while the effective FSRS grade is capped to 3; after the one-day boundary, the effective grade remains 4. These tests are written but not executed.

## C0 — deterministic replay of adaptive transitions (2026-11-30)

Added pure service `app.services.engine_transition_replay.replay_engine_transition(snapshot)`. It reconstructs BKT from the six frozen skill parameters and item-level guess override, applies the frozen evidence-source cap/floor, recomputes two-sided Elo using captured ratings, interaction counts, dynamic-K schedules, scale and rating bounds, and runs FSRS-6 from the complete captured card pre-state (stability, difficulty, due, last review, reps, lapses, elapsed/scheduled days, state) and the frozen 21 weights, retention and interval configuration.

The replay does not query Question, Skill, UserSkillState, the live BKT registry or current model defaults. It validates algorithm identifiers and nested snapshot shape; unsupported versions or missing inputs fail closed with `TransitionReplayError`. Its result is `verified` only if all component checks match; a modified result returns `mismatch` with individual checks. It independently derives the base FSRS grade from captured correctness, response time and expected time, and verifies the same-day cap rather than trusting the stored grade alone.

Regression tests now cover exact replay for normal practice, declared-unknown duel evidence, the same-day grade cap, the day-boundary behavior, tampered snapshot mismatch, unsupported versions and incomplete FSRS pre-state. Tests are written, not executed. This replay service is not yet exposed as an API endpoint or scheduled historical audit job. The production non-Quiz callers are now covered: duel answers persist the transition beside the answer in Duel JSON, and approved test-outs persist a private per-question ledger on MockExamAttempt. Export includes each user's own duel answers and the test-out ledger; account purge redacts only the deleted participant's duel answers while preserving the other player's data. Production validation and Actions runner availability remain blockers.


### Non-Quiz transition ledger — duel answers (2026-11-29)

Duel answers do not have a `Response` row (`responses.session_id` is required), so the immutable BKT/Elo/FSRS transition is now stored beside each answer in the persisted duel JSON event (`engine_transition_snapshot`). `apply_evidence()` accepts an optional transition output and passes it through the shared engine update function. The duel regression test checks idempotent retry, one-time evidence application, and deterministic replay of the persisted snapshot to `verified`.

The production non-Quiz caller inventory is now covered: duel answers and approved test-outs both persist replayable transitions, with export and account-purge handling. Placement CAT/IRT is a separate contract and now has linked full-sitting replay for CAT selection plus EAP posterior. It validates consistency with the frozen candidate pool, not exhaustiveness of the live eligibility query. Code/tests are committed but unexecuted; no runner-backed CI, PostgreSQL migration validation, merge, or deployment is claimed.


## Non-Quiz evidence ledger — test-outs

For an on-time passed test-out, `apply_exam_evidence()` now captures the same versioned BKT/Elo/FSRS transition snapshot as practice/duel. The submit endpoint persists one event per applied question under the private `MockExamAttempt.engine_transition_ledger` column; it does not fabricate `Response` rows or expose internal transitions in the learner-facing report. The integration regression reads the persisted report and requires every event to replay as `verified`. Failed/expired attempts do not update the engines and therefore emit no engine-transition events.

## Placement EAP replay

Placement deliveries now freeze the supported EAP replay version/configuration. Each persisted response has a stable ordinal (`placement:v1:step:NNN`) and `result_snapshot.placement_replay` records the frozen IRT item parameters, outcome, config, and posterior θ/SE. `engine/placement_replay.py` independently reconstructs the posterior sequence and reports verified/mismatch per check. Tests cover exact sequence replay, tampering, unsupported versions, and sequence gaps. Server reconstruction orders by the stable ordinal rather than potentially tied timestamps.

**Current replay scope:** CAT selection and EAP are now linked by `replay_placement_sitting()`. Each delivery freezes the band-filtered candidate pool, IRT parameters, nearest-band fallback, module counts, Fisher scores, selected item and deterministic SHA-256 seed/index for stratified steps. Full sitting replay checks the selected item against the answered item, administered history, module usage, frontier outcomes and preceding EAP ability. It proves consistency with the frozen pool, not that the live eligibility query was exhaustive. Tests are written but remain unexecuted while GitHub Actions has no runner.


The test-out engine ledger is stored in a dedicated private `MockExamAttempt.engine_transition_ledger` JSON column, not in the learner-facing score report. Migration `20261130_test_out_engine_ledger` follows `20261130_engine_transition_snapshots` and refuses downgrade while non-null evidence exists. Export and account-purge regression fixtures now cover non-empty ledgers; runtime and PostgreSQL migration execution remain required before promotion.


The shared engine snapshot now explicitly freezes `bkt.p_guess_override`, required to replay MCQ guessing likelihood exactly. This was discovered while wiring the test-out replay regression and corrected in the capture path. CI run `46252802340` on HEAD `0ba79373` had all four jobs at `runner_id=0` with empty steps; no tests ran.


## BKT parameter provenance and calibration boundary

`SkillBKTParams` now stores `parameter_version`, `provenance`, calibration sample size, calibration user count, and calibration timestamp. The `bkt-content-prior-v1` derivation records every active practice item ID and its format/options/discrimination inputs, derived guess/slip values, stable ordering, aggregate values, and formula constants. Migration `20261130_bkt_parameter_provenance` labels pre-existing rows `legacy_unverified` and deliberately does not fabricate sample counts or calibration timestamps.

A dry-run-first calibration pipeline is implemented. It fits only p_l0/p_t from contiguous, explicitly assistance-free practice sequences, uses a deterministic user-level holdout, requires minimum sample/user counts and measurable holdout log-likelihood improvement, and stores a SHA-256 sample digest plus calibration provenance. The normal answer path does not yet supply assistance context, so current practice events remain ineligible and no real skill has been promoted. Offline Brier/ECE/AUC evaluation remains separate from parameter fitting. Rows carrying `source=calibrated` without `bkt-calibrated-v1` plus provenance/sample/user/timestamp evidence are logged as legacy/unverified, while remaining loadable for compatibility. Do not describe them as verified calibration.


The current CI run `46253263996` on HEAD `c546afde` had all four jobs at `runner_id=0` with empty steps; no tests executed. The snapshot migration chain now continues through `20261130_test_out_engine_ledger` and `20261130_bkt_parameter_provenance`. Alembic graph, SQLite/PostgreSQL upgrade-downgrade, and production database version checks remain unexecuted.


## CAT selection replay and evidence lifecycle

Placement delivery snapshots now include placement.selection: the sorted frozen band-filtered candidate pool, each candidate's band/module and IRT parameters, the requested band, policy, module usage, Fisher scores, selected item, and (for the stratified phase) a cryptographically generated 128-bit seed plus selected index. sha256-rejection-v1 derives an unbiased deterministic index without depending on Python's global RNG or interpreter implementation. verify_cat_selection() validates the recorded decision against the frozen pool and seed.

This proves internal consistency with the recorded pool, not that the live eligibility query was exhaustive at delivery time. Regression tests cover stratified replay, seed/index tampering, and adaptive Fisher selection; they are written but not executed because GitHub Actions has no assigned runners. Test-out ledgers are included through the generic mock_exam_attempts export classification and removed when the owned attempt row is purged; export and deletion regression fixtures now carry non-empty ledger data.


Latest CI evidence on current HEAD cadf459: run 46259305144, attempt 2. All four jobs (backend/frontend/Android/E2E) ended with runner_id=0 and steps=[]; no runner was assigned and no code/tests ran. Do not register PASS.



## BKT calibration pipeline — 2026-11-29

- Added `app.services.engine.bkt_calibration`: fits only learner-level `p_l0` and `p_t`; keeps item/content-derived `p_g` and `p_s` fixed, including per-item guessing overrides frozen on each event.
- Uses contiguous practice-only Response transition snapshots that begin at attempt zero, have no gaps, preserve the prior-state chain, and keep the same historical `p_l0/p_t` regime. Users are split deterministically into train/holdout by a SHA-256 user-key bucket; responses from one user never cross the split.
- Requires at least 200 observations, 30 users, 25 train users and 5 holdout users. Promotion requires at least 0.005 nats/response holdout log-likelihood improvement and an interior solution. A deterministic coarse/refinement grid search fits parameters.
- Added `scripts/calibrate_bkt_params.py`; dry-run is default. `--promote` is explicit and writes only when all gates pass. Existing calibrated rows are not overwritten.
- Calibration provenance stores sample/user counts, sequence counts, train/holdout counts, baseline/fitted values, holdout metrics, timestamp and a SHA-256 digest of the exact selected event sample. No user IDs or raw answers are copied into provenance.
- BKT registry now carries parameter version/source/status/provenance digest; every new engine transition snapshot freezes that metadata alongside the numeric parameters.
- Important limitation: Response currently does not fully snapshot tutor/hint/solution assistance. The pipeline uses only source=practice and contiguous snapshots, but this is not proof that answers were unassisted. Do not promote production parameters until the assistance-eligibility contract is instrumented and independently reviewed.
- Synthetic unit tests cover forward likelihood, user-level split, recovery of known parameters, holdout improvement and insufficient-data rejection. Tests are written, not executed; Actions still has no assigned runners.



### Calibration eligibility hard gate — 2026-11-29

A practice transition is calibration-eligible only when the server explicitly records all three assistance facts as false: `hints_used`, `tutor_used`, and `solution_seen`. Missing assistance context is recorded as `not_captured` and is ineligible. The current standard answer path does not yet supply those facts, so existing and newly captured default-path events are excluded from calibration until the assistance instrumentation is connected. The CLI's `--promote` cannot turn unverified/assisted events into eligible samples. This is intentional fail-closed behavior, not a calibration success claim.



**Operational commands:** refresh content priors with `cd backend && python ../scripts/refresh_bkt_params.py --dry-run`; evaluate calibration with `cd backend && python ../scripts/calibrate_bkt_params.py --skill-id <skill-id>`. Both are read-only by default. Calibration `--promote` is permitted only after the service's minimum-sample, user-holdout, provenance and explicit assistance-free gates pass. Current normal answer events lack assistance telemetry and are therefore ineligible; no real calibration is claimed.


## Cross-path evidence and privacy reconciliation — 2026-11-29

The production writers that do not create a Response row are now explicitly covered: duel answers persist engine_transition_snapshot in the appropriate participant answer array; approved test-outs persist engine_transition_ledger in MockExamAttempt. The data export includes only the requesting learner's own duel answers and includes the private test-out ledger. Account deletion retains the shared duel for the other learner but clears the deleted learner's answer array, completion timestamp and winner reference; it preserves the opponent's answers and transition snapshots. Regression tests cover persistence, export and both participant deletion roles.

Calibration is fail-closed. A practice event is eligible only when server-owned assistance_context explicitly records hints_used=false, tutor_used=false and solution_seen=false, and the frozen BKT parameter metadata is versioned with a valid provenance digest. The standard answer endpoint currently supplies no assistance context, so those events are excluded. Do not promote production parameters until the assistance telemetry is wired from server-side records.

Static source audit found 89 Alembic revisions forming one chain ending at 20261130_bkt_parameter_provenance. Automated AST graph and Alembic ScriptDirectory-head assertions were added. They have not run; PostgreSQL migration execution and deployed alembic_version remain unverified.


**Replay ejecutable desde datos persistidos:** `app.services.placement_audit.replay_placement_session(db, session_id)` y CLI `cd backend && python ../scripts/replay_placement_session.py --session-id <UUID>`. Verifica respuestas, snapshots, ordinals, CAT, EAP, conteos de módulo y selección pendiente. `verified` significa sesión cerrada; `partial_verified` significa que el prefijo respondido y la pregunta pendiente se validaron; `unreplayable` identifica snapshots legacy ausentes. No realiza escrituras ni reparación automática.


### Límites de integridad de la evidencia

El replay prueba reproducibilidad y consistencia interna respecto a los snapshots almacenados. No constituye por sí solo un sello criptográfico de no repudio: los snapshots y sus hashes residen en la misma base de datos y un actor con permisos de escritura sobre ella podría modificar ambos. Tampoco demuestra que la consulta viva incluyera todos los candidatos CAT elegibles. No afirmar «tamper-proof», «firmado» o «non-repudiable» hasta incorporar firma/HMAC con gestión y rotación de claves fuera de la base de datos, controles de acceso y verificación independiente.


## Addendum de estado actual — 2026-11-29 (PR #489, no desplegado)

Este addendum supersede los apartados históricos que describen `set_params` sin uso o la ausencia de snapshots/provenance BKT:

- **BKT por skill:** `skill_bkt_params` persiste priors derivados de contenido y calibraciones. El registro del motor se carga al arranque y se asegura on-demand. Los parámetros no verificados conservan valores legacy para compatibilidad, pero se excluyen del collector.
- **Calibración:** `scripts/calibrate_bkt_params.py` es dry-run por defecto. El servicio ajusta únicamente `p_l0` y `p_t`, conserva `p_g/p_s` y parámetros de «no lo sé», separa usuarios por hash determinista y exige ≥200 respuestas, ≥30 usuarios, ≥25 train, ≥5 holdout y ≥0,005 nats/respuesta de mejora holdout. La promoción requiere `--promote` y se niega a reemplazar una calibración existente.
- **Asistencia:** sesiones nuevas study/review fijan `assistance_audit_version=1`. El endpoint tutor registra `LearningAssistanceEvent` solo tras una respuesta real no degradada. `submit_answer()` consulta eventos server-owned hasta `answer_received_at` y congela `hints_used/tutor_used/solution_seen`. Solo el contexto completo con las tres banderas `false` es elegible; ninguna bandera se acepta del cliente. `learning_assistance_events` está en exportación RGPD y purga.
- **Integridad de calibración:** el collector ahora recalcula cada transición BKT desde `p_known_before`, outcome, `p_guess_override`, `p_s` y `p_t`; observaciones con posterior incoherente se excluyen. El loader rechaza mejoras no finitas/booleanas y conteos de muestra/holdout incongruentes.
- **Placement CAT/EAP:** el replay combinado exige que selección CAT y posterior EAP usen la misma identidad, configuración y parámetros IRT congelados (dificultad, discriminación, guessing y skill mapping). Esto valida consistencia con el pool almacenado, no exhaustividad del pool vivo ni resistencia a modificación privilegiada de la base.
- **Validación:** cambios y regresiones están incorporados en la rama; CI Actions sigue bloqueado por jobs sin runner. No afirmar que pytest/mypy/Ruff, Alembic o PostgreSQL se hayan ejecutado hasta tener logs del SHA exacto. No se ha aplicado migración ni se ha promovido calibración productiva.


### Revisión de procedencia BKT y replay Placement — 2026-11-29

Las sesiones sin `assistance_audit_version=1` no aportan muestra de calibración. El collector recalcula cada actualización desde el snapshot completo; la registry revalida conteos no booleanos, partición por usuario, muestra y holdout, aritmética exacta de mejora por respuesta y rangos admitidos de `p_l0/p_t`. La promotion locka la Skill para serializar el caso inicial sin fila de parámetros. Todo sigue dry-run-first; todavía no hay evidencia de calibración productiva aprobada.

El replay Placement enlaza CAT y EAP: el ítem del posterior debe coincidir en configuración y parámetros IRT con el candidato seleccionado. La prueba es de consistencia frente a snapshots persistidos, no una prueba de completitud del pool vivo ni de resistencia a un administrador de base de datos.
