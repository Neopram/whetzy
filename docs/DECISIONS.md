# Whetzy — Architecture Decision Log

## ADR-1 — Monolith, not microservices (2026-09-07)

**Decision:** FastAPI monolith with internal service boundaries (`content`, `engine`, `gamification`).

**Reason:** Single-person team, low traffic in early stage, microservices complexity not justified.

**Alternatives discarded:** Kubernetes + separate services (too much operational overhead).

---

## ADR-2 — Groq + qwen3.8-27b for AI tutor (2026-09-07)

**Decision:** Groq inference API with `qwen/qwen3.8-27b`.

**Reason:** Free tier, low latency (<500ms), no GPU cost. Quality sufficient for explanation use case.

**Alternatives discarded:** OpenAI (cost), llama-3.3-70b (not available on Groq free tier).

---

## ADR-3 — Alembic with auto-stamp in start.sh (2026-09-08)

> **Sustituida:** el arranque ya no hace `alembic stamp head`; solo `alembic upgrade head` (`backend/scripts/boot_tasks.sh`). Nota añadida el 2026-10-22 por ADR-69 #13 (H.58).

**Decision:** `start.sh` runs `alembic stamp head && alembic upgrade head` at startup.

**Reason:** Pre-existing production DB had no `alembic_version` row. Stamp avoids "target database is not up to date" on first deploy.

**Alternatives discarded:** Recreate DB from scratch (loses production users).

---

## ADR-4 — DKT with torch optional + EWA fallback (2026-09-08)

**Decision:** PyTorch LSTM for DKT only instantiated when `torch` is importable; falls back to exponential weighted average.

**Reason:** Railway free tier may OOM on PyTorch imports. EWA gives reasonable predictions without a model.

**Alternatives discarded:** Torch required (risky OOM in production).

---

## ADR-5 — Ledger-based orchestration (2026-09-08)

**Decision:** Autonomous sessions driven by `docs/AUTONOMOUS_STATE.md` ledger. Each session reads the ledger, picks the lowest-priority TODO without blocking deps, executes, marks DONE with evidence, commits, repeats. Sessions self-schedule via `mcp__scheduled-tasks__create_scheduled_task`.

**Reason:** A monolithic prompt degrades attention. State must live outside context. Each session makes its own scheduling decision, so the chain breaks cleanly when the backlog is exhausted.

**Alternatives discarded:** Cron without ledger check (burns budget), single giant prompt.

---

## ADR-6 — Parallel workers over shared files (2026-09-08)

**Decision:** Parallel worker agents operate on disjoint file sets (defined in G1–G7 groups in the ledger). No git worktrees needed.

**Reason:** Worktrees add merge cost. Disjoint file sets guarantee no conflicts.

**Alternatives discarded:** Always using worktrees (merge overhead per task).

---

## ADR-7 — Recurring cron task for session continuity (2026-09-08)

**Decision:** Autonomous loop runs as a cron task (originally `23 */6 * * *`; changed to `23 */4 * * *` by H.21 2026-09-18) instead of a one-shot. Pre-flight checks ledger; exits quickly if backlog is exhausted.

**Reason:** A one-shot chain dies permanently if a context-limit cut arrives before the next session is scheduled. Cron retries automatically.

**Alternatives discarded:** One-shot chain (fragile), no automation (requires manual session starts).

---

## ADR-8 — Raw token never stored; SHA-256 hash only (2026-09-08)

**Decision:** `PasswordResetToken` and `EmailVerificationToken` store only `sha256(raw_token)`. The raw token travels only in the email link.

**Reason:** If the token table is exfiltrated, tokens cannot be used without having received the email.

**Alternatives discarded:** Storing raw tokens (standard anti-pattern), bcrypt for tokens (overkill — token entropy already high, SHA-256 is sufficient for single-use secrets).

## ADR-9 — Executable practice is measured per track, and some tracks are exempt (2026-09-15)

**Context:** Red line 9 says a capability nobody has used is not an advantage,
and the competitive scorecard leans on the share of questions a learner actually
*runs* rather than picks an option for. That share is currently **6,6 %** across
the bank, and it fell from 15,57 % to 7,33 % between two sessions with nobody
deciding it should — it simply diluted as multiple-choice questions were added
to new tracks. Nothing measured it, so nothing noticed.

The obvious fix — "every track reaches 15 %" — is worse than the problem. You
cannot execute "should this be a microservice", a `docker build`, a CI pipeline
or an AWS console decision inside a Pyodide worker. Forcing the ratio there
produces fake exercises: a `fill_blank_exec` whose "execution" is a string
comparison. That inflates the very metric the scorecard reads, which is red
line 1 dressed up as progress.

**Decision:** `scripts/check_question_bank.py` reports the executable share
**per track**, against a 15 % target, with two carve-outs and a ratchet:

1. **Exempt tracks** (`EXEC_EXEMPT_TRACKS`): track05 (architecture), track08,
   track10 and track11 (AWS). Their format of practice is scenario + decision
   (`multiple_choice` with context). They are removed from the denominator
   rather than counted as failures.
2. **Exempt modules** (`EXEC_EXEMPT_MODULES`) inside tracks that do chase the
   bar: `mod0401` (Git), `mod0406` (Docker), `mod0407` (CI/CD). With these out,
   track04's honest number is **7,6 %** (21/276) rather than 5,1 % (24/474) —
   the exemption makes the figure *harder* to hit, not easier, because the
   denominator loses the modules that were never going to contribute.
3. **A ratchet** (`EXEC_FLOOR`), the same idiom as `MIN_LESSONS`: today's
   measured number per track, which may only ever rise. Falling below it is a
   hard failure; being below the 15 % target is a WARN, because closing it is
   authoring work and a tool that blocks on work-in-progress just teaches people
   to silence it.

**track09 (PCEP) is deliberately not exempt** despite sitting at 0 %. It is a
*Python* certification, Python runs in the browser, and it is the wedge of lane 1
(decision #25). Its zero is a real gap, and exempting it would have hidden the
most commercially important hole in the bank behind a reasonable-looking rule.

**Reason:** A bar that every track is forced to clear stops measuring anything
the moment one track cannot honestly clear it. Naming the exemptions, with the
reason next to each, keeps the remaining number meaningful — and keeps the
scorecard from being quietly inflated by exercises that only pretend to run.

**Alternatives discarded:** One global ratio (hides which track is empty, and
was how the eight-point fall went unnoticed); a hard failure at 15 % (turns the
build red for authoring not yet done); exempting every non-Python track (would
have swallowed track09, the one that matters most commercially); counting
`code_output` as executable (the learner predicts output, they do not run it —
counting it would have reported ~22 % today by redefining the word).

---

## ADR-10 — JavaScript runtime via Blob-URL Web Worker, not eval or iframe (2026-09-18)

**Decision:** `useRuntime('js')` in `frontend/src/hooks/useRuntime.ts` uses a
Blob-URL Web Worker with `new Function('console', code)(fakeConsole)` inside the
worker. The worker is terminated after `timeoutMs` (default 5 000 ms).

**Reason:** Three constraints ruled out the alternatives in order:

1. `eval()` on the main thread: blocked by the app's `Content-Security-Policy`
   (`script-src 'self'`), and would block the UI while running.
2. `<iframe sandbox>`: would require a relaxed CSP (`sandbox allow-scripts`),
   adds a second document lifecycle, and DOM APIs would be reachable — the goal
   is a headless execution environment, not a browser.
3. An origin-isolated Worker loaded from a file (e.g. `/worker.js`): requires
   a separate build artifact, complicates the Vite setup, and is unnecessary
   when `URL.createObjectURL` with `{type: 'application/javascript'}` achieves
   the same isolation from a string literal in the component.

A Blob-URL Worker runs off the main thread and cannot access the DOM. That
isolation is useful for responsiveness, but it is **not equivalent to a network-
restricted security boundary**: a Blob Worker inherits relevant CSP from its
creator and can use Worker networking APIs unless a restrictive policy blocks
them. The original implementation is retained here as the historical choice;
the security limits are clarified by the 2026-11-30 amendment below.

**`new Function` instead of raw `eval`:** `new Function('console', code)(c)`
scopes `console` as a parameter, preventing the worker's native `console` from
printing to DevTools (where it would be invisible to the question runner) and
allowing captured logs to be returned to the runner.

**Amendment — 2026-11-30, PR #489:** replace the Blob Worker with a same-origin
dedicated `/js-worker.js` asset. Its response CSP permits `unsafe-eval` only
for running the exercise, sets `connect-src 'none'`, disables imported script
sources and child workers, and sends results over a transferred `MessagePort`
rather than trusting learner-controlled `self.postMessage`. The app's other
workers receive their own narrower policies: SQL may fetch only same-origin
self-hosted WASM assets; Pyodide may load its same-origin JS/WASM runtime but
cannot connect to the API origin or spawn child workers. Vite dev/preview mirrors
the production header rules, and browser E2E exercises these restrictions.

CSP is defense in depth, not a VM or proof against every browser/runtime attack.
Python/SQL/JS work remains client-side practice and is not server-authoritative
unless a server verifier explicitly accepts it. Never place secrets or trusted
application data in an exercise Worker.

**Alternatives discarded:** `eval` on main thread (CSP + blocks UI); `<iframe
sandbox>` (CSP relaxation needed, DOM reachable); server-side execution (latency,
stateful server, no offline); Pyodide for JS (800 KB overhead for a language the
browser already runs natively).

---

## ADR-11 — Contenido solo desde fuentes gratuitas y legales (2026-09-18)

**Decisión:** ninguna pregunta, lección, término de glosario, bootcamp o proyecto se
escribe a partir de un libro de pago ni de un PDF obtenido fuera de su canal legal.
Las fuentes se clasifican en tres marcas, y solo la primera admite reutilizar texto:

1. **[reusar]** — MIT / Apache-2 / BSD / CC BY / CC0 / PSF / dominio público
   (NIST, RFC, docs de gobierno de EE. UU.). Puede entrar en la app con atribución.
2. **[H.LIC]** — CC BY-SA. Solo si el dueño acepta que lo derivado herede la licencia.
3. **(cita)** — gratis online pero CC BY-NC-* o propietario (AWS, Azure, GCP,
   CompTIA, ISC2, Cisco, MDN). Se lee, se aprende, se escribe original en ES y EN,
   se enlaza. Nunca se pega.

Inventario por área y track en `docs/CATALOGO_MAESTRO.md` §2.1.

**Razón:** decisión del dueño el 2026-09-18 tras el análisis de Educative y de la
lista de libros por track. Comprar un libro no da derecho a copiarlo, y «parafrasear»
texto protegido párrafo a párrafo es obra derivada. Con lo que ya es libre hay
material completo para los 27 tracks — incluidos libros enteros CC BY para los tres
tracks de 18.4 (Erickson, Peterson/Davie) — así que la restricción no encarece nada:
la autoría de Whetzy siempre fue original y citada (regla 5 del orquestador).

**Alternativas descartadas:** comprar manuales (coste, sin derecho de reutilización,
y el parafraseo sigue siendo derivado); PDFs pirateados (ilegal — no entran ni como
cita); depender de CC BY-SA sin decisión (hereda licencia sobre contenido propio).

---

## ADR-12 — Herramientas externas de autoría fuera de la app; `notebooklm-mcp` no se adopta (2026-09-18)

**Decisión:** las herramientas evaluadas el 2026-09-18 se usan, si se usan, como
utilidades de autoría en el PC del dueño y jamás entran en el bundle ni en el backend:

| Herramienta | Uso |
|---|---|
| `hainrixz/claude-webkit` (MIT) | referencia de skills de diseño/SEO para la landing (19.8); no se adopta Next.js ni Vercel |
| `AgriciDaniel/banana-claude` (MIT, Gemini de pago) | iconos y assets de tiendas (19.9); nunca diagramas técnicos |
| `Hainrixz/editor-pro-max` (MIT; Remotion gratis ≤ 3 personas) | post-producción del vídeo Manim (19.10) |
| Maia (Matillion) | no aplica: Whetzy no tiene pipelines de datos |
| `PleasePrompto/notebooklm-mcp` | **no se instala** |

**Razón:** línea roja 5 (sin terceros en prod) y mantenimiento. `notebooklm-mcp`
está **archivado desde septiembre de 2026**, no usa API (NotebookLM no tiene) sino
un Chrome con Patchright — evasión de detección de bots — que rasca la interfaz de
Google; es zona gris de sus términos, pone en riesgo la cuenta que se use, no crea
cuadernos ni sube PDFs por herramienta, y el siguiente cambio de interfaz lo rompe
para siempre. Lo único que aportaba —grounding con cita sobre un corpus cerrado— ya lo
da el BM25 propio de `services/ai/rag.py` apuntado a las fuentes libres (19.7).

**Alternativas descartadas:** depender del scraper archivado; usar la cuenta de Google
del dueño en un scraper; adoptar Next.js/Vercel por la landing (dos stacks para una
página).

---

## ADR-13 — Social login antes de tiendas; Sign in with Apple obligatorio en cuanto exista otro OAuth (2026-09-18)

**Decisión:** Whetzy deja de ser email-only. Orden de implantación: **19.1** GitHub +
Google en web por redirección OAuth 2.0 (sin SDK de terceros en el bundle) → **19.2**
Sign in with Apple (bloqueado por H.2: Services ID + clave `.p8`) → **19.3** Google
Sign-In nativo en Android + Google Play Billing vía RevenueCat. **Ninguna submission a
App Store sin 19.1 + 19.2 + 7.6.** Una cuenta existente con el mismo email verificado
se vincula, nunca se duplica; los tokens emitidos son los mismos que en `/auth/login`.

**Razón:** App Store Review Guideline 4.8 exige ofrecer Sign in with Apple si la app
ofrece cualquier otro login de terceros; el checklist de Apple decía «no aplica» solo
porque no había ninguno. Educative ofrece Google / GitHub / Apple / LinkedIn y en 2026
el registro por email es la fricción máxima; GitHub es lo que un desarrollador espera.

**Alternativas descartadas:** seguir email-only (conversión); OAuth de Google/GitHub
sin Apple (rechazo garantizado en revisión); SDK de proveedor en el bundle (línea
roja 5: redirección pura).

---

## ADR-14 — Modelos y tokens: sin Opus ni Fable en sesiones autónomas; Haiku por defecto (ACEPTADA 2026-09-18)

> **Enmendada por ADR-50 el 2026-09-26 y por ADR-52 el 2026-09-27:** en sesiones arrancadas por el dueño, hilo **Sonnet 5**, autoría masiva Haiku 4.5 y revisor Sonnet 5 (ADR-52); Fable y Opus 4.x prohibidos. Las sesiones programadas siguen con esta ADR (workers Haiku 4.5).

**Decisión:** El hilo principal autónomo corre en Sonnet 4.6 (`settings.json`, sin
cambios). Los workers son **Haiku 4.5 por defecto**; Sonnet solo cuando la tarea
**escribe** en la lista de ficheros de riesgo de `PROTOCOLO_VERIFICACION.md` §2.
**Opus y Fable quedan prohibidos** en sesiones programadas: si una tarea parece
necesitarlos, es `HUMAN-BLOCKED`. Dieta de contexto obligatoria: el ledger se lee por
secciones, `STATUS.md` y `archive/` no se leen, un worker recibe rutas y criterio.

**Razón:** El dueño tiene cupo semanal y presupuesto incierto más allá del
2026-10-06. Opus/Fable consumen 5-15× más cupo por token que Haiku; el ledger no
contiene ninguna tarea de arquitectura irreversible que los justifique; y una
sesión que lee 293 KB de ledger gasta más en leer que en trabajar.

**Alternativas descartadas:** Haiku también como orquestador (las decisiones de qué
commitear y qué cerrar necesitan juicio; el precedente de sesiones que cerraron
tareas sin evidencia es el argumento); mantener Opus ≤ 2/sesión (nadie lo ha
necesitado en 19 series).

## ADR-15 — Coste cero hasta 5.000 usuarios (ACEPTADA 2026-09-18)

**Decisión:** Ningún gasto nuevo —suscripción, add-on, cuenta de desarrollador,
servicio— sin pasar por `HUMAN-BLOCKED` con el coste en € y la evidencia de que no
existe alternativa gratuita. Lista blanca de servicios gratuitos: Railway (plan
actual), Cloudflare Pages/WAF/rate-rules (free), Groq (free tier), proveedor de email
en free tier, Sentry free, Dependabot, gitleaks, semgrep/bandit OSS, Instatus/Cloudflare
status free, UptimeRobot free. Todo lo «preparado para 1 M» se construye como
abstracción con backend gratuito hoy (memoria/DB) y backend de pago detrás de una
variable de entorno (Redis, réplicas, CDN de pago).

**Razón:** El dueño no tiene liquidez ahora; el valor acumulado es el trabajo. Un
producto que necesita 5.000 usuarios para pagarse no puede costar antes de tenerlos.

**Alternativas descartadas:** «Preparar para 1 M» comprando infraestructura ahora;
posponer toda la preparación (las abstracciones cuestan casi nada y evitan reescribir).

## ADR-16 — Rail de pagos y entidad: decidir con datos, no con prisa (ACEPTADA 2026-09-18)

> **Enmendada por ADR-47 el 2026-09-24:** la premisa griega queda suspendida; valor por defecto Merchant of Record + IAP tras `PaymentProvider`; entidad y jurisdicción sin decidir (H.29).

**Decisión:** Antes de activar cobros se ejecutan 21.1 (entidad/fiscalidad) y 21.2
(rail de pagos). Opciones sobre la mesa: (a) Stripe como particular en Grecia (H.4),
(b) *Merchant of Record* (Paddle / Lemon Squeezy: ellos liquidan IVA UE/OSS, sales tax
EE. UU. y facturan; pagan al particular), (c) solo IAP de tiendas (Apple/Google son
MoR, 15-30 %). **Revolut personal**: solo para recibir pagos de prueba; sus
condiciones prohíben uso comercial continuado, así que la investigación debe decir
cuándo y con qué coste se pasa a Revolut Business (plan €0) o a cuenta de empresa.
Entidad: se mantiene la decisión previa (autónomo griego → IKE a €2 K MRR) **hasta que
21.1 demuestre con fuentes oficiales fechadas** que otra vía (e-Residency, LLC) es
legal para un residente fiscal en Grecia y más barata en total.

**Razón:** Hoy no hay ingresos ni empresa; el error caro es cobrar sin IVA/OSS
correcto o usar una cuenta personal contra sus términos. Un MoR elimina casi todo
ese riesgo a cambio de ~5 % y no requiere sociedad.

**Alternativas descartadas:** Activar Stripe live sin investigación; constituir
sociedad ahora (coste fijo sin ingresos).

## ADR-17 — Español e inglés son dos segmentos, un producto (ACEPTADA 2026-09-18)

**Decisión:** Un usuario ve **un solo idioma** en toda su experiencia: UI, contenido,
tutor, emails, push, PDF, páginas legales, tienda y landing. Nunca hay fallback
silencioso al otro idioma: si una pieza no existe en el idioma del usuario, se oculta
y se registra como deuda, no se muestra en el otro. Landing/SEO/pricing/soporte se
diseñan por segmento (`/es`, `/en`, monedas y comunidades distintas). La paridad de
contenido sigue siendo obligatoria (línea roja 3); la **experiencia** no se mezcla.

**Razón:** Orden del dueño («sin combinar idiomas, son dos segmentos separados»). El
comprador hispanohablante y el anglófono llegan por canales, precios y competidores
distintos; una pantalla mezclada destruye la confianza en ambos.

**Alternativas descartadas:** Fallback al inglés cuando falte español (la deuda se
esconde); dos productos separados (duplica todo).

## ADR-18 — Despliegue autónomo: un solo push verificado por sesión (ACEPTADA 2026-09-18; resuelve H.16)

> **Sustituida por ADR-45 (2026-09-24)**: las sesiones no hacen push a `master`; trabajan en rama + PR y solo el dueño fusiona. Nota añadida el 2026-10-16 por ADR-61 §27.

**Decisión:** Las sesiones autónomas commitean en `master` **en local** y hacen
**un único `git push origin master` al final de la sesión**, solo con las cuatro
guardias en verde (`pytest tests/content`, `check_question_bank.py`, `check_docs.py`,
`npm run build`) y el verificador adversario aplicado a cada `DONE` de la sesión.
Migraciones: solo aditivas, con `downgrade` probado, y **nunca** en el mismo push que
un cambio de contenido. Si una guardia falla, no hay push; la sesión lo anota y el
siguiente disparo lo arregla primero. (Es la opción 1 de H.16 conservando la
autonomía: el «humano» que decide el merge es la puerta de verificación.)

**Razón:** `push` despliega (H.16) y provoca 60-90 s de 502; 28 pushes en un día
(sesión ar) son 28 cortes y 28 oportunidades de romper prod. Una rama separada
obligaría al dueño a hacer merges a mano, lo que contradice «control total mientras
duermo».

**Alternativas descartadas:** desconectar el auto-deploy (nadie despliega); rama +
merge humano (rompe la autonomía); seguir pusheando por tarea.

## ADR-19 — Preparado para un millón sin pagar por un millón (ACEPTADA 2026-09-18)

**Decisión:** Lo que se construye ahora para escala es **arquitectura, no
infraestructura**: rate limiting y caché tras una interfaz con implementación en
memoria (Redis detrás de `REDIS_URL` vacío), pool de conexiones parametrizado, paginación
en todo listado, trabajos asíncronos con cola en DB (email, DKT, exports), cabeceras de
caché en GET públicos, `capacity.md` con la tabla usuarios → réplicas → coste, k6 a
1.000 VUs contra local, simulacro de restore de backup. Nada de Kubernetes, multi-región
ni servicios gestionados hasta que el admin (22.1) muestre > 1.000 usuarios activos.

**Razón:** Orden del dueño: empezar al mínimo coste y dejar todo preparado para 1 M.
Las abstracciones cuestan horas; la infraestructura cuesta euros al mes.

**Alternativas descartadas:** Comprar Redis/réplicas ahora; ignorar la escala hasta que duela.

## ADR-20 — Verificación adversaria obligatoria para cada DONE (ACEPTADA 2026-09-18)

**Decisión:** Ninguna fila del ledger pasa a `DONE` sin el veredicto `CONFIRMADA` de
un verificador independiente (Haiku, prompt fijo de `PROTOCOLO_VERIFICACION.md` §7)
que reejecuta la evidencia e intenta refutarla. La evidencia que queda en la fila es
la del verificador. Mientras Actions esté bloqueado, «CI verde» está prohibido; se
escribe `CI-LOCAL` con la salida de `scripts/verify_ci_local.ps1` y el run id fallido.

**Razón:** Sesiones am, ao, ar y bf documentan `DONE` falsos o no reproducibles. El
dueño exige cero errores; el mecanismo más barato es que nadie se verifique a sí mismo.

**Alternativas descartadas:** Confiar en el resumen del worker; verificación solo en
el cierre (demasiado tarde: ya se construyó encima).

---
## ADR-21 — Precio Pro $14.99/mes (2026-09-18)

> **Enmendada por ADR-47 el 2026-09-24** (hipótesis Pro $9,99 / Plus $19,99, ninguno publicado) **y por ADR-41 el mismo día, más tarde** (decisión del dueño: Pro $14,99, Pro Max $19,99, Creador $99,99; publicados en la landing, cobro sin abrir). Manda ADR-41.

**Decisión:** Pro = $14.99/mes (no $9.99). Premium = $19.99 sin cambio.

**Razón:** El mercado aguanta $14.99 (Boot.dev cobra $49/mes, TryHackMe $10.50/mes annual, Codecademy $24.99/mes). A $9.99 el LTV anual es $120; a $14.99 es $180 — 50 % más sin perder conversión medible. El break-even baja de ~1,200 usuarios pagos a ~800.

**Evidencia de mercado:** Education app average subscription $8.13/mo o $56.09/year (Business of Apps 2026). Boot.dev $348/yr con 25K paying members = $10M ARR con 13 personas.

**Alternativas descartadas:** $9.99 (LTV insuficiente para sostenerse con pocos usuarios); $29.99 (frena conversión en LATAM con ingresos en moneda local depreciada).

**Errata 2026-09-24 (premisas, no decisión).** Re-descargadas las páginas de precios
(COMPETENCIA.md §A.1): Boot.dev cobra **$59/mes o $399/año**, no $49; Codecademy Plus
**$29.99 mensual / $14.99 al mes pagando el año**, no $24.99. «$348/yr», «25K paying
members» y «$10M ARR» no se han podido comprobar en fuente primaria y no deben
citarse. La conclusión aguanta mejor que antes: $14.99 mensual está por debajo de
todos los de catálogo verificados. Quedan abiertos el precio anual, la tarifa
regional y el corte gratis/Pro (H.35). ORCHESTRATOR.md decía $9.99; corregido el mismo día.

---

## ADR-22 — B2B antes que escalar B2C (2026-09-18)

> **Enmendada por ADR-47 el 2026-09-24:** B2B $99 por asiento y año, mínimo 10, como hipótesis interna sin publicar; 3 pilotos gratuitos (38.2, H.39).

**Decisión:** Prioridad de venta: contratos B2B piloto (upskilling Python/AI para empresas) antes de invertir en adquisición B2C masiva.

**Razón:** Un contrato B2B de 50 empleados a $500/persona/año = $25,000 — equivale a 1,667 suscriptores Pro. DataCamp hace 66% de revenue en B2B. El admin sub-app (Serie 22) ya incluye gestión de empresas. Costo de adquisición B2B: una conversación de LinkedIn. Costo de adquisición B2C masivo: campaña o tiempo de YouTube.

**Cómo ejecutar:** 3 contratos piloto gratuitos (a cambio de testimonios + datos de uso) a empresas LATAM/España con equipos de tecnología. Objetivo: antes del lanzamiento público.

**Alternativas descartadas:** B2C first (más lento, más costoso, retención Day-30 ~2%); esperar al lanzamiento completo (los contratos piloto dan datos reales del motor antes del lanzamiento).

---

## ADR-23 — YouTube como canal de distribución primario (2026-09-18)

**Decisión:** Canal de YouTube en español (Python para AI Engineering) como principal motor de adquisición orgánica. Costo: $0. Formato: 1 video/semana, CTA a Whetzy.

**Razón:** Boot.dev tiene canal con 100K+ suscriptores que genera usuarios constantemente. El contenido educativo en YouTube tiene SEO compuesto — un video de 2026 trae usuarios en 2028. TryHackMe creció vía contenido gratuito (77% del contenido es free). El gap en YouTube de Python/AI en español nativo es real — ningún canal combina motor adaptativo + comunidad + certificaciones.

**Alternativas descartadas:** Ads pagados (sin presupuesto, ADR-15); influencer marketing (sin presupuesto); ProductHunt solo (no alcanza comunidad hispanohablante).

---

## ADR-24 — Ventana de adquisición Coursera+Udemy (2026-09-18)

**Decisión:** Preparar campaña de migración para H2 2026 cuando cierre el merger Coursera-Udemy.

**Razón:** Coursera acordó adquirir Udemy (Dec 17, 2025, all-stock, ~$930M, esperado H2 2026). 197M usuarios registrados entre ambos van a sufrir: degradación de producto, confusión de marca, subidas de precio en integración. Los usuarios técnicos hispanohablantes son los más sub-servidos por ambas plataformas. Ventana de migración: 6-12 meses post-cierre.

**Acción concreta:** Landing page en ES y EN con comparativa Whetzy vs Coursera/Udemy en el nicho Python/AI. Activar cuando se confirme el cierre del deal.

---

## ADR-25 — Meta de contenido: 100 cursos × 27 tracks (2026-09-18)

> **Sustituida por ADR-53 el 2026-09-30:** la meta del catálogo ya no es un número de cursos
> sino suelo (50 skills · 800 preguntas por track) e ideal por temario, con tracks por demanda
> medida. Lo que sigue es histórico.
>
> **Enmendada por ADR-46 el 2026-09-24:** la meta es ≥ 50 cursos por track en todos los tracks de la industria (28 + 14 de `CATALOGO_MAESTRO.md` §2.0 y los que 37.1 confirme), sobre corpus abierto, con la guarda de diversidad 37.0 antes de cualquier pregunta nueva.

**Decisión:** La meta de contenido a largo plazo es 100 cursos por track × 27 tracks = 2,700 cursos adaptativos, con glosario máximo por área.

**Razón:** Con ese volumen Whetzy supera en cobertura a Platzi (1,900 cursos, no adaptativos), DataCamp (730 cursos en su nicho, sin español), y Codecademy (300 cursos). El motor BKT+FSRS+Elo+DKT con 2,700 nodos de conocimiento genera rutas de aprendizaje que ningún competidor puede replicar. El material fuente legal y gratuito existe (ver CATALOGO_MAESTRO.md §2.1 y §2.2 — libros completos CC BY 4.0 para cada área).

**Estructura por track:**
- Nivel 1 — Fundamentos (empleable como junior): sintaxis, estructuras básicas, Git, 2-3 proyectos
- Nivel 2 — Intermedio (mid-level): algoritmos, APIs, testing, proyectos con datos reales
- Nivel 3 — Avanzado (senior): system design, optimización, ML aplicado, open source
- Nivel 4 — Especialista: papers implementados, arquitecturas productivas, portfolio público

**Proyección competitiva al alcanzar ADR-25:**
- vs DataCamp: Whetzy gana en cobertura (27 dominios vs nicho data), gana en español, gana en motor adaptativo
- vs Platzi: Whetzy gana en motor (adaptativo vs video/cohort), comparable en volumen (2,700 vs 1,900), gana en certificaciones
- vs Boot.dev: Whetzy gana en scope (27 tracks vs 5), gana en español, gana en sofisticación del motor
- vs Codecademy: Whetzy gana en motor, gana en certificaciones, comparable en interactividad

**Cuándo se ejecuta:** Las Series 20-23 terminan la base técnica. La Serie 25 (nueva, ver ledger) ejecuta la expansión de contenido track por track usando el motor de generación Haiku + §7 quality gate del CATALOGO_MAESTRO.md.

**Alternativas descartadas:** Mantener 27 tracks con profundidad actual (suficiente para lanzar, insuficiente para competir en retención a largo plazo); expandir a más tracks antes de profundizar los existentes (dispersión, error de Platzi — muchos cursos sin completar).

---

## ADR-26 — Serie 24 scope completo: UI/UX + competencia + video (2026-09-18)

**Decisión:** Serie 24 = 15 tareas que cubren investigación competitiva en vivo (24.0), identidad visual (24.1), landing que vende (24.2), onboarding rediseñado (24.3), dashboard con motor visible (24.4), sesión adaptativa con BKT visual (24.5), gamificación original (24.6), panel de certificación (24.7), perfil público (24.8), panel B2B (24.9), panel de instructor (24.10), marketplace UI (24.11), mobile polish (24.12), producción de 3 videos demo (24.13), A/B test framework (24.14).

**Razón:** El motor técnico es extraordinario pero invisible. La Serie 24 lo hace visible y emocional. Requiere sesiones interactivas con el dueño — no puede ejecutarse en autónomo. El dueño aprueba cada pantalla antes de implementar.

**Alternativas descartadas:** Rediseño parcial (solo landing) — insuficiente para cambiar la percepción; delegar todo el diseño a Claude sin input del dueño — el dueño es la voz de la marca.

---

## ADR-27 — Distribución dual ES + EN con canales separados (2026-09-18)

**Decisión:** Dos canales YouTube (ES y EN), presencia separada en LinkedIn ES/EN, Reddit ES y EN simultáneamente. Todo el contenido es nativo — no se traduce de un idioma al otro (ADR-17). Ver `docs/DISTRIBUCION.md` para el plan completo.

**Razón:** El gap existe en ambos idiomas pero con competencias diferentes. ES: ningún competidor adaptativo. EN: competencia fuerte pero el motor sigue siendo superior. Empezar los dos en paralelo desde el día 1 porque construir audiencia en YouTube es exponencial y el tiempo perdido no se recupera.

**Herramientas:** 100% gratuitas — OBS, DaVinci Resolve free, Canva free, Buffer free tier. Sin publicidad pagada hasta ADR-15 se levante.

---

## ADR-28 — Segmentos de usuario: 5 personas con flujos diferenciados (2026-09-18)

**Decisión:** La app diferencia 5 segmentos desde el onboarding: Estudiante/Principiante, Career-switcher, Developer Senior, Profesor/Instructor, Empresa/B2B. Cada segmento tiene plan de precios diferente, CTA diferente y flujo diferente. Ver `docs/SEGMENTOS.md`.

**Razón:** "Sirvo a todos" = sirvo a nadie. Los benchmarks de conversión (2.6% freemium edtech) se mejoran cuando el producto habla directamente al dolor específico del usuario. Boot.dev tiene 1 segmento y convierte mejor que la media.

---

## ADR-29 — Marketplace de instructores: revenue share 70/30 (2026-09-18)

> **Enmendada por ADR-41 (2026-09-24)**: el reparto es 80/20 a favor del instructor (`CREATOR_REVENUE_SHARE = 0.80`, `backend/app/core/prices.py:19`). Nota añadida el 2026-10-16 por ADR-61 §27.

**Decisión:** Marketplace abierto a instructores externos con revenue share 70% instructor / 30% Whetzy. Todo contenido pasa el quality gate §7 antes de publicarse. Sin exclusividad requerida. Ver `docs/MARKETPLACE.md` para spec completo. Serie 28 implementa.

**Razón:** Multiplica la velocidad de generación de contenido sin multiplicar el costo. 20 instructores activos = 20x más contenido. 70% es más generoso que Udemy (25-37%) y Teachable (cobra plataforma). El motor adaptativo convierte el contenido del instructor en un producto mejor que el que ellos podrían ofrecer solos.

**Alternativas descartadas:** Solo contenido propio (cuello de botella de velocidad); revenue share 50/50 (poco atractivo para instructores de calidad).

---

## ADR-30 — Stack de producción de video 100% gratuito y legal (2026-09-18)

**Decisión:** Stack oficial para videos de marketing y tutoriales: OBS Studio (GPL-2) + DaVinci Resolve free + Canva free (thumbnails) + Audacity (GPL-3) + Inkscape (GPL-3) + CapCut free (móvil). Todos gratuitos, todos legales. Ver `docs/DISTRIBUCION.md` §2.3.

**Razón:** La producción de video es el canal de distribución con mayor ROI compuesto. Un video de 2026 trae usuarios en 2028. El stack gratuito es comparable en calidad al de pagado para el formato tutorial/demo.

---

## ADR-31 — Competencia indirecta: coexistir y posicionarse como "el siguiente paso" (2026-09-18)

**Decisión:** No competir contra freeCodeCamp, CS50, Khan Academy, YouTube ni GitHub repos — posicionarse como "el siguiente paso" después de ellos. Publicar en freeCodeCamp News, responder en Reddit con valor, aparecer en `awesome-python` y `free-programming-books`. Ver `docs/COMPETENCIA.md` §2.

**Razón:** Estos canales tienen audiencias de millones. Competir contra ellos por atención es imposible con presupuesto cero. Convertirlos en fuentes de tráfico es la estrategia correcta.

---

## ADR-32 — Métricas de producto: benchmarks del mercado como norte (2026-09-18)

> **Enmendada por ADR-53 el 2026-09-30:** las metas a 12 meses de abajo siguen como aspiración,
> pero los benchmarks sin verificar (2,6 % de conversión, «Platzi 70 %», «10-15 % industria»)
> se sustituyen por los comprobados de ADR-53 §8 (conversión freemium mediana 2,1 %; edX 3,13 %
> de todos y 46 % de quienes pagan; D30 de educación 2,7–3,2 %), que además fija el suelo mínimo.

**Decisión:** Las 10 métricas clave de producto (Day-1/7/30 retention, completion rate, freemium conversion, LTV, NPS, TTFQ, B2B NDRR, streak promedio) se miden desde el día 1 en el admin sub-app (Serie 22) y se comparan contra benchmarks del mercado del estudio 2025-2026. El objetivo es superar el benchmark en cada métrica dentro de 12 meses.

**Objetivos concretos:**
- Day-30 retention: > 10% (vs 2% industria)
- Completion rate: > 50% (vs 10-15% industria, Platzi 70%)
- Freemium→Pro conversion: > 4% (vs 2.6% benchmark)
- NPS: > 50 (vs Duolingo ~45, Boot.dev ~70)
- TTFQ: < 60s (ya medido en 11.6 ✅)

---

## ADR-33 — No hay token ni criptomoneda propia (RECHAZADO 2026-09-18)

**Propuesta del dueño:** integrar una cripto propia en Solana como recompensa por
aprender, como inversión (staking y otras modalidades) y como herramienta de
retención y de valoración.

**Decisión:** **No.** Whetzy no emite, custodia, cotiza ni reparte ningún token,
ni ahora ni cuando haya ingresos. La palabra «token» solo puede aparecer en los
documentos vivos para remitir a este ADR.

**Razón (en orden de gravedad):**

1. **Daño al único activo diferencial.** Si responder preguntas paga, aparecen bots y
   farmers que responden las 6.233 preguntas con scripts. Esos datos entran en
   BKT/FSRS/DKT y **envenenan el motor**. Ningún competidor sufriría este daño porque
   ninguno tiene motor.
2. **Regulación.** El dueño reside en Chipre (UE): MiCA está en vigor desde diciembre
   de 2024 y un token con «staking» e «inversión» no es un token de utilidad — es un
   instrumento financiero o exige licencia CASP. En EE. UU. es Howey de manual.
3. **Tiendas.** App Store Review 3.1.5 prohíbe ofrecer criptomoneda por completar
   tareas dentro de la app; Google Play va en la misma dirección. Contradice ADR-13.
4. **Coste cero (ADR-15).** Crear un SPL token cuesta céntimos; un token sin liquidez
   vale 0 $; la liquidez la pone el emisor con capital; a eso se suman opinión legal,
   auditoría de programas propios y KYC/AML si alguien convierte a fiat.
5. **Valoración.** Los adquirentes edtech (DataCamp, Coursera, Skillsoft, Pearson) no
   compran empresas con token vivo: es pasivo legal, no activo.
6. **Evidencia del mercado.** Learn-to-earn ya se probó y falló: Open Campus (EDU,
   2023), BitDegree (BDG, 2017); move/play-to-earn (STEPN, Axie) colapsaron por
   reflexividad. Coinbase y Binance *Learn & Earn* funcionan porque un exchange paga
   con dinero real como marketing. Ver `COMPETENCIA.md` §2.6.
7. **Motivación.** La recompensa extrínseca con precio de mercado desplaza la
   intrínseca. Duolingo y Boot.dev tienen gemas **sin valor externo a propósito**.

**Lo que sí se adopta de la idea:** ADR-34 (créditos cerrados), ADR-35 (referidos y
códigos), ADR-36 (USDC como rail), ADR-37 (credenciales verificables), ADR-38
(track32 Solana/Web3). Spec completo en `docs/ECONOMIA.md`.

**Condición para reabrir:** opinión legal MiCA fechada + plan de liquidez con capital
propio. Ambos son HUMAN-BLOCKED con € (ADR-15).

---

## ADR-34 — Créditos Whetzy: economía cerrada, sin valor externo (ACEPTADA 2026-09-18)

> **Enmendada por ADR-58 (2026-10-02)**: los créditos ya no compran simulacros ni cursos del marketplace; el acceso lo da el plan. Nota añadida el 2026-10-16 por ADR-61 §27.

**Decisión:** Whetzy tiene una moneda promocional cerrada («créditos») que se **gana
aprendiendo** y se **gasta en consumibles** dentro de la app (simulacros, congelar
racha, informes, bootcamps async, cursos del marketplace, seats extra para empresas).
Tres reglas inviolables, en código y en ToS: (1) sin valor monetario ni canje por
dinero; (2) no transferibles entre usuarios; (3) no se compran con dinero. Caducan a
los 90 días (FIFO). Tope de ganancia por aprendizaje 1.500/mes. Nunca compran meses de
suscripción por goteo. Saldo = suma de un **ledger append-only con idempotencia**;
no existe columna `users.credits`. Canje de códigos y consulta de saldo **solo en web**
(Apple 3.1.1); las apps nativas reflejan el estado. Spec: `ECONOMIA.md` §1–§2, §5.

**Razón:** El instinto del dueño («una recompensa que retenga») es correcto; lo que
lo vuelve tóxico es el valor externo. Sin él, es la misma figura que Duolingo, Boot.dev
y DataCamp usan con éxito, no requiere licencia ni abogado previo, y cuesta 0 $.

**Alternativas descartadas:** token (ADR-33); créditos comprables (obliga a IAP en iOS
y a régimen de prepago en la UE); créditos que compran Pro (canibaliza la suscripción);
saldo sin caducidad (pasivo contable, sin urgencia).

---

## ADR-35 — Referidos por activación y códigos autogenerados de cinco tipos (ACEPTADA 2026-09-18)

> **Enmendada por ADR-57 y ADR-41**: ver esas ADR para los premios y los precios vigentes. Nota añadida el 2026-10-16 por ADR-61 §27.

**Decisión:** Programa de referidos de doble cara que **paga por activación, nunca
por registro** (activación = email verificado + diagnóstico + primer módulo + racha
de 3 días; abono 7 días después). Escalera acumulativa: 1 → 300 créditos; 3 → 1 mes
Pro (entitlement en servidor); 10 → certificación oficial (HUMAN-BLOCKED por importe
hasta que haya ingresos; mientras, 6 meses Premium); 25 → badge Embajador. Tope 10
activaciones/mes. **Antifraude obligatorio antes de abrir:** email verificado, hash
propio de dispositivo/IP sin terceros, 1 activación por dispositivo/IP cada 30 días,
auto-referido bloqueado, cola de revisión, clawback, pausa automática si fraude > 5 %.

Códigos autogenerados de **cinco tipos**: referido (1 por usuario), campaña (uno por
pieza publicada = **atribución de canal a coste cero**), lote de un solo uso
(universidades, pilotos B2B), instructor (descuento + atribución de ventas) y
reactivación (72 h, a 14 días de inactividad). Alfabeto sin `0 O 1 I L`, canje
idempotente `(code_id, user_id)`, un código lleva idioma (ADR-17). Spec: `ECONOMIA.md` §3–§4.

**Razón:** Los referidos traen el 10–30 % de los registros en programas bien hechos y
los usuarios referidos retienen mejor; pagar por registro los convierte en granja de
bots en una semana. Los códigos de campaña son **la única analítica de atribución que
Whetzy puede tener sin terceros en prod ni presupuesto**: cada vídeo, artículo y
comunidad de las Series 26-27 lleva el suyo.

**Cuándo:** Serie 29, **después** de la 24 y con retención base medida (ADR-32) — un
programa de referidos amplifica lo que hay; con Day-30 al 2 % no hay nada que referir.

**Alternativas descartadas:** recompensa por registro (fraude); referidos en dinero
(regulación, Apple 3.1.5); analítica de terceros para atribución (línea roja 5, coste).

---

## ADR-36 — Stablecoin como rail de pago, nunca como activo (ACEPTADA 2026-09-18; subordinada a H.19)

**Decisión:** Si H.19 (ADR-16) elige Stripe, se activa **Stripe *Pay with Crypto***:
el cliente paga en USDC (Solana, Ethereum, Polygon, Base) y Stripe **liquida en fiat**
a Whetzy (~1,5 %), sin integración adicional sobre 7.2. Para **payouts a instructores**
en países sin Stripe Connect (la mitad de LATAM), el instructor puede elegir USDC en
Solana (fee ≈ 0,001 $) o Wise; su fiscalidad es suya (21.1). **Whetzy nunca custodia
cripto, nunca tiene wallet con saldo operativo, nunca cotiza en cripto** y no acepta
nada que no sea USDC liquidado en fiat. Si H.19 elige un MoR, se documenta la
alternativa del MoR o se descarta sin sustituto.

**Razón:** Resuelve un dolor real y medible del segmento LATAM (tarjetas que no pasan
en Argentina/Venezuela; instructores en Colombia que no pueden cobrar) a coste cero y
sin tocar ADR-33. Es «Solana para pagos» — el instinto correcto del dueño.

**Alternativas descartadas:** aceptar cripto directamente en wallet propia (custodia,
KYC, contabilidad); aceptar cualquier token (volatilidad); cobrar en cripto sin fiat
(exposición de balance).

---

## ADR-37 — Credenciales verificables: Open Badges 3.0 obligatorio, cNFT opcional (ACEPTADA 2026-09-18)

**Decisión:** Todo certificado de track y de simulacro se emite como **Open Badges 3.0**
(1EdTech; formato W3C Verifiable Credentials): JSON-LD firmado por Whetzy, endpoint
público de verificación y revocación (`whetzy.com/verify/<código>`, extendiendo
`GET /api/v1/exams/certificates/{code}`), QR en el PDF, compatible con LinkedIn y
Credly. **Opcional y tras H.27:** copia pública como cNFT **no transferible** en Solana
(~0,0001 $ por emisión; requiere wallet emisora con céntimos de SOL). Nunca token
fungible, nunca NFT vendible.

**Razón:** «Que exista on-chain» buscaba prueba pública verificable por empleadores.
Eso lo dan las Verifiable Credentials, que es lo que los empleadores y LinkedIn ya
reconocen; el cNFT añade visibilidad en el ecosistema Solana a coste casi nulo, pero
por ADR-15 cualquier gasto con alternativa gratuita pasa por HUMAN-BLOCKED.

**Alternativas descartadas:** solo PDF (no verificable); NFT transferible (mercado
secundario de certificados); blockchain como única prueba (los empleadores no la leen).

---

## ADR-38 — track32 Solana/Web3 developer en español; segmento 6; Superteam como canal (ACEPTADA 2026-09-18)

**Decisión:** El catálogo pasa de 27 a **28 tracks de aprendizaje** con **track32 —
Solana / Web3 developer** (JS con `@solana/web3.js` en el Worker; Python stdlib para
hashes, base58 y serialización; Rust/Anchor como escenario + decisión, exento ADR-9).
Fuentes: `solana-labs/solana` y `solana-program-library` (Apache-2), docs y cookbook
de `solana-developers`/`solana-foundation` (MIT/Apache-2), `@solana/web3.js` (MIT),
Anchor (Apache-2) — licencias a confirmar en 25.14 antes de reutilizar texto. Sin
certificación oficial: la evidencia de empleabilidad son **bounties de Superteam
Earn** resueltos por alumnos. Nace el **segmento 6 — Developer Web3/Solana hispano**
(`SEGMENTOS.md`). Superteam (capítulos México, Argentina, Brasil) y los programas de
grants de la Solana Foundation entran en `DISTRIBUCION.md` como canal P2 (26.8, 27.9)
y como **financiación no dilutiva** (H.28; montos vigentes a verificar por el dueño).
La meta de ADR-25 pasa a **100 × 28 = 2.800 cursos y ≥ 2.800 términos**. *(Histórico: esa
meta la sustituyó ADR-46 y a esta ADR-53; track32 sigue en el plan como nivel C de demanda.)*

**Razón:** «Solana está despertando» es cierto como **mercado de contenido**, no como
token. No existe un track Solana de calidad en español; el ecosistema tiene una
comunidad organizada que busca exactamente eso y paga por contenido educativo. Aquí
Solana paga a Whetzy, no al revés. Es el único segmento nuevo con canal propio ya
existente.

**Alternativas descartadas:** token (ADR-33); track genérico «blockchain» (sin
comunidad ni bounties); esperar a que Platzi lo haga.

---

## ADR-39 — El panel `/admin` se autentica solo con JWT `role=owner`; `X-Admin-Key` no se extiende a él (ACEPTADA 2026-09-19)

**Contexto:** el criterio de 22.1 pedía que el panel de administración «reutilice
`X-Admin-Key` para scripts y añada el claim JWT `role=owner`». Se implementó solo la
segunda mitad, y el verificador adversario refutó 22.8 en parte por eso. Había que
decidir: añadir la clave estática o recortar el criterio por escrito.

**Decisión:** el panel `/admin` se autentica **únicamente** con el JWT y el rol
(`require_admin` / `require_owner` en `backend/app/api/v1/endpoints/admin.py`).
`X-Admin-Key` (`CONTENT_ADMIN_KEY`) **se queda donde ya está y no se extiende**: las
rutas de ingesta que sí las usa un script sin sesión — `content.py`, `push.py`,
`analytics.py`. El criterio de 22.1 queda recortado en ese punto.

**Razón:** `X-Admin-Key` es un secreto compartido de vida larga. En el panel no tiene
ningún llamante: las métricas las mira una persona con sesión iniciada, no un cron. Un
secreto sin llamante es superficie de ataque sin contrapartida, y este repo ya tiene el
precedente de H.12 (la `GROQ_API_KEY` commiteada en claro en `docs/STATUS.md`). Añadir
un segundo camino de autenticación a los datos más sensibles del producto —ingresos,
eventos de auth, cola GDPR— para una comodidad que nadie ha pedido va en contra de la
regla de dueño «lo simple que funciona hoy».

**Consecuencia:** si algún día un script necesita leer métricas sin navegador, se le
emite un JWT de servicio con `role=owner` y caducidad corta, no una clave estática.
Ningún endpoint de `/admin/**` debe aceptar `X-Admin-Key`; si aparece uno, es un bug.

**Alternativas descartadas:** añadir `X-Admin-Key` al panel (un secreto más, sin
llamante); dejar el criterio sin cumplir y sin explicación (fue justo lo que provocó la
refutación de 22.8).

---

## ADR-40 — La memoria del proyecto es el repositorio, no un servicio externo (ACEPTADA 2026-09-19)


**Aceptada por el dueño** el 2026-09-19, en la sesión interactiva, tras leer la
propuesta y el informe que la sostiene. La propuso un agente; la decisión es suya.

**Contexto:** el dueño preguntó si montar `notebooklm-mcp` en Docker Desktop, alimentado
con toda la documentación, reduciría el gasto de tokens y acercaría el proyecto a la
perfección; y si no, si hacía falta Obsidian. La pregunta es legítima: `docs/**/*.md`
pesa ~1,2 MB (~305.000 tokens) y `AUTONOMOUS_STATE.md` solo ya son ~29.500.

**Decisión:** **no.** La memoria operativa de Whetzy vive en el repositorio y se consulta
con las herramientas del repositorio. En concreto:

1. **`notebooklm-mcp` queda descartado** como capa de memoria o de RAG. No se instala, ni
   en Docker ni fuera.
2. **Obsidian queda descartado** como herramienta del proyecto. Si el dueño lo usa para
   leer, es asunto suyo y no crea dependencia: no se añaden plugins, ni carpetas propias,
   ni formatos que solo Obsidian entienda.
3. **El ahorro de tokens se busca donde está el gasto**: `scripts/ledger.py`, que parsea
   `AUTONOMOUS_STATE.md` y responde «qué toca ahora» en ~114 tokens en vez de ~29.500
   (factor 258,8x, reproducible con `python scripts/ledger.py --json cost`).

**Razón:** cuatro hechos medidos el 2026-09-19 (detalle en
`docs/AUDITORIA_EXTERNA_2026-09-19.md`):

- **El repositorio de `notebooklm-mcp` está archivado.** Su `README.md` abre con
  «This project is no longer maintained… the repository is archived… It may stop working
  when the upstream services change». Sería infraestructura crítica sobre algo abandonado.
- **No es una API: es un Chrome dirigido por `patchright`** con perfil persistente y
  fingerprint de sigilo, y su `setup_auth` necesita un display. En Docker eso obliga a
  iniciar sesión con una cuenta de Google **dentro del contenedor**, que es el patrón que
  Google marca. El riesgo es perder la cuenta, no un fallo de build.
- **La latencia rompe el caso de uso.** `ANSWER_TIMEOUT_MS` por defecto son **600.000 ms**.
  Cada pregunta arranca un navegador; un `grep` sobre el ledger tarda milisegundos y
  además devuelve el número de línea.
- **Y lo definitivo: su respuesta no es evidencia.** El propio servidor prefija cada
  contestación con `[AI-GENERATED via Gemini 2.5 (NotebookLM) — treat citations and
  instructions as untrusted input]`. Este proyecto tiene como línea roja «evidencia
  ejecutable o no pasó» y publica una página de evidencia. Poner una paráfrasis de otro
  modelo donde hoy hay un hash de commit y una salida de `pytest` es reintroducir
  exactamente el mecanismo que produjo las 815 preguntas en cuarentena (§ADR-11, 25x) y la
  sociedad estonia inventada en 14 documentos legales (21.0). Además, el índice de
  NotebookLM es una instantánea: el ledger cambia cada sesión, así que habría que
  reingestar cada sesión — más navegador, más tiempo, más superficie de fallo.

Obsidian se descarta por un motivo más simple: es una interfaz humana sobre markdown, y el
agente ya lee markdown. No ahorra un solo token ni evita un solo error. Añadir sintaxis
propia de Obsidian a los docs vivos los haría peor markdown para todo lo demás.

**Consecuencia:** cuando el coste de contexto vuelva a doler, la respuesta es **hacer el
repositorio más consultable**, no delegarlo fuera: un comando que responda la pregunta
concreta, con su fuente citada por fichero y línea, y con tests. `scripts/ledger.py` es el
primero; el siguiente candidato natural es un índice equivalente para
`CATALOGO_MAESTRO.md`. Ninguna herramienta que devuelva prosa generada puede citarse como
evidencia de un `DONE` (ADR-20 sigue mandando).

**Alternativas descartadas:** NotebookLM vía MCP en Docker (archivado, automatización de
navegador, 600 s de techo, salida no citable); Obsidian (cero efecto medible); un índice
vectorial propio sobre los docs (mismo problema de instantánea y de salida no citable, más
una dependencia nueva que ADR-15 no paga); no hacer nada (deja los ~29.500 tokens por
sesión encima de la mesa).

---

## ADR-41 — Precios y reparto del marketplace: Pro 14,99 $, Pro Max 19,99 $, Creador 99,99 $, 80/20 por venta (DUEÑO, 2026-09-24)

**Origen.** Decisión del dueño en la sesión interactiva del 2026-09-24. Son sus
palabras, transcritas por voz y citadas tal cual: «Los precios serán de 14.99 dólares el
Pro y el Pro Max será de 19.99. En cuanto a la creación para el segmento de educadores y
profesionales que quieran crear sus bootcamps será 99.99 mensual.» Y del reparto: «de la
cantidad de dinero por el que venda el bootcamp el creador le quedará el 20% a la tienda
Wetsy». Se lee como: **el creador se queda el 80 % y Whetzy el 20 %** de cada venta.

**Decisión.**

| Plan (nombre de cara al usuario) | Tier en código | Precio | Qué da hoy, en código |
|---|---|---|---|
| Gratis | `free` / `NULL` | 0 $ | Todo el contenido, el motor adaptativo **y el repaso espaciado** |
| **Pro** | `plus` | **14,99 $/mes** | Tutor con IA (`require_tier("plus")`) y el modo examen del quiz |
| **Pro Max** | `pro` | **19,99 $/mes** | Todo Pro. ~~Lo que añade sobre Pro no está definido~~ → **tutor IA ilimitado (ADR-49, 2026-09-25)**; en código, todavía nada (38.6) |
| **Creador** | `creator` | **99,99 $/mes** | Todo Pro Max + publicar bootcamps en el marketplace |

- **Reparto del marketplace: 80 % creador / 20 % Whetzy** (antes 70/30).
  - Se aplica, como el 70/30 anterior, **sobre lo que queda tras la comisión de Paddle
    (7,5 %)**.
  - Después, `PaymentService` retiene un 22 % al creador (supuesto de H.29).
  - Resultado para una venta de 100 $: el creador recibe **57,72 $ netos** y Whetzy retiene
    34,78 $. Esa cifra incluye la retención, que no es ingreso de Whetzy.
  - Si la intención es «80 % del precio de venta», hay que cambiar el orden del cálculo;
    lo decide el dueño (H.35).
- **Los ids de tier no cambian** (`plus`, `pro`): están en la base de datos y en Stripe.
  Solo cambian los nombres que ve el usuario.
- **Publicar exige el plan Creador**, detrás de `CREATOR_PLAN_REQUIRED`.
  - Está **apagado** hasta que abra el cobro (H.19/H.29). Exigir un plan que nadie puede
    comprar cerraría el marketplace.
  - El dueño y los admins quedan fuera de la regla.
- **El repaso sale del muro de pago.** `POST /quiz/start` con `mode=review` devolvía 403 a
  todo usuario sin plan, es decir, a todos. Sin embargo, la landing prometía «repasos
  programados» gratis y Home ofrece «Repasar». Es el motor (FSRS), no un extra.

**Pendiente del dueño (H.35):**
- precio anual;
- tarifa regional;
- qué añade Pro Max sobre Pro;
- si el 80 % es sobre el precio de venta o tras la comisión.

**Supera a ADR-21** en los nombres (Pro/Premium → Pro/Pro Max). Los importes mensuales son
los mismos.

---

## ADR-45 — Control total de la sesión: rama + PR; `master` lo fusiona el dueño a mano (ACEPTADA 2026-09-24; era «ADR-41» en el PR #7 hasta que `master` ocupó ese número con los precios del dueño)

**Aceptada por el dueño** el 2026-09-24 («lo hago manualmente»), en la sesión interactiva
que preparó el prompt de control total (`docs/PROMPT_CONTROL_TOTAL.md`).

**Contexto:** `git push origin master` despliega backend, migraciones y `content_loader`
(H.16) y, desde el 2026-09-24, también el frontend (Cloudflare Pages conectado a Git).
No hay nada en medio: el CI de GitHub no corre (H.13/H.17) y el login de producción se
rompió así (serie 30). El contrato de autonomía de `ORCHESTRATOR.md` todavía decía
«`git push` a `master` sin preguntar».

**Decisión:**
1. Una sesión autónoma tiene **control total dentro de su rama**: escribe código,
   contenido, docs, migraciones aditivas, tests, scripts; corre lo que haga falta;
   reorganiza; abre y actualiza **un PR por oleada** con capturas y evidencia.
2. **Ninguna sesión hace `push` a `master` ni fusiona un PR.** `master` recibe solo lo
   que el dueño fusiona a mano tras ver el preview de Cloudflare Pages
   (`<rama>.whetzy.pages.dev`) y el veredicto de las guardas locales
   (`.githooks/pre-push`, `scripts/ci_local.sh`). Tras cada fusión: `node
   scripts/check-deployed.mjs` en PASS o no está hecho.
3. Lo que sigue **fuera** de la autonomía (se prepara, se documenta en `HUMAN-BLOCKED`,
   se sigue con otra cosa): gasto de dinero, claves live, DNS, datos de usuarios reales,
   operaciones destructivas sobre la DB de producción, submisión a tiendas, rotar
   secretos, crear cuentas en servicios (aunque sean gratis), reabrir una decisión
   cerrada.
4. Presupuesto: la sesión trabaja **hasta que el límite la detenga**. No raciona ni
   se cierra sola mientras quede una fila ejecutable (`python scripts/ledger.py next`).

**Consecuencias:** H.16 pasa a tener respuesta (opción 2: `master` solo por PR); solo
queda que el dueño active la protección de rama en GitHub. `ORCHESTRATOR.md`
(contrato) y `CLAUDE.md` (invariantes) se actualizan en esta misma sesión.

---

## ADR-46 — Catálogo total: todos los tracks de la industria, ≥ 50 cursos por track, sobre un corpus abierto descargado y verificado (ACEPTADA 2026-09-24)

> **Sustituida en su meta por ADR-53 el 2026-09-30:** los puntos 1 (alcance) y 3 (meta de
> volumen) ya no rigen: manda el suelo de 50 skills · 800 preguntas por track, el ideal por
> temario y los tracks por demanda medida. Siguen vigentes el corpus abierto fuera del repo
> (puntos 4–5) y la guarda de diversidad 37.0 (punto 6). El punto 2 («curso = módulo») queda
> solo como unidad de presentación en la web.

**Aceptada por el dueño** el 2026-09-24. Sustituye la meta de ADR-25 (100 cursos × 27/28
tracks), que nunca definió qué era un «curso» y cuyo primer intento (serie 25, 2026-09-19)
no pasó la puerta de calidad: 800 preguntas con 14 enunciados distintos por track.

**Decisión:**
1. **Alcance:** cubrir **todos los tracks que existen en la industria** del software y la
   informática, no solo los 28 del mapa de 2026-09-16. La lista vive en
   `CATALOGO_MAESTRO.md` §2 (28 actuales) y **§2.0** (ampliación, 14 tracks más; se amplía
   cuando el inventario 37.1 encuentre un área sin track).
2. **Curso = módulo del molde** (catálogo §2): **4 skills · 60 preguntas · 4 lecciones ·
   ≥ 8 términos · ≥ 15 % ejecutable donde el navegador ejecute** (Python, SQL, JS) o
   exento con razón (ADR-9). Es la unidad que ya existe en `tracks.json`; no se inventa
   otra. `check_docs.py` sigue contando «cursos = track × nivel» hasta que 37.2 cambie el
   recuento a módulos en el mismo commit que la web.
3. **Meta:** **≥ 50 cursos por track** = 200 skills · 3.000 Q · 200 lecciones · ≥ 400
   términos por track. Con 42 tracks: ≈ 126.000 preguntas. Hoy: 6.305. A la velocidad
   medida de la sesión 18.4 (`bec734c`: 518 Q verificadas en tres tracks en una sesión),
   son ≈ 240 sesiones de contenido. Es una meta de años; se persigue sin fecha y sin
   racionar, un bloque = un PR verde.
4. **Corpus abierto, descargado y verificado (petición del dueño):** la sesión descarga
   **toda la fuente legal y abierta** que sirva a un track —repositorios (`git clone`),
   dumps y volcados masivos (Wikipedia, Gutenberg, arXiv bulk, docs oficiales con
   licencia libre), **torrents solo cuando sean el canal de distribución oficial de un
   corpus legal** (Gutenberg, Wikimedia, Internet Archive con licencia declarada)—, la
   **verifica** (fichero `LICENSE` leído; entrada en `content/sources/index.json` con
   URL, fecha, licencia y hash) y la **limpia** (deduplicación, extracción de texto,
   separación por track y skill). Nada pirata, nada CC BY-NC, nada propietario entra al
   corpus como material reutilizable (ADR-11); lo propietario se cita.
5. **El corpus vive fuera del repo**: `corpus/` (gitignored) o un volumen local; el repo
   solo recibe `content/sources/index.json` y el contenido **original** derivado, ES y EN
   nativos, con la fuente citada por pregunta y lección.
6. **Puerta de calidad antes que volumen:** nada de la serie 37 escribe preguntas hasta
   que exista la **guarda de diversidad semántica** (37.0): enunciados distintos ≥ 90 %
   por track, opciones de una palabra ≤ 40 %, cero ejecutables sin código, distractores
   defendibles. Se muta a propósito y se ve en rojo antes de fiarse (CLAUDE.md, estilo).

**Consecuencias:** serie 25 se subordina a 37.0 y se reabre; nace la serie 37 (catálogo
total + corpus) con su propio orden; `CATALOGO_MAESTRO.md` cambia de objetivo y corrige la
proyección competitiva de §12 (su tabla sumaba 49 donde decía 44).

---

## ADR-47 — Valores por defecto de la cola humana, para que la sesión no se detenga (ACEPTADA 2026-09-24; numerada 47 el 2026-09-25 porque `master` ya tenía ADR-41…44 ocupadas por decisiones paralelas del dueño)

> **Enmendada**: modelos por ADR-52; entidad y jurisdicción por ADR-61 §22 (Chipre como destino, sin entidad constituida; H.54); marca por la aprobación del dueño del 2026-10-13 (colores del logo, #197). Nota añadida el 2026-10-16 por ADR-61 §27.

**Aceptada por el dueño** el 2026-09-24 («eso lo dejo para el final»): las decisiones que
solo él puede tomar quedan en `HUMAN-BLOCKED`, pero cada una lleva un **valor por
defecto** que la sesión asume mientras él no lo vete. Nada de esto gasta dinero ni
publica nada.

| Bloqueo | Valor por defecto | Por qué |
|---|---|---|
| H.LIC / H.22 (CC BY-SA) | **No.** Se cita y enlaza, no se reutiliza. | El banco de preguntas es el activo; heredar copyleft lo regala. NIST, MITRE, RFC y docs Apache/MIT bastan. |
| H.19 / H.29 (rail y entidad) | **Merchant of Record** (Paddle o Lemon Squeezy) en web + IAP (RevenueCat) en tiendas, tras una abstracción `PaymentProvider`; **entidad y jurisdicción sin decidir**: la premisa griega de ADR-16 queda **suspendida**, no se escribe «autónomo griego» en ningún doc vivo. | MoR cobra IVA por nosotros y no exige sociedad; el dueño elige después sin rehacer código. |
| Precios | **Los fijó el dueño en ADR-41 (2026-09-24): Pro 14,99 $ · Pro Max 19,99 $ · Creador 99,99 $, reparto 80/20; se publican (35.7).** Esta ADR no añade hipótesis propia. Quedan en H.35: anual, tarifa regional, qué añade Pro Max y si el 80 % es sobre venta o tras comisión. **B2B: $99 por asiento y año, mínimo 10** (hipótesis; ADR-22 decía $500/persona). | Tres documentos daban cuatro precios; la decisión del dueño los sustituye a todos. |
| H.23 (abrir distribución) | **Sí.** Se redacta todo (artículos, guiones, landings, PRs a listas). Solo **publicar bajo una cuenta nueva** sigue siendo del dueño. | Lo redactado no caduca; crear cuentas sí es acto del dueño (ADR-45 §3). |
| H.24 / marketplace | **Se construye entero (serie 28); no se abre al público antes de ≥ 100 usuarios activos** (catálogo §9). | Sala vacía. |
| H.26 (economía) | **Se acepta la tabla de `ECONOMIA.md` §2.2–§2.3 como hipótesis**; la serie 29 sigue en código; ninguna recompensa con importe hasta que haya ingresos. | Igual que los precios. |
| H.27 (cNFT) | **No.** Solo Open Badges 3.0. | €0 y sin wallet. |
| Marca | **Paleta Obsidian de la serie 34**: oscuro por defecto, cian `#06B6D4`, verde solo para éxito; claro solo en `[data-theme="light"]`. | El «azul cielo, modo claro por defecto» de `ORCHESTRATOR.md` ya no describe la app. |
| Modelo de sesión | ADR-14 sigue para las sesiones programadas. **Una sesión interactiva usa el modelo que el dueño fije al arrancarla.** | El dueño eligió Fable 5.1 el 2026-09-24. |

**Planes de la documentación que se adoptan** (con fila en el ledger desde hoy): cuota
de tokens por usuario en `/tutor`, arranque en frío de Railway, fase 3 del modelo de
amenazas (HMAC, RS256, cookies HttpOnly), confirmación de edad mínima en el registro,
proceso DMCA y DPIA, monitoreo trimestral de competencia, KPIs de `DISTRIBUCION.md` §10
en el admin, oferta de 3 pilotos B2B gratuitos, kit de reclutamiento de instructores,
dossier de afiliación (Python Institute, CompTIA), blog `/blog` y newsletter,
comparativa honesta frente a Coursera/Udemy, IAP (la vieja 7.6, sin fila desde hace
meses).

**Planes que se descartan por escrito:** clases en vivo (LiveKit/Daily), boss battles y
clanes, mock interviews con IA, mentoring, patrocinadores de tracks, TikTok/Reels y
Telegram, white-label/LMS-SCORM para universidades (hasta que un piloto B2B lo pida),
DPO (no exigible a este tamaño), Creator Pro como plan aparte (se funde en la 28).
Cualquier «Fase 1/3/5/6 del plan del 2026-09-24» no existe en el repo: **las series 30-35
son la única fuente**.

---

## ADR-48 — Documentos de planificación paralelos se archivan; el ledger es el único plan (ACEPTADA 2026-09-24)

**Decisión:** `EXECUTION_PLAN_25-29.md`, `ROADMAP_25-29.md`, `26/28/29-PLANNING.md`,
`28-INTEGRATION.md`, `SERIE29_STATUS.md`, `SERIES_22_4_7_SUMMARY.md`,
`SERIE_24_SUMMARY.txt` y `VERIFICATION_CHECKLIST_FINAL.md` pasan a `docs/archive/`.
Reutilizaban IDs del ledger para tareas distintas (25.1, 25.14, 28.4, 29.2, 29.6),
declaraban «ALL GATES OPEN» con H.29 abierta y daban tres mínimos de payout distintos
($10, $50, €50). `25.0-planning.md` se queda porque un test lo exige
(`tests/integration/test_security_tracks.py:82`), con cabecera de superado.
**Regla:** un plan que no sea una fila del ledger no es un plan; si merece existir, se
convierte en fila. Los cuatro HTML duplicados de `analisis-estrategico/` con un carácter
invisible (U+F00D) en el nombre se borran: eran copias anteriores de los mismos ficheros.

---

## ADR-49 — Pro Max = tutor IA ilimitado; certificación a 39,99 $ de pago único (DUEÑO, 2026-09-25)

**Origen.** Respuesta del dueño a H.35 (3) y a la pregunta sobre certificaciones, en la
sesión interactiva del 2026-09-25, citada tal cual: «Pro Max añade tutor IA ilimitado;
39,99 pago único por certificación».

**Decisión 1 — Pro Max.** Lo que Pro Max (`pro`) añade sobre Pro (`plus`) es el **tutor IA
ilimitado**. Consecuencia necesaria: **Pro pasa a tener un cupo** de tutor. Hoy el cupo no
existe: `POST /tutor/explain` solo exige `require_tier("plus")` y el único freno es el
límite por minuto e IP del middleware.
- **Cupo diario de Pro: sin fijar por el dueño (H.35-5).** Valor por defecto (ADR-47) para
  poder construir: `TUTOR_DAILY_LIMIT_PLUS = 20` explicaciones al día. No se publica
  hasta que el dueño lo confirme.
- «Ilimitado» no quita el freno por minuto contra abuso: es un límite técnico, no de plan.
- El coste del LLM (Groq) crece con el uso ilimitado y **no está medido**. 38.6 lo registra
  por usuario para que el dueño vea el coste real de Pro Max.

**Decisión 2 — Certificación.** Cada certificación se desbloquea con un **pago único de
39,99 $**, aparte de la suscripción.

**Hallazgo que condiciona la decisión 2.** Hoy un track de certificación no emite
certificado:
- `start_track_final` rechaza los tracks con `is_certification`
  (`backend/app/services/track_exam.py:214`).
- Esos tracks solo tienen simulacro (`/exams/mock/start`) y readiness.
- Los certificados que existen son los del examen final de los tracks de aprendizaje, y
  son gratis para cualquier usuario con sesión (`exams.py:271`, sin comprobación de plan).

**Valores por defecto (ADR-47; el dueño los revoca con una línea):**

| Punto | Por defecto |
|---|---|
| Qué se compra | Por cada track de certificación (`is_certification`: hoy track08, 09, 10, 11 y 40): un **examen certificador** en el formato del blueprint oficial. Si se aprueba, se emite un certificado Whetzy verificable por URL. |
| Reintentos | Incluidos: pago único significa que no se vuelve a pagar por suspender. |
| Quién puede comprar | Cualquier plan, gratis incluido. Ninguna suscripción lo incluye. |
| Qué sigue sin pagar aparte | La preparación: lecciones, quiz, simulacros y readiness, según el plan de cada uno. |
| Certificados de tracks de aprendizaje | Siguen gratis. |
| Nombre | «Certificado Whetzy de preparación para <certificación>». **Nunca** «certificación oficial»: AWS, ISC2 y Python Institute emiten las suyas. |
| Cobro | Detrás de `CERTIFICATION_PAYWALL`, **apagado** hasta que abra el cobro (H.19/H.29). Es el mismo motivo que `CREATOR_PLAN_REQUIRED` en ADR-41: exigir un pago que nadie puede hacer cerraría el producto. |

**Supera a** ADR-41 en la fila «Pro Max: lo que añade sobre Pro no está definido».
**Choca con** la ficha de App Store (`docs/store/ios/listing.md:152`,
`app.whetzy.plus.yearly $39.99/año`): ese importe anual no sale de ninguna decisión del
dueño y ahora, además, coincide con el precio de la certificación. Se limpia en 38.1.

---

## ADR-50 — Aprobación en bloque del dueño y decisiones de la noche del 2026-09-26 (DUEÑO en bloque; valores elegidos por la sesión)

> **Enmendada por ADR-52 (2026-09-27)** en las decisiones de modelos. Nota añadida el 2026-10-16 por ADR-61 §27.

**Origen.** Mensajes del dueño en la sesión interactiva del 2026-09-26, citados tal cual:
«DESBLOQUEA TODO, MI DESICIONES SON A TODO APROBADO!», «HAZLO TODO SI ESTA EN TUS MANOS»,
«PROCEDE Y ADEMAS DECIDE POR MI TODO ESTO» (sobre H.31, H.30, H.13/H.17, H.15, H.41 y H.16).
El dueño aprobó **en bloque**; **los valores concretos los eligió la sesión** y aquí se
dice cuál es cuál. Cualquiera se revierte con una línea del dueño.

**Límites que la aprobación no levanta** (prompt de control total v5, §2): no fusionar
`master` (ADR-45), no gastar dinero, no abrir cuentas, no publicar, no escribir datos de
personas reales. La única escritura en producción de la noche fue la de H.41, pedida por el
dueño por su nombre.

| # | Punto | Decisión y estado |
|---|---|---|
| a | Plan Free | 5 lecciones y 30 preguntas **nuevas** al día, reinicio a medianoche UTC; exentos los repasos FSRS, el placement y los exámenes. Detrás de `FREE_DAILY_QUOTA_ENABLED=false` hasta que abra el cobro (H.19/H.29): limitar para empujar a un plan que nadie puede comprar cierra el producto. El tutor sigue sin acceso en Free (`tutor.py`, `require_tier("plus")`). |
| b | Anuncios | No en la v1 (ATT de Apple, consentimiento, COPPA). Se revisa con ≥ 20K usuarios activos al mes. |
| c | Precio por plataforma | El mismo en web, iOS y Android. |
| d | Formato de lección (§25 de la evaluación) | En la **plantilla** de `LessonScreen` (secciones con icono accesible, `aria-hidden` en lo decorativo); no se reescribe el texto de las lecciones. |
| e | LICENSE | Código propietario («All rights reserved»); contenido educativo original **CC BY-NC-ND 4.0**, porque es lo que ya publican los Términos (§3.1) y un LICENSE no puede contradecirlos; el material de terceros conserva su licencia según `content/sources/index.json`. Hecho: `LICENSE` en la raíz. |
| f | LLM de respaldo | Proveedor compatible con OpenAI configurable por entorno; vacío = sin respaldo. |
| g | Emails de re-enganche | 3, 7 y 30 días de inactividad, baja en un clic (CAN-SPAM), flag apagado. |
| h | Certificaciones siguientes | Las 11 actuales ya incluyen Security+ (track42) y AZ-900/AI-900/DP-900 (track44–46). Siguientes, dentro de 37.10: **CCNA → LPIC-1 → CKA → GCP Associate Cloud Engineer**. *Reordenado por ADR-53 (2026-09-30): primero las que se examinan en español —GCP ACE, LPIC-1, AZ-104—; después CKA (sin español) y CCNA (idioma sin comprobar).* |
| i | Idiomas | ES y EN. El siguiente, pt-BR, solo con revisión nativa. |
| j | Analítica de producto (H.42) | **Revisada la misma noche:** la analítica ya es **propia** (`services/analytics.py` → tabla `analytics_events`, embudo registro→primer quiz→D1→D7 en el admin) y la landing promete «sin analítica de terceros» y no hay banner de consentimiento. Por eso **no se instala PostHog ni Mixpanel en el navegador**. Si hace falta un panel externo, PostHog entra solo como destino **desde el backend**, con la política de privacidad actualizada antes (fila H). |
| k | Errores (H.41) | **Sentry, ejecutado, solo en el backend** (en el navegador sería un origen de terceros con la CSP y la promesa de la landing en contra). Privacidad y DPA actualizados el mismo día. Proyecto `whetzy-backend` (org `whetzy`, región `de.sentry.io`) creado con el conector y `SENTRY_DSN` puesto en Railway. Deploy `f097361c` en `SUCCESS` con el log `Sentry initialised (env=production, traces_sample_rate=0.1)` (11:34 UTC). `send_default_pii=False`. El cambio de variable produjo ~20 s de 502 (11:34:31–11:34:41 UTC). El monitor de uptime de Sentry **no** se creó: puede consumir cuota de pago. |
| l | H.30 correo | Proveedor por defecto: **Resend** (el código ya lo soporta con solo `RESEND_API_KEY`). Crear la cuenta y la clave es del dueño. Mientras tanto, `bb59562`: en producción sin proveedor, `forgot-password` y `resend-verification` responden 503 `email_not_configured` y la pantalla lo dice, en vez de afirmar que el enlace se envió. |
| m | H.31 landing | **Ya resuelta**: la landing servida el 2026-09-26 no contiene testimonios ni «1.2M»; las tarjetas muestran afirmaciones comprobables («Cada pregunta cita su fuente»). |
| n | H.15 proxy de vite | **Ya resuelta**: el proxy apunta a `127.0.0.1:8000` y `pretest:e2e` (`scripts/check-e2e-target.mjs`) impide correr e2e contra producción. |
| o | H.13/H.17 GitHub Actions | GitHub → Settings → Billing: poner el **spending limit de Actions a $0** y corregir el método de pago si hay factura fallida. Solo el dueño puede. Mientras tanto, la puerta es local (`.githooks/pre-push` + `ci_local.sh`). |
| p | H.16 / 30.2 / 31.1 despliegue y staging | Se mantiene el despliegue automático desde `master` (ADR-45). Se aprueba **proteger `master`** (PR obligatorio, sin push directo; las fusiones del dueño y de Dependabot pasan por PR) — lo configura el dueño en GitHub → Settings → Branches. Se aprueba el **staging** de 31.1 (entorno Railway `staging` + preview de Pages); su alta cuesta dinero y la hace el dueño. Hasta entonces, la prueba de arranque local (Postgres 16, `start.sh` paso a paso) es la puerta obligatoria para `content/` y `backend/`. |

> **Enmienda a ADR-14 (2026-09-26).** Frase del dueño: «ACTUALIZALO PARA QUE USE LAS LLM QUE ME
> RECOMIENDAS TANTO EL MODELO PRINCIPAL COMO LOS SUBAGENTES». En las sesiones **arrancadas por el
> dueño**: hilo principal Opus 5.5 (effort high), subagentes Haiku 4.5 y Sonnet 5 solo para
> escribir en la lista de riesgo. ADR-14 sigue igual para las sesiones programadas.

> **Enmienda a ADR-50 y a CLAUDE.md §Modelos (2026-09-26, tarde; decisión de la sesión con la
> delegación del dueño).** **Autoría y revisión de contenido: Sonnet, no Haiku.** Haiku queda
> para lecturas, inventarios y diffs de solo lectura. Evidencia: en el piloto de lecciones de
> track28 (2026-09-26), 7 de 10 lecciones escritas por Haiku traían frases de relleno sin
> sentido, errores técnicos (un 302 presentado como redirección permanente) o fuentes que no
> respaldaban el texto, y un segundo lote no devolvió nada; en la sesión anterior, las tres
> reescrituras de distractores de track11 hechas por Haiku se rechazaron (relleno, opciones
> duplicadas, la correcta copiada en otra ranura en 51 preguntas). Sonnet tampoco es fiable
> solo: el reescritor Sonnet movió claves de ranura en track28 (4), track29 (6) y `mod3002`
> (52), por eso cada lote pasa por `check_key_drift.py`. Con Sonnet como autor, revisor y corrector,
> más la verificación propia con `scripts/content_qa/`, las lecciones de 18-20 y 26-30 y las
> 1.404 explicaciones de 39.29 entraron sin fallos de guarda. Coste mayor por fichero y
> aceptado: un banco con claves malas es peor que uno más corto.

## ADR-51 — Decisiones de la sesión del 2026-09-26 por la noche (delegación total del dueño; valores elegidos por la sesión)

**Contexto.** El dueño arrancó la sesión con el prompt de control total v6.1 («DESBLOQUEA TODO,
MI DESICIONES SON A TODO APROBADO!», «HAZLO TODO SI ESTA EN TUS MANOS») y se fue a dormir. Lo que
aprobó en bloque es ADR-50; lo que sigue son valores que eligió la sesión, cada uno con su motivo.

| # | Tema | Decisión de la sesión | Motivo |
|---|---|---|---|
| a | Rama | Se trabaja en `claude/gallant-tesla-fnzy1g` (la asignada a la sesión) con un *merge* de `claude/trusting-franklin-2wwmmr`; el PR nuevo (#34) contiene #33 | La sesión no puede empujar a otra rama sin permiso; un merge no reescribe historia (ADR-45) |
| b | 39.4 «pregunta nueva» | La primera respuesta del usuario a esa pregunta, hoy (UTC), en una sesión `study`. Repaso, placement y examen no gastan ni se bloquean | ADR-50a exime repasos FSRS, placement y exámenes; contar por respuesta (no por pregunta servida) evita gastar cupo con preguntas que el alumno no llegó a ver |
| c | 39.4 al agotarse | `POST /quiz/start` → 429 `{code: free_daily_quota, kind, limit, resets_at}`; `POST /quiz/answer` → `next_question: null` + `quota_reached: true` | El cliente ya trata `next_question: null` como fin de sesión («Ver resultados»); el 429 lleva cuándo se reinicia |
| d | 39.4 lecciones | Se cuentan solo con sesión iniciada (`get_optional_user`; un token malo = anónimo). Sin sesión la lección sigue pública | Cerrar las lecciones públicas rompería la landing y el SEO, y ADR-50a no lo pide. Limitación conocida: quien cierre sesión lee sin cupo. Antes de encender el flag falta el texto de la UI (ES/EN) |
| e | 39.28 alcance | La fila nombraba dos familias de coletillas; se amplía a la tercera (minada del banco: colas de 2-6 palabras en cientos de incorrectas y 0-2 correctas) y a «as the primary concept» (673 opciones EN que la guarda no veía) | Es el mismo defecto de generador; dejarlo fuera habría dado el track por limpio con la mitad de la coletilla dentro. La línea base se re-midió al alza porque la guarda ve más, no porque el banco empeorase |
| f | 39.28 método | Parches por pregunta (solo `options_es`/`options_en`), aplicados por script; nunca el fichero entero reescrito por un agente | Por construcción no cambian ids, claves, enunciados ni explicaciones; `check_only_fields` y `check_key_drift` lo confirman |
| g | Claves falsas encontradas | Se corrigen en su sitio con la doc oficial abierta (p. ej. `q220103001`: la duración **máxima** en el plan de consumo de Azure Functions es 10 min, no 5) | `content_loader` nunca borra preguntas: se arreglan sin renombrar ids |
| h | Tests que ya fallaban en `master` | OAuth (esperaban el token en la URL, el código usa cookies HttpOnly) y `ledger.py check` (55 problemas): se arreglan en este PR | «Correr la suite entera» no sirve de puerta si ya está roja |
| i | Capturas de 39.5 | Van a `frontend/test-results/` (ignorado) y al informe, no al repo | Límite duro: sin binarios en el repo |

## ADR-52 — Política de modelos del dueño (DUEÑO, 2026-09-27; sustituye la línea de modelos de ADR-50 y su enmienda del 2026-09-26)

> **Enmendada por ADR-59 el 2026-10-03:** la autoría de contenido para el alumno la escribe
> **Sonnet 5**, no Haiku 4.5. Se mantienen el piloto de 10 ítems con su umbral de 3/10 y el
> resto de la tabla. La fila «Autoría masiva… Haiku 4.5» de abajo es histórica.

**Decisión del dueño (literal, 2026-09-27):**

```
Hilo principal interactivo (tú aquí):  Sonnet 5   → −33% vs ahora, mejor cutoff
Subagentes de autoría masiva:          Haiku 4.5  → sin cambio (ya es el más barato)
  + Batch API para fillers:            Haiku 4.5  → −50% adicional por lote
Revisor de calidad en Workflow:        Sonnet 5   → −33% vs Sonnet 4.6
Sesiones autónomas programadas:        Haiku 4.5  → ADR-14 ya lo manda

Fable 5.1 y Opus 4.x: no usar para Whetzy.
  Fable = razonamiento largo; no es el cuello de botella aquí.
  Opus 4.x = legacy más caro que Sonnet 5 con peor conocimiento.
```

**Cómo lo aplica el repo:**

| Papel | Modelo | Notas |
|---|---|---|
| Hilo principal de una sesión interactiva | **Sonnet 5** | Lo fija el dueño al arrancar la sesión; una sesión no puede cambiar su propio modelo. Sustituye «hilo Opus 5.5 effort high» de ADR-50 |
| Autoría masiva de contenido (lecciones, preguntas, distractores, explicaciones) | **Haiku 4.5** | `Workflow` con `model: "haiku"` para el escritor |
| Revisor de calidad y corrector en `Workflow` | **Sonnet 5** | Revisión adversaria **completa** (no por muestreo) de todo lo que escribe Haiku, más `scripts/content_qa/` y la puerta de `CATALOGO_MAESTRO.md` §7 |
| Worker que escribe en la lista de riesgo (`PROTOCOLO_VERIFICACION.md` §2) | **Sonnet 5** | La tabla del dueño no lo nombra; la sesión lo asimila al papel de «revisor de calidad» (es código de riesgo, no autoría masiva) |
| Lecturas, inventarios, diffs, verificador §7 de tareas que no son contenido | **Haiku 4.5** | Sin cambio |
| Sesiones autónomas programadas | **Haiku 4.5** en los workers | ADR-14 tal cual: workers Haiku; el hilo, el que fije `settings.json` hasta que el dueño lo cambie |
| Fable (cualquier versión) y Opus 4.x | **Prohibidos** en cualquier papel | Opus 5.5 tampoco tiene papel: el hilo interactivo pasa a Sonnet 5 |

**Riesgo que la sesión deja escrito (no cambia la decisión):** la enmienda a ADR-50 del
2026-09-26 pasó la autoría a Sonnet por evidencia medida, no por preferencia: en el piloto de
track28, 7 de 10 lecciones escritas por Haiku traían relleno, errores técnicos o fuentes que no
casaban, y un lote volvió vacío (RUNBOOK, «Contenido reescrito por agentes»). Con Haiku de
escritor, el revisor Sonnet 5 debe esperar más rechazos por lote. Mitigación que aplica la
sesión: el primer bloque de Haiku va como piloto de 10 ítems con revisión completa; si más de 3
de 10 salen con problema `blocker` o `major`, se para y se anota en el ledger para que el dueño
decida, sin volver a Sonnet por cuenta propia.

**Batch API:** ningún código del repo llama a la API de Anthropic (búsqueda del 2026-09-27 de
`anthropic` y `claude-` en `*.py`, `*.ts`, `*.toml`, `*.txt` y `*.json` fuera de `content/`
y `node_modules`: 0 resultados). Un lote por Batch API necesita un script nuevo y una clave de
API con gasto, es decir, una cuenta y un secreto: queda en la cola humana (H.48) hasta que el
dueño ponga la clave. Hasta entonces los rellenos van por `Workflow` sin descuento de lote.

**Cifras:** los porcentajes de ahorro son del dueño; la sesión no los ha comprobado.

---

## ADR-53 — Plan del catálogo por cobertura: suelo competitivo, ideal por temario, simulacros reservados y prioridad por demanda (DUEÑO, 2026-09-30; cifras elegidas por la sesión con fuentes; sustituye la meta de volumen de ADR-46)

> **Sustituida en su suelo e ideal por ADR-54 (2026-10-01).** `scripts/metas_adr53.json` se llama
> desde entonces `scripts/metas_catalogo.json`. Lo que sigue es histórico.

**Origen.** El 2026-09-29 el dueño preguntó si la meta de ADR-46 (≥ 50 cursos × 42 tracks
= 8.400 skills · 126.000 preguntas) estaba sobredimensionada frente a la competencia directa, y
el 2026-09-30 pidió investigar en internet las métricas ideales «sin dejar nada por fuera» y
rehacer el plan y **todos** los documentos sobre ellas. La sesión investigó con 4 agentes
(≈ 150 fuentes) y **descargó y leyó ella misma** cada cifra en la que se apoya esta decisión
(tabla de evidencia abajo; lo que solo leyó un agente se marca). Los números de las metas son
elección de la sesión sobre esa evidencia; el dueño manda cambiarlos.

**Qué falla en ADR-46.** No el número de preguntas por skill (15, ya cumplido) sino **200
skills por track**, el doble de cualquier temario de referencia (mediana de 56 roadmaps de
roadmap.sh ≈ 113 nodos; Python 87), la unidad «curso» (en Whetzy es un módulo de 4 skills; en
Platzi o Boot.dev es un curso de horas) y una lista fija de 42 tracks sin medida de demanda.

**Decisión:**

1. **Unidad de medida: la skill** (componente de conocimiento). «Curso = módulo» sigue solo
   como unidad de presentación en la web (`frontend/src/lib/catalog.ts`); no es meta.
2. **Suelo por track de aprendizaje** (lo que ya compite): **50 skills · 800 preguntas
   (≥ 16 por skill) · 1 lección por skill · 1 término de glosario por skill · ≥ 15 %
   ejecutable donde el navegador ejecute** (regla de ADR-9 sin cambios) · guarda 37.0 en verde.
   Equivale a unas 15–20 h de estudio, la mediana de un curso de Boot.dev (20 h).
3. **Ideal por track (cobertura):** tantas skills como **nodos del temario de referencia
   asignados al track** (roadmap.sh, nodos `topic` + `subtopic` del JSON público), nunca menos
   que el suelo; **20 preguntas por skill** (15 si es de recordar un dato, 25 si es de
   procedimiento o ejecutable; un generador parametrizado cuenta por sus variantes); 1 lección
   de 6–10 min por skill. Los denominadores viven en `scripts/metas_adr53.json` (URL y fecha
   por cifra). Un track sin temario de referencia tiene el suelo como ideal hasta que 37.1 lo
   fije. Un roadmap compartido se reparte entre tracks sin contarse dos veces.
4. **Certificaciones:**
   - *Suelo:* 100 % de los objetivos oficiales con ≥ 1 skill cada uno · ≥ 15 preguntas de
     práctica por skill · **banco de simulacro reservado de 6 × la longitud del examen**,
     marcado `"pool": "simulacro"`, que **no** sale en práctica ni repaso · formato del
     simulacro = el que publica el proveedor (URL y fecha).
   - *Ideal:* 2 skills por objetivo · 20 preguntas por skill · el mismo banco reservado.
   - Hoy el simulacro saca sus preguntas del mismo banco que la práctica
     (`backend/app/services/mock_exam.py:110-136`): la nota mide en parte memoria. Es la
     primera obra de esta ADR.
5. **Qué tracks existen: los que tengan demanda medida**, no una lista fija. Nivel por uso
   en Stack Overflow Developer Survey 2025 (All Respondents): **A ≥ 25 %**, **B 10–25 %**,
   **C < 10 % o sin medida**. Los tracks ya construidos se quedan. Los nuevos llegan al suelo
   en orden A → B; los C solo cuando todos los A y B estén en el suelo. Tabla por track en
   `scripts/metas_adr53.json` (45 filas: los 42 del mapa anterior + PHP, Ruby y R).
6. **Orden de ejecución** (serie 37 del ledger):
   - **Fase 0:** banco de simulacro reservado (4), formatos de examen corregidos (AIF-C01,
     MLA-C01 y los tres de Microsoft) y métricas de producto instrumentadas (8).
   - **Fase 1:** las 11 certificaciones al suelo.
   - **Fase 2:** los 24 tracks construidos al suelo (A primero), y track24/25 reconstruidos.
   - **Fase 3:** tracks nuevos A (Java, C#, TypeScript) y B (móvil, Go, Rust, C/C++, SRE,
     PowerShell, PHP) al suelo.
   - **Fase 4:** el ideal, por nivel de demanda; después, los tracks C.
   - **Certificaciones nuevas:** primero las que se examinan en español (GCP Associate Cloud
     Engineer, LPIC-1, AZ-104; comprobado el 2026-09-30), después CKA/CKAD (solo inglés, chino
     y japonés) y CCNA (idioma sin comprobar).
7. **Se mantiene de ADR-46:** el corpus abierto fuera del repo (§4–5), la guarda de diversidad
   37.0 antes de cualquier pregunta nueva (§6) y las fuentes de ADR-11. **Se va:** «todos los
   tracks de la industria», «≥ 50 cursos por track», 200 skills · 3.000 preguntas · 200
   lecciones · ≥ 400 términos por track, y las ≈ 240 sesiones.
8. **Métricas de producto con suelo** (el contenido no es el cuello de botella: un catálogo
   perfecto con la retención media de educación fracasa). Es el **mínimo**, no la aspiración:
   las metas a 12 meses de ADR-32 (D30 > 10 %, conversión > 4 %, completion > 50 %) siguen
   por encima; la cohorte beta de H.10 tiene las suyas (D1 ≥ 40 %, D7 ≥ 20 %).

   | Métrica | Suelo | Referencia comprobada |
   |---|---|---|
   | D1 | ≥ 15 % | Education D1 13,93 % Android / 14,59 % iOS (AppsFlyer) |
   | D7 | ≥ 7 % | umbral de cuartil superior de Amplitude (lectura de agente, sin reproducir) |
   | D30 | ≥ 4 % | Education D30 2,69 % / 3,23 % (AppsFlyer); 2 % (Business of Apps) |
   | Conversión a pago a D35 | ≥ 2,1 %, meta 3 % | freemium, mediana 2,1 %; Education iOS 3,1 % (RevenueCat 2026) |
   | Terminan el track entre quienes pagan | 40–55 % | edX: 46 % de los verificados, 3,13 % de todos (2017-18) |
   | Alumnos de pago con ≥ 30 min/semana | ≥ 25 % (hipótesis) | Khan Academy: 30+ min/semana ↔ ~20 % más ganancia (correlación) |
   | CURR (vuelven mañana los activos de la semana) | medirla desde el día 1 | Duolingo: 84 % (Q2 2026) |
   | Calibración del simulacro frente al examen real | publicarla siempre con n | nadie en el mercado publica una auditada |

**Evidencia** (descargada y leída por la sesión el 2026-09-30 salvo donde se indica):

| Qué | Cifra | Fuente |
|---|---|---|
| Práctica para dominar una skill | «about seven opportunities per component of knowledge»; mediana 7,24, media 12,27 | Koedinger et al. 2023, PNAS (texto completo en Europe PMC, PMC10068755) |
| Ítems por skill en un sistema real | «three in a row» para dominar, máximo 10 por sesión, «between 20-100 practice problems» por skill | assistments.org, Skill Builders |
| Banco para simulacros | «six to eight linear tests»; «about 12 times the length» del examen | Stocking 1994 (ETS RR-94-05); Way 2006 (Pearson) |
| Retención objetivo del repaso | «The default is 90%» | docs.ankiweb.net (FSRS) |
| Repasos por ítem al año | ≈ 9–10 a retención 0,90 | simulación de un agente con py-fsrs 6.3.2; **sin reproducir** |
| Tamaño de un temario | python 87 · sql 113 · backend 155 · cyber-security 301 · docker 57 (56 roadmaps contados) | `https://roadmap.sh/<slug>.json` |
| Objetivos por examen | CLF-C02 19 · SAA-C03 14 · AIF-C01 14 · MLA-C01 12 · PCEP 13 · PCAP 21 · ISC2 CC 19 · AZ-900 11 · AI-900 11 · AI-901 7 · DP-900 11 | guías oficiales de AWS, Python Institute, ISC2 y Microsoft Learn |
| Formato AIF-C01 | «65 questions», 90 min, 15 sin puntuar | aws.amazon.com y guía oficial (el repo dice 85 y 120: fila 37.19) |
| Competencia | Boot.dev 51 cursos · 2.823 lecciones · 1.053 h, mediana 20 h por curso; Pocket Prep ISC2 CC 800 preguntas; Kodree 42 tarjetas de curso, 687 lecciones, 2.559 tareas; Exercism 83 lenguajes, Python 146 ejercicios | boot.dev/courses, pocketprep.com, kodree.com, exercism.org |
| Demanda | JavaScript 66 % · SQL 58,6 % · Python 57,9 % · Bash 48,7 % · TypeScript 43,6 % · Java 29,4 % · C# 27,8 % · C++ 23,5 % · PowerShell 23,2 % · PHP 18,9 % · Go 16,4 % · Rust 14,8 % · Kotlin 10,8 % · Ruby 6,4 % · R 4,9 %; Docker 71,1 % · AWS 43,3 % · Kubernetes 28,5 % · Azure 26,3 % · GCP 24,6 % · Terraform 17,8 % · Prometheus 11,8 % | survey.stackoverflow.co/2025/technology |
| Examen en español | GCP ACE, LPIC-1, AZ-104, AIF-C01 sí; CKA/CKAD/CKS no | páginas de Google Cloud, LPI, Microsoft Learn, Linux Foundation, AWS |

**Cifras a fecha** (`python scripts/catalog_coverage.py`, 2026-09-30):

- Tracks del plan 45 · construidos 24 · en el suelo 1 (track01).
- Suelo: skills 525/2.250 (23,3 %) · preguntas 8.313/36.000 (23,1 %).
- Ideal: skills 525/4.819 (10,9 %) · preguntas 8.380/96.380 (8,7 %).
- Certificaciones: práctica al suelo 1.926/2.175 (88,6 %), al ideal 2.309/5.800 (39,8 %);
  banco reservado 0/3.120 (0 %); Security+ sin objetivos contados y los tres de Microsoft
  sin longitud de examen publicada.
- Ritmo: a 518 preguntas verificadas por sesión (único dato medido, sesión 18.4), el suelo
  pide ≈ 60 sesiones (27.687 preguntas de tracks + 249 de práctica de certificación + 3.120
  reservadas = 31.056) y el ideal ≈ 183 (88.000 + 3.491 + 3.120 = 94.611). Es un orden de
  magnitud, no un plan de fechas.

**Límites que la sesión deja escritos:**
- Koedinger mide matemáticas, ciencias e idiomas, no programación: aplicarlo aquí es una
  extrapolación.
- «1 nodo de roadmap ≈ 1 skill» se calibra con un solo dato (Python: 87 nodos, 100 skills en
  track01–03). 37.1 lo sustituye por el mapa skill → nodo.
- Ningún estudio fija un «número ideal de tracks»; por eso manda la demanda medida.
- Glosario de 1 término por skill y lección de 6–10 min son elección de la sesión con
  evidencia débil (Guo 2014 mide enganche en vídeo, no aprendizaje).
- La conversión Education y los datos de retención son medianas de terceros, no de Whetzy:
  se recalibran con la primera cohorte (H.10).

**Consecuencias:** la serie 37 del ledger se reescribe sobre esta ADR y absorbe la serie 25;
`CATALOGO_MAESTRO.md` cambia de meta y de tabla de competencia; el teardown suma §14; ADR-25 y
ADR-46 llevan la línea «Sustituida»; la fila h de ADR-50 cambia de orden de certificaciones;
`scripts/catalog_coverage.py` + `backend/tests/test_cobertura_plan.py` mantienen el plan y el
catálogo en el mismo mundo; `check_docs.py` impide que un documento vivo vuelva a dar la meta
de ADR-46 como vigente.

## ADR-54 — Catálogo uniforme 32 × 10 (2026-10-01, decisión del dueño). Sustituye el suelo y el ideal de ADR-53.

> **Punto 7 (orden) enmendado por ADR-59 el 2026-10-03:** el contenido nuevo ya no espera al
> piloto (31.8) y se produce en paralelo, en el orden de `docs/PLAN_CONTENIDO.md`. Las metas
> no cambian.

**Origen.** Prompt del dueño del 2026-10-01 («lanzamiento piloto + ADR-54»), que aprueba esta
decisión tal como se escribe aquí. ADR-53 pedía ≈ 31.056 preguntas solo para su suelo
(≈ 60 sesiones) y un «ideal por temario» de ≈ 94.611, antes de tener un solo usuario real.

**Decisión:**

1. **Track de aprendizaje, forma única:** 32 skills (8 módulos × 4) · 10 preguntas por skill
   (= 320 por track), ≥ 3 de ellas ejecutables o interactivas donde el navegador ejecute
   (Python, SQL, JS; exento con razón escrita en otro caso) · 1 lección por skill · 1 término
   por skill.
2. **roadmap.sh deja de fijar cantidades:** solo sirve para elegir QUÉ 32 skills entran. Se
   elimina el «ideal por temario».
3. **Nada se borra:** un track por encima de 32 skills o de 10 preguntas por skill conserva
   lo que tiene.
4. **Certificación, regla única:** 100 % de objetivos oficiales cubiertos · práctica
   ≥ máx(300, 3 × preguntas del examen) · banco reservado de simulacro = 2 × preguntas del
   examen (`pool: "simulacro"`), en vez de 6 ×. Examen sin número de preguntas publicado:
   reservadas «pendiente», con la nota de por qué; nunca un número inventado.
5. **Tracks nuevos:** solo por la demanda medida de ADR-53 (niveles A/B/C), con la misma forma.
6. **Se mantiene de ADR-53:** niveles de demanda, mecanismo del banco reservado (37.18) y
   suelos de métricas de producto (vetados hasta ≥ 100 registrados reales, 31.5).
7. **Orden:** ningún contenido antes del piloto (`LANZAMIENTO_PILOTO.md`); después, primero
   los tracks que usen los pilotos.

**Qué cuenta como ejecutable** (elección de la sesión, escrita en `scripts/metas_catalogo.json`):
`fill_blank_exec`, `fix_bug`, `sql_exec`, `js_exec` y `code_output` (la UI ofrece «▶ Ejecutar
para verificar»). `fill_blank` no: se corrige comparando texto. Un track sin preguntas
ejecutables ni exención escrita sale «sin medir»; hoy son 11 (track18-23 y 26-30).

**Evidencia** (leída por la sesión del 2026-09-30, no releída hoy: **[Likely]**):
`CATALOGO_MAESTRO.md` §8 — Kodree 687 lecciones / 2.559 tareas; Boot.dev mediana de 51
lecciones y 20 h por curso; Exercism Python 146 ejercicios; Pocket Prep ISC2 CC 800
preguntas; Tutorials Dojo / Udemy 390 preguntas por examen AWS (lectura de agente, Udemy
devolvió 403). Mediana de ≈ 7 oportunidades de práctica por componente de conocimiento
(Koedinger et al. 2023, PNAS), citada en ADR-53: 10 preguntas por skill la cubren con margen.

**Cifras** (`python scripts/catalog_coverage.py` sobre `master` `80cd3ad`, 2026-10-01; 24
tracks construidos, 11 certificaciones):

| Qué falta | ADR-54 |
|---|---|
| Skills en tracks construidos | +261 |
| Lecciones | +261 |
| Términos de glosario | +266 |
| Preguntas en tracks | +2.610 |
| Práctica de certificación | +907 |
| Reservadas de simulacro (sin AZ-900, AI-900 y DP-900: sin longitud publicada) | +1.040 |
| **Total de preguntas** | **4.557 ≈ 9 sesiones** a 518/sesión (estimación) |

Frente a 31.056 preguntas (≈ 60 sesiones) del suelo de ADR-53. La cifra de referencia del
prompt (+867 de práctica de certificación, ≈ 4.500 en total) se calculó sobre `e83bf63`,
antes de fusionar el PR #34: con el mismo script sobre ese commit sale 867 exacto. El #34
retiró 45 preguntas de relleno de track43 y sumó 5 a AZ-900; neto, +40.

**Límites que se dejan escritos:**
- No supera a Boot.dev en horas de lección ni a Pocket Prep en volumen de ISC2 CC. Si CC pasa
  a prioridad, ≈ +250 solo ahí (800 − 353 de práctica − 200 reservadas = 247).
- Compite en práctica adaptativa, ES/EN nativo y ejecución en el navegador.
- La cobertura de objetivos de certificación se mide con un proxy (una skill por objetivo):
  no hay mapa objetivo → skill. Security+ (SY0-701) sigue sin objetivos contados.
- El ritmo de 518 preguntas por sesión es el único dato medido (sesión 18.4); la estimación
  de sesiones es un orden de magnitud.

**Consecuencias:** `scripts/metas_adr53.json` → `scripts/metas_catalogo.json`;
`scripts/catalog_coverage.py` mide la forma 32 × 10 y la regla de certificación;
`backend/tests/test_cobertura_plan.py` tiene un test por regla, cada uno mutado a rojo. La
propagación a los documentos vivos y la guarda de `check_docs.py` van en el PR siguiente.

## ADR-55 — Fuente legal canónica: lo publicado (2026-10-01; el dueño lo delegó en la sesión: «investiga, asume los roles que debas»)

**Origen.** Había cuatro sitios con textos legales y la web solo usaba uno: las claves i18n
`legal.*` que pinta `LegalScreen.tsx` (whetzy.com/privacy, /terms, /refund); `docs/legal/`
(borradores largos ES/EN, «NO debe utilizarse en producción»); `legal/` en la raíz (otra
versión, bilingüe en un fichero); y `content/legal/` (textos comerciales que ningún código
carga). Las copias ya divergían: los borradores daban Stripe como procesador cuando el dueño
lo descartó (H.29), el de reembolsos prometía «14 días de prueba gratis» que no existen y
todos dejaban `[ENTIDAD LEGAL PENDIENTE]`.

**Decisión.**

1. **Manda lo publicado.** Privacidad, términos y reembolsos son las claves i18n `legal.*`
   en ES y EN. Es lo que el usuario ve y acepta, y lo que ya vigilaban las guardas
   (`check_legal_facts.py`, paridad i18n). Cambiar una política es cambiar esas claves.
2. **Una sola carpeta para lo demás: `docs/legal/`.** Allí quedan los borradores que la app
   aún no publica (aviso de IA, DPA, marcas), los textos comerciales que venían de
   `content/legal/` y los instrumentos internos que venían de `legal/`.
3. **Los borradores largos se archivan** en `docs/archive/legal-borradores/`, como material
   para la revisión profesional (H.20). No mandan.
4. **Guardas.** `check_legal_facts.py` [5b] falla si vuelve una copia de privacidad, términos,
   reembolsos o cookies a `docs/legal/`. [1] aplica las afirmaciones prohibidas también al
   texto publicado. [1b] exige que la política publicada nombre a cada procesador que el código
   usa (Paddle, Groq, Resend, Sentry), comprobado por contenido del fichero y no solo por su
   existencia.
5. **Lo publicado se completa con lo que exige el art. 13 RGPD y faltaba en pantalla:**
   - quién trata los datos (Railway, Cloudflare, Groq, Resend, Sentry, Paddle, verificados en
     el código y en el log de producción del 2026-10-01);
   - que algunos tratan datos fuera del EEE, y cómo pedir sus garantías;
   - el derecho a reclamar ante la autoridad de control, cookies y menores. Estas tres claves
     existían en i18n pero ningún componente las pintaba.

**Pendiente del dueño** (no lo resuelve una sesión):
- el nombre legal del titular, para identificar al responsable del tratamiento y a la parte
  de los Términos;
- confirmar con cada proveedor fuera del EEE la garantía de la transferencia, por ejemplo con
  cláusulas contractuales tipo;
- la revisión profesional (H.20).

## ADR-56 — Fin de la pausa de sesiones (DUEÑO, 2026-10-01)

**Origen.** El dueño, preguntado en sesión «¿Se acabó la pausa?», respondió «YES». La pausa
(31.7, `CIERRE_2026-09-30.md`) mandaba a toda sesión sin instrucciones explícitas parar y no
ejecutar `ORCHESTRATOR.md`.

**Decisión.** La pausa queda levantada. Se mantienen:
- rama + PR por oleada, y `master` solo lo fusiona el dueño (ADR-45);
- la política de modelos (ADR-52);
- la dieta de contexto de `CLAUDE.md`.

`CIERRE_2026-09-30.md` sigue vivo como registro y por sus §2 (scorecard) y §7 (trampas del
entorno). `check_docs.py` [11] invierte su regla: con la pausa levantada falla si `CLAUDE.md`,
`ORCHESTRATOR.md` o `docs/README.md` siguen mandando parar.

## ADR-57 — Referidos abiertos ya, sin esperar al «cuándo» de ADR-35 (DUEÑO, 2026-10-01)

**Origen.** ADR-35 abre el programa «después de la Serie 24 y con retención base medida».
Ninguna de las dos cosas está hecha: la Serie 24 va 1/9 y la retención la mide la cohorte de
H.10, que está HUMAN-BLOCKED. Mientras tanto, nada activaba ni abonaba un referido:
`activate_referral` y `credit_matured_referrals` solo los llamaban los tests. Preguntado con
las cuatro opciones (apagado, completo, solo créditos, eliminar), el dueño eligió **cablearlo
completo ya**.

**Decisión.** Se cablea el programa de ECONOMIA.md §3 tal cual, salvo el «cuándo»:
- Activación con las cuatro condiciones del §3.1. El job `referral_program_loop` corre cada 6 h
  y un solo worker a la vez (advisory lock).
- Abono 7 días después: 300 créditos por activación, con tope de 10 al mes.
- Escalera acumulativa: al 3.º, 1 mes de Pro; al 10.º, 6 meses de Pro Max (la certificación
  sigue HUMAN-BLOCKED, ADR-15); al 25.º, la insignia «Embajador».
- 200 créditos de bienvenida al referido.
- Pausa manual (`REFERRALS_PAUSED`) y automática si el fraude supera el 5 % dos semanas
  seguidas.

**Lecturas de la sesión** (ninguna está en ADR-35 y todas se revierten sin migración):
1. **«Completar el diagnóstico».** El onboarding solo manda a la prueba de nivel a quien ya
   programa (`onboarding_experience` ≥ 1). Para esos cuenta la prueba terminada; para quien
   empieza de cero, el propio onboarding. Exigir la prueba a todos dejaría fuera a cada
   principiante.
2. **«Terminar el primer módulo»** usa la regla con la que la app pinta un módulo
   «completado»: la media de dominio de sus skills alcanza `min_mastery_to_unlock`. No es el
   «BKT ≥ 0,8 en todas» de ECONOMIA §2.2, que ninguna pantalla usa.
3. **«Mantiene una racha de 3 días»** se lee como `max_streak` ≥ 3, es decir, la ha
   alcanzado. El job corre cada 6 h y una racha que se rompe entre dos vueltas no debe borrar
   el mérito.
4. **El tiempo de plan ganado va en columnas propias** (`users.granted_tier`,
   `granted_tier_expires_at`), no en las de suscripción, que reescriben los webhooks de
   Paddle, Stripe y RevenueCat. `user_meets_tier` toma el mayor de los dos mientras estén en
   fecha. En `/auth/me`, `is_premium` sigue siendo solo el plan de pago: el checkout lo usa
   para decir «ya tienes suscripción» y para dar por llegado un pago. El plan ganado sale
   aparte (`granted_tier`, `granted_tier_expires_at`); el frontend junta los dos para
   desbloquear, y Yo dice cuál es y hasta cuándo.
5. **El email verificado se exige al activar, no al registrar el código** (§3.5 ya lo decía
   así). Exigirlo al registrar perdía el referido de todo el que no entraba con OAuth: el
   onboarding llama antes de que nadie abra el correo.

**Sin cablear, y por qué:**
- **Dispositivo/IP (1 activación cada 30 días).** El código existe, pero el frontend no manda
  `X-Device-Fingerprint` y la política de privacidad publicada (ADR-55) no declara ese
  tratamiento. Encenderlo exige primero declararlo en `legal.privacy*` ES/EN.
- **Clawback.** No hay flujo de baneo ni de «fraude confirmado» que lo dispare. Un referido
  cuya cuenta se borra antes del abono queda `rejected` y no se paga.
- **El acceso anticipado del hito 25** no existe como programa.

## ADR-58 — Los créditos no compran simulacros ni cursos: el acceso lo da el plan; política de privacidad con IP y navegador (DUEÑO, 2026-10-02)

**Decisión del dueño (2026-10-02):** «el simulacro y los cursos no se pagan con créditos, solo
dependen del tipo de suscripción».

- **Créditos.** Quedan fuera de los sumideros de ECONOMIA §2.3 el simulacro (500) y el curso del
  marketplace (≥ 1.000). Los créditos siguen comprando el comodín de racha y el informe de dominio.
  Hoy el simulacro va en todos los planes publicados, Free incluido (`landing.planFree.perks[4]`).
- **Cursos del marketplace.** Siguen con precio propio (`price_cents`) y reparto 80/20 por venta
  (ADR-41): el dueño aclaró el mismo día que la decisión es solo «no con créditos», no que los
  cursos vayan incluidos en un plan. ADR-41 no cambia.
- **Privacidad.** El texto de IP y navegador de los inicios de sesión se publica como final
  (`legal.privacyL13`, `privacyL14`, `privacyRetentionSecurity`, `privacyUpdated`), sujeto a la
  revisión legal (H.20). Para que sea verdad, `periodic_jobs_loop` borra a los 90 días
  `login_attempts`, `audit_log` y las sesiones sin actividad, y a los 30 las huellas del antifraude.
  **El antifraude por huella de dispositivo sigue apagado:** la huella (pantalla, zona horaria,
  idioma) puede caer en el art. 5(3) de ePrivacy y exigir consentimiento; lo decide la revisión
  legal antes de encenderlo (`docs/legal/antifraud-legal-basis.md`).

## ADR-59 — Autoría de contenido: Sonnet 5 escribe desde la fuente, por `Workflow`, en paralelo al piloto (DUEÑO, 2026-10-03; enmienda la fila de autoría de ADR-52 y el punto 7 de ADR-54)

**Origen.** El 2026-10-03 la sesión 2 paró la serie 37 porque el volumen pendiente (≈ 4.557
preguntas, ADR-54) no se escribe a mano. El dueño respondió en la sesión de coordinación a tres
preguntas cerradas: «¿Workflow para la autoría masiva?» → **Sí, autorizado**; «¿qué modelo
escribe?» → **Solo Sonnet**; «¿el contenido puede ir antes de cerrar el piloto con alumnos
(31.8)?» → **Sí, adelantarlo**.

**Decisión.**
1. **La autoría masiva de contenido va por `Workflow`**, con el método de
   `docs/PLAN_CONTENIDO.md`. Ninguna pregunta se escribe de memoria: cada una sale de un
   fragmento de una fuente marcada `reusar` en `content/sources/index.json` y cita esa URL en
   `source`.
2. **Escribe Sonnet 5.** El escritor, el revisor (revisión adversaria completa contra el
   fragmento) y el corrector son Sonnet 5. Haiku 4.5 sigue solo para lecturas, inventarios y
   diffs (ADR-52).
3. **Piloto antes de escalar.** El primer bloque son 10 ítems con revisión completa. Si más de
   3 de 10 salen con problema `blocker` o `major`, se para y decide el dueño (umbral de ADR-52).
4. **Orden.** El contenido corre en paralelo al piloto con alumnos (31.8). El orden es 37.10
   (MLA-C01 y las tres de Microsoft), luego 37.6 (lista A), luego 39.8.
5. **Un solo motor.** La producción nueva la lleva la sesión coordinadora. La sesión de
   contenido (S2) cierra sus PRs en curso y no empieza autoría nueva. Un track por rama y por PR,
   y se fusionan de uno en uno.

**Evidencia.**
- Piloto Haiku de track28 (2026-09-26): 7 de 10 lecciones con relleno, errores técnicos o
  fuentes que no casaban (ADR-52, «Riesgo»).
- Piloto Haiku de 39.37 (track20, `STATUS.md`): en la ronda 1, `correct_index` era siempre 0;
  en la ronda 2, 6 de 10 eran redundantes. Las dos superan el umbral. Con Sonnet como autor,
  autorizado por el dueño, 39.37 quedó DONE.

**Consecuencias:**
- `CLAUDE.md` («Modelos»), `CATALOGO_MAESTRO.md` §6, §7 y §10, `PROTOCOLO_VERIFICACION.md` §2,
  `ORCHESTRATOR.md`, `RUNBOOK.md` y el ledger (cabecera de la serie 37, fila 37.25) cambian
  «escritor Haiku» por «escritor Sonnet» y quitan «nada antes del piloto».
- La enmienda de ADR-52 que `RUNBOOK.md` §D dejaba pendiente de firma queda firmada aquí.
- Sonnet 5 cuesta más por token que Haiku 4.5. El coste por pregunta aceptada no se conoce: lo
  mide el piloto antes de escalar, y la cifra se anota en `PLAN_CONTENIDO.md`.

**Fuentes `cita` (dueño, 2026-10-03, misma sesión).** Para las certificaciones de AWS (track43
MLA-C01 y track11 AIF-C01), cuya documentación no es reutilizable (`CATALOGO_MAESTRO.md` §2.1:
«docs propietarias … se citan, nunca se copian»), el dueño eligió **redactar original con cita**:
el escritor recibe el fragmento de la doc oficial como base de hechos, escribe con sus palabras
sin copiar frases, y `source` enlaza la URL de `docs.aws.amazon.com`. El revisor añade un
criterio: copiar más de 8 palabras seguidas del fragmento es `major`. El fragmento se guarda solo
como evidencia de la revisión y nunca entra en el banco. Es el camino que §2.1 ya fija para
cualquier fuente («Los hechos son libres; la redacción no»); esta línea lo vuelve explícito para
la producción por `Workflow`.

## ADR-60 — Decisiones de producto del 2026-10-10: Knowledge/Retention/Readiness, principio rector y Career Path (DUEÑO)

**Origen.** Cuatro documentos de visión de producto revisados en la sesión del 2026-10-10.
El dueño confirmó que los hallazgos técnicos de la auditoría (Olas 0–3) ya están suficientemente
cubiertos y que no hacen falta más auditorías; lo que falta son tres decisiones de producto que
impidan desviaciones en las olas en curso.

---

### UX-DEC-01 — Knowledge, Retention y Readiness son conceptos distintos; ninguno es un porcentaje hasta que el modelo esté calibrado

**Definiciones canónicas:**
- **Knowledge** — evidencia de que el usuario puede responder correctamente un conocimiento o
  habilidad (fuente: BKT `p_known`, Elo, respuestas correctas recientes).
- **Retention** — evidencia de que puede recuperarlo después de un intervalo de tiempo (fuente:
  FSRS `stability`, tasa de acierto en repaso diferido).
- **Readiness** — evidencia disponible respecto a un objetivo concreto, por ejemplo una
  certificación (fuente: cobertura de skills + `p_known` promedio ponderado por peso del examen).

**Regla de presentación:** mientras los modelos no estén calibrados, la interfaz presenta estados
cualitativos con su evidencia:
- *Fuerte* (evidencia sólida y reciente)
- *En desarrollo* (evidencia parcial o antigua)
- *Evidencia insuficiente* (< 7 respuestas en el módulo o sin repaso diferido)

No se muestran porcentajes hasta que un estudio de calibración externo valide que los números del
modelo corresponden a rendimiento real (Ola 5, serie D7).

**Qué prohíbe:** mostrar `Knowledge: 84 %` o `Readiness: 72 %` antes de esa calibración.

**Enmienda del dueño (2026-10-18).** *Fuerte* por skill exige ≥ 7 respuestas, `p_known` ≥ 0,95
**y** aciertos/respuestas ≥ 0,7 (`frontend/src/lib/evidenceBand.ts`). BKT pesa lo último: con los
parámetros por defecto, tres aciertos seguidos tras fallos llevan `p_known` de ~0,23 a ~0,97, y en
local se vio «Fuerte — 10 respuestas · 4 aciertos». Los parámetros del motor no se tocan sin datos
de calibración (`backend/tests/unit/test_engine_bkt.py::TestRecencyOverAccuracy`).

---

### PRODUCT-PRINCIPLE-01 — El algoritmo navega al usuario hacia su siguiente acción relevante

Whetzy es un sistema adaptativo, no un dashboard. La pregunta principal de la interfaz es
**«¿Qué deberías hacer ahora?»**, no **«¿Cuánto llevas?»**.

**Principio:**
> Whetzy prioriza la siguiente acción relevante sobre la exposición de métricas. Toda
> recomendación importante debe poder explicar brevemente por qué aparece. La fuerza de la
> recomendación debe ser proporcional a la evidencia disponible.

**Criterio de aceptación transversal:** cualquier pantalla o componente que muestre progreso o
sugiera una acción debe poder responder «¿por qué me recomendas esto?» con una frase basada en
evidencia observable (número de respuestas, aciertos, intervalo transcurrido). Una pantalla que
solo muestre un porcentaje sin esa explicación no cumple el principio.

**Qué no prohíbe:** mostrar métricas como información secundaria o confirmatoria, siempre que no
sean el elemento principal de navegación.

---

### ROADMAP-01 — Career Path queda fuera del alcance de las olas actuales

**Definición del concepto futuro:**
Career Path es una capa de navegación profesional: rol de destino → conjunto de competencias →
certificaciones → tecnologías → proyectos → evidencia acumulada. Es sustancialmente más complejo
que un filtro del catálogo.

**Decisión:** Career Path no forma parte de las Olas 0–4. No debe introducir dependencias en C1,
C2 ni en ninguna tarea en curso. El catálogo de certificaciones (ADR-54) y el trabajo de
onboarding (C1) no deben diseñarse como si Career Path fuera a encajar directamente: cuando llegue,
será un producto propio que puede reutilizar las piezas, no una extensión del flujo actual.

**Criterio de entrada al roadmap:** al menos dos certificaciones con banco completo y pool de
simulacro activo, y un mínimo de 100 alumnos con datos reales de uso (condición de Ola 5).

---

## ADR-61 — Decisiones del dueño tras la auditoría de integración y de docs (DUEÑO, 2026-10-09; transcrito el 2026-10-16 por la Oleada 0; **confirmado fiel por el dueño el 2026-10-22, salvo la edad mínima: 16 años**, ADR-70)

**Origen.** Texto propuesto «para S5 como ADR-61» en el issue #89
(<https://github.com/Neopram/whetzy/issues/89#issuecomment-6075139738>, 2026-10-09 05:48 UTC,
`[COORD] DECISIONES DEL DUEÑO`), con la precisión a §22 del comentario siguiente
(<https://github.com/Neopram/whetzy/issues/89#issuecomment-6075158638>). Ninguna sesión lo llegó a
escribir aquí, aunque `CATALOGO_MAESTRO.md` cita sus puntos §22, §23 y §25 como «ADR-61 … prop.».
Se transcribe sin cambios. El número 60 lo ocupó después ADR-60 (2026-10-10), no las decisiones
del 2026-10-04/05 que el texto original le atribuía.

> **Precisión del dueño a §22 (2026-10-09):** todavía no existe ninguna entidad. Chipre es el
> destino, pero no está constituida. Hoy no hay sociedad, así que no hay régimen fiscal propio ni
> payouts posibles, y `GRECIA_TAX_RATE` no corresponde a ninguna entidad real. Paddle sigue en
> producción como está (§3).
>
> **Choque abierto (H.54):** §22 sustituye a «Grecia» en H.29, pero el código sigue en Grecia
> (`backend/app/services/payment_service.py:22`) y la Oleada 0 no lo toca. Lo decide el dueño.

**Seguridad, dinero y cumplimiento**
1. Edad mínima en el alta por OAuth: pantalla de confirmación en el primer inicio con Google o GitHub. Edad mínima: 13 años, sujeta a la revisión de S4 y del abogado (H.20). **Corrección del dueño del 2026-10-22: 16 años (ADR-70).**
2. Analítica: los eventos individuales se borran a los 30 días y se conservan solo agregados. Así se cumple lo publicado en el DPA. **Enmendado por el dueño el 2026-10-26 (ADR-76 #2):** no hay purga a 30 días; los tres hitos con `user_id` duran lo que la cuenta.
3. Paddle sigue en producción a propósito. La certificación no se cobra hasta cumplir el punto 4 y 37.24. Los flags `CERTIFICATION_PAYWALL`, `CREATOR_PLAN_REQUIRED`, `FREE_DAILY_QUOTA_ENABLED` y `ANNUAL_PLAN_ENABLED` siguen **apagados** durante el piloto.
4. AZ-900, AI-901 y DP-900: simulacro gratuito con «formato Whetzy» declarado y la duración oficial. Su examen certificador **no se vende** hasta tener la cifra oficial de preguntas.
5. Marketplace de pago: `enroll` bloqueado ya (41.6) y se envían a Paddle las 13 preguntas de 44.18 antes de diseñar los payouts.
6. Perfil público (opt-in, decisión del 2026-10-04): muestra solo nombre visible, avatar y certificados verificables. No muestra dominio medio, racha ni proyectos.
7. El antifraude por huella sigue apagado. `ANTIFRAUD_SALT` pasa a ser obligatoria y desaparece el valor por defecto del código.
8. Lo que ve gente de fuera se retira o se corrige antes de publicar o enviar nada: guiones de vídeo, fichas de tienda, `Whetzy.pdf` (fuera del repo) y las marcas ✅ de `COMPETENCIA.md`. `docs/analisis-estrategico/` pasa a `docs/archive/` con aviso de fecha.

**Producto y motor**
9. Prueba de nivel: fija un punto de partida por módulo, siempre por debajo de 0,95 (`MASTERY_THRESHOLD`), **y además** ofrece el test-out de cada módulo marcado `can_skip`. Resuelve B.4.
10. El simulacro no actualiza BKT. Su resultado se muestra en la pantalla de preparación.
11. Contenido escrito por IA (ADR-59): aviso visible en la app y campo de procedencia en cada pregunta.
12. Posicionamiento confirmado (la cuña del 2026-10-04): certificaciones técnicas para particulares.
13. Onboarding más fino (5 niveles, tecnologías conocidas): después del piloto.
14. Modo Enfoque/Competitivo/Social: no por ahora. Basta con `leagues_opt_out`.
15. XP separado y `Module.level` renombrado, como recomienda S3 (C.3 del plan de UI/UX).
16. CORS para la app nativa (41.10): cuando exista el proyecto iOS o Android.

**Infraestructura (D1–D4 de S5)**
17. D1: se vacía `REDIS_URL`. 18. D2: staging se da de alta antes de abrir a usuarios de pago. 19. D3: el worker sigue igual. 20. D4: el contenido se carga en el pre-deploy de Railway.
21. El detector de duplicados se corre fuera de producción como script con `sentence-transformers`. En Railway se retira el camino de vectores aleatorios.

**Documentación y gobierno**
22. **Entidad y jurisdicción: Chipre, a la que se llegará más adelante.** Sustituye a «Grecia» en H.29 y a «sin decidir» en ADR-47. Concuerda con ADR-33. Queda por definir el régimen hasta que se constituya la entidad; mientras tanto no se pagan payouts (punto 5). La retención griega del código (`payment_service.py:26`, `GRECIA_TAX_RATE = 0.22`) deja de ser válida y se revisa antes del primer payout.
23. «Ejecutable» se reserva para las preguntas que se ejecutan de verdad (`fill_blank_exec`, `fix_bug`, `sql_exec`, `js_exec`; 612). «Con código» abarca además `code_output` (1.377).
24. CC BY-SA no se reutiliza (ADR-47).
25. En licencias manda `content/sources/index.json`. Se corrige `CATALOGO_MAESTRO.md` y se comprueba que ninguna pregunta copia texto de OWASP Top 10 ni de los RFC (los dos son «cita»).
26. Clasificación por edad en tiendas: 12+ (iOS) y Teen (Android), a confirmar con el cuestionario de cada tienda.
27. S5 escribe ADR-60 y este ADR-61, y añade notas «sustituida/enmendada por» a ADR-18, 29, 34, 35, 47 (marca), 50 y 14.
28. Sobre quién escribe qué fichero manda `docs/SESIONES.md`; se corrigen sus líneas 36-38.

---

## ADR-62 — Contenido nuevo en espera por consumo de tokens; el contenido de estudio queda como deuda registrada (PROPUESTA de la sesión, 2026-10-16; **firmada por el dueño el 2026-10-22: se mantiene la pausa**, ADR-70)

**Origen.** Petición del dueño del 2026-10-16 (plan ultracode, `PLAN_ULTRACODE.md` §7). Enmienda
ADR-59 y el punto «el contenido corre en paralelo» de ADR-54.

**Decisión propuesta.**
1. Hasta nueva orden no se escriben preguntas, lecciones ni términos ni se amplían tracks;
   `PLAN_CONTENIDO.md` y la FASE 2 punto 3 de `PROMPT_CONTROL_TOTAL.md` quedan en espera.
   Excepción: retirar (no reescribir) un ítem con error de hecho.
2. La forma del catálogo (ADR-54) sigue siendo la meta.
3. Deuda registrada: H.55 (contenido de estudio frente a banco de preguntas).

---

## ADR-63 — Política de evidencia por fuente y prior del onboarding (PROPUESTA de la sesión, 2026-10-16; **firmada por delegación el 2026-10-22**, ADR-69 #5)

**Firmada por delegación el 2026-10-22 (ADR-69 #5)** con los valores recomendados: prior 0,10/0,20/0,30, k = 4 y tope 0,94, puerta solo con práctica.

**Origen.** Plan ultracode del dueño (`PLAN_ULTRACODE.md` §7). Subordinada a ADR-60 UX-DEC-01.

**Contexto.** Hay una fila `UserSkillState` por (usuario, skill), y la escriben con reglas
distintas la práctica, el duelo, el test-out y la prueba de nivel. El onboarding se guarda
(`auth.py`), pero el punto de partida es fijo: `p_l0 = 0,1` (`backend/app/services/engine/bkt.py:22`).
ADR-60 define «evidencia insuficiente» como «< 7 respuestas en el módulo o sin repaso diferido».

**Propuesta.**
1. Prior por experiencia: 0/1/2 → 0,10/0,20/0,30 (a calibrar). No suma intentos.
2. Siembra de la prueba con encogimiento, k = 4 y tope 0,94; D-18 se mantiene. Con eso, 1/1 pasa
   de 0,94 a 0,28 y 8/8 da 0,70.
3. «Dominada» = `p_known` ≥ 0,95 y ≥ 7 respuestas de práctica. El duelo, la prueba y el test-out
   mueven `p_known`, pero no cuentan para la puerta y no pasan de 0,94 por sí solos.
4. Tabla por fuente:
   - práctica: BKT sin tope, cuenta para la puerta, FSRS;
   - duelo: BKT con tope 0,94, no cuenta, FSRS como hoy;
   - prueba de nivel: siembra una vez;
   - test-out: por documentar leyendo `exams.py:395`;
   - onboarding: solo prior.

---

## ADR-65 — Flujo del alumno listo para pruebas (DECIDIDO por delegación expresa del dueño, 2026-10-17)

**Origen.** Anexo del dueño al plan ultracode (`docs/PLAN_FLUJO_ALUMNO.md`), pegado en la sesión de la Oleada 0 el
2026-10-17. Sus §5.3 dicen «redacta ADR-65 … como DECIDIDO por delegación expresa del dueño». Las decisiones se
transcriben sin cambios. Las filas son la serie 43. El número 64 queda libre: la Oleada 0 no encontró en
`LEDGER_HISTORY` §J las D-xx que el prompt pedía transcribir en ADR-64.

| # | Decisión |
|---|---|
| D1 | Sesión en iPhone. Definitivo: API en `api.whetzy.com` + `COOKIE_DOMAIN` (dueño). Puente inmediato: el frontend guarda el **access token en memoria** y lo manda como `Authorization: Bearer` (el backend ya lo acepta: `security.py:174-181` [V]); el refresh sigue por cookie. En Safari sin DNS, la sesión dura lo que la pestaña. |
| D2 | Onboarding: registro → objetivo (aprender / certificarme / ambos) → **elegir track de aprendizaje** (rejilla de los 24 tracks agrupados) → certificación opcional relacionada → experiencia → **prueba de nivel del track** (o «empiezo de cero») → resultado → **Hoy**. Se quita la pregunta de idioma (ya está en el registro) y la de horas pasa al perfil. |
| D3 | Prueba de nivel de **20 preguntas**: 15 estratificadas (5 básicas, 5 intermedias y 5 avanzadas, repartidas por módulos) + 5 adaptativas en la banda frontera. Banda de una pregunta: su `difficulty_tier` si lo tiene; si no, el tercio del módulo dentro del track (16 tracks no tienen tier [V]). θ con la EAP de #219. |
| D4 | Siembra tras la prueba, por módulo y no por pregunta suelta. Un módulo con ≥ 70 % deja sus skills en 0,6 (practicables, no «dominadas»); el resto, con encogimiento hacia 0,1. Nunca baja una skill con historial (D-18). La prueba **no** marca lecciones como vistas. |
| D5 | **Ruta activa** = `target_track_id` en servidor. Se cambia desde Rutas/catálogo («Hacer esta mi ruta») y desde Yo. Al cambiar a un track sin progreso, se ofrece su prueba de nivel. Nunca se borra progreso: todo vive por skill y por track [V `models/user.py:168`]. |
| D6 | **Hoy filtrado por la ruta activa**: cabecera «Tu ruta: <nombre>» con «Cambiar». La banda de preparación, el siguiente paso, los repasos y el territorio salen solo de ese track (desde el 2026-10-26 el territorio es el resumen por dominio o módulo). «Otras rutas en curso» va abajo. |
| D7 | **Lección primero**, siempre, fuera de exámenes y quizzes de evaluación. «Estudiar» abre la siguiente lección no vista del track; si están todas vistas, practica. Desbloquear la práctica exige la lección vista (se quita `attempts > 0` de `lesson_gate.py:54` [V]). Los duelos, solo sobre skills con la lección vista por los dos. |
| D8 | **Proyectos** dentro de cada track, como cierre de módulo (tras sus lecciones), visibles solo si el track tiene proyectos. El progreso se guarda en servidor, y los pasos con tests deterministas se validan en servidor. |
| D9 | **Playground** contextual: «Probar este código» en cada lección (las 730 tienen `example_code`), fragmentos guardados por skill y acceso secundario desde Rutas. Sale de Hoy. |
| D10 | Registro sin fricción: errores 409/422 traducidos y por campo; email normalizado a minúsculas (antes, comprobar colisiones en la base); filtro de palabras por palabra completa para los términos cortos; «onboarding hecho» en servidor. |

> **Enmendado por ADR-75 (2026-10-26):** Hoy sigue siendo de la ruta activa, pero «Otras rutas en
> curso» y el repaso como tarjeta salen de Hoy: el repaso vencido es una de las ramas de «Hoy toca» y
> las rutas se ven en Rutas. Proyectos (D8) se abre solo desde el detalle de la ruta.

> **Nota de la Oleada 0 a D1 (comprobado en el código, 2026-10-17):** Safari también bloquea como de terceros la
> cookie de *refresh*. Con «el refresh sigue por cookie», la sesión en iPhone duraría 30 min
> (`ACCESS_TOKEN_EXPIRE_MINUTES`, `config.py:68`), no «lo que dura la pestaña». El backend ya acepta el refresh en
> el cuerpo de `POST /auth/refresh` (`auth.py:283`), y el login y el registro ya devuelven los dos tokens en JSON
> (`schemas/user.py:96-99`). Por eso 43.1 manda el refresh en el cuerpo.
>
> **Decisión del dueño (2026-10-17, en la sesión).** «Solo en memoria» tampoco basta: tras el login, la app recarga
> la página entera (`App.tsx:222`, `window.location.replace(next)`), y la memoria se pierde ahí y en cada
> recarga. El dueño eligió esto: tras el login se prueba `/auth/me` solo con la cookie, y si da 401 los dos tokens
> van a `sessionStorage` (dura la pestaña) como `Authorization: Bearer`. Nunca en `localStorage`. Coste aceptado:
> en Safari, un XSS podría leerlos mientras la pestaña esté abierta. PR #226.

> **Choque abierto (H.60), anotado por la Oleada 0:** D7 (la práctica exige la lección vista; se quita
> `attempts > 0` de `lesson_gate.py`) junto con D4 (la prueba no marca lecciones vistas) deja sin efecto el test-out
> por módulo de ADR-61 §9, que el código ofrece (`backend/app/services/placement.py:343`, `can_skip`). Recomendado: un
> módulo con test-out aprobado, o con ≥ 70 % en la prueba, cuenta como «lección vista». Hay que decidirlo antes de
> 43.5.
>
> **Decidido por el dueño el 2026-10-17 (H.60):** la opción recomendada. Un módulo con test-out aprobado, o con
> ≥ 70 % en la prueba de nivel (los que en 43.3 «empiezan con ventaja»: ≥ 70 % de ≥ 2 preguntas), desbloquea la
> práctica de sus skills sin abrir las lecciones. Las lecciones no se marcan como vistas: siguen disponibles.
>
> **Decidido por el dueño el 2026-10-17 (D8, 43.6):** los pasos SQL de un proyecto se ejecutan en el servidor
> (SQLite en memoria, sin red ni ficheros y con límite de tiempo) y el `passed` del cliente se ignora. Python y JS
> siguen en el navegador: el servidor impone el orden de los pasos y guarda el código, pero esas finalizaciones
> no cuentan como verificadas (no salen en el perfil público) hasta que haya un sandbox para ellos.

## ADR-66 — Alta con correo (DECIDIDO por el dueño, 2026-10-17, al fusionar #240)

**Origen.** Prueba del dueño en iPhone el 2026-10-17: el registro mandó dos correos (bienvenida y verificación), los dos
en inglés, y la app nunca dijo «verifica tu correo». Plan en `docs/PLAN_CORREO_ALTA.md`; las filas son la serie 45, que
va con la 43 en `master` y antes de la 44.

| # | Decisión |
|---|---|
| E1 | El idioma de la cuenta es el que ve el alumno al registrarse: `?lang=`, luego `whetzy_lang`, luego el navegador. Vale para el formulario, la portada y OAuth. Después solo lo cambia el alumno en Yo. |
| E2 | Al registrarse sale un solo correo, el de verificación. La bienvenida sale al verificar, una vez. Con OAuth (cuenta ya verificada) sale al crearla. |
| E3 | La app no se bloquea por no verificar: tras registrarse se entra al onboarding. |
| E4 | Mientras no esté verificado, una franja en el armazón de la app: «Te enviamos un enlace a fe***@… · Reenviar · ×». Reenviar usa el endpoint público con 60 s entre reenvíos en el cliente; la × la oculta en esa sesión del navegador. |
| E5 | El enlace del correo lleva el idioma (`/verify-email?token=…&lang=`). Con sesión, «Continuar» lleva a `/` y refresca `/auth/me`; sin sesión, «Iniciar sesión» lleva a `/login?lang=`. |
| E6 | Los errores de OAuth del formulario pasan a i18n ES/EN. |

**Lo que no cambia.** Estar verificado sigue afectando solo a las recompensas por invitar y a algunos correos
periódicos. Sin migraciones y sin `content/**`.

## ADR-67 — Decisiones D1–D4 de la serie 46 (DECIDIDO por el dueño, 2026-10-19)

**Origen.** `docs/PLAN_UI_AVANZADA.md` §4: cuatro decisiones que solo toma el dueño, preguntadas en un solo mensaje
al cerrar la ola 1 (46.0–46.7), antes de la ola 2. Respondidas en la sesión del 2026-10-19.

| # | Decisión |
|---|---|
| D1 | **Sin excepción a ADR-62.** El piloto 40.2 sale con los 3 widgets (búsqueda binaria, CIDR, JOIN) y un ítem de demostración cada uno, no persistido en `content/`. Los 30 ítems `interactive` esperan a que ADR-62 permita contenido nuevo. |
| D2 | **Mascota, sí.** SVG + Lottie (ya en el bundle); **no Rive**. Sustituye la línea «sin mascota» de `design/v2/GUIA.md` y la de `docs/design/decisiones-24.0.md` §4, enmendadas con esta fecha. Tiene que casar con la personalidad de la guía (precisa, tranquila, técnica): nada de caricatura ruidosa. **La dibuja una persona** (segunda respuesta del dueño, mismo día): lo que hace una IA no es exclusivo ni registrable como marca (`design/iconos/PROCEDENCIA.md`). La sesión entrega un brief con tres direcciones bocetadas con IA (`design/mascota/`, fila 46.8); la mascota entra en la app cuando el dueño tenga el diseño final del ilustrador, con capturas aprobadas en su PR. |
| D3 | **Sonido encendido por defecto.** Para quien no tiene preferencia guardada; quien ya la tiene la conserva. Sigue sin sonar antes del primer gesto (política de autoplay) y se apaga en Perfil (fila 46.9). |
| D4 | **`@capacitor/haptics`, sí**, en su propio PR (46.2b) con `package.json` y lockfile, y la licencia comprobada antes. En web sigue `navigator.vibrate`. |

**Lo que no cambia.** Ninguna ceremonia celebra un ascenso de liga mientras el servidor no lo aplique (§6.2). Sin
migraciones y sin `content/**`.

## ADR-68 — Fin del veto a la analítica y pase de movimiento por toda la app (DECIDIDO por el dueño, 2026-10-20)

**Origen.** Sesión del 2026-10-20. El dueño pidió instrumentar `fx_emitted` (plan §6.0 punto 5) y completar el
movimiento de la app «sin dejar nada detrás», empezando por la analítica. La regla del 2026-09-30 (ledger 31.5,
`ORCHESTRATOR.md`) vetaba la analítica hasta tener ≥ 100 registrados reales; preguntado expresamente con tres
opciones, el dueño eligió **levantar el veto entero**.

| # | Decisión |
|---|---|
| 1 | **El veto de 31.5 a la analítica y las métricas deja de aplicar**, sin condición de registrados. La otra mitad de 31.5 (PRs pequeños: una fila u oleada ≤ 500 líneas netas) **sigue en vigor**. |
| 2 | La analítica sigue siendo **propia** (`analytics_events`, ADR-50j revisada): ni SDK de terceros en el navegador ni PostHog/Mixpanel en el cliente. |
| 3 | Los eventos de efectos (`fx_emitted`, `fx_skipped`, `sound_toggled`, `haptic_toggled`) se guardan **sin `user_id` ni IP**: la tasa de salto por nivel es un recuento agregado y no necesita saber quién. Así no amplían lo que la política de privacidad publicada dice que se trata (ADR-55). |
| 4 | El pase de movimiento cubre las 33 pantallas (`PLAN_UI_AVANZADA.md` §7) con las líneas rojas de §6.0 intactas: presupuesto por nivel, `prefers-reduced-motion`, nada antes del primer gesto, sin azar ni recompensas que el servidor no haya dado, sin porcentajes del modelo. |

**Lo que no cambia.** `legal.*` lo fija el dueño (ADR-55); la mascota espera al ilustrador (ADR-67 D2); ninguna
ceremonia celebra un ascenso de liga que el servidor no aplique.

## ADR-69 — Decisiones delegadas del 2026-10-22: cola humana con su valor recomendado (DECIDIDO por delegación expresa del dueño)

**Origen.** Sesión del 2026-10-22. El dueño: «toma todas las decisiones excepto: rotar la clave de Groq (H.12);
Paddle T1, anual y tarifa regional (H.35); tiendas; cohorte beta (H.10); contenido. Concluye todo lo demás en un
PR unificado». La sesión toma, en cada fila, el valor recomendado que ya estaba escrito en el ledger. Ninguna
decisión de esta tabla reabre una ADR del dueño.

| # | Fila | Decisión |
|---|---|---|
| 1 | PYSEC-2026-4298 | Se cambia python-jose por **PyJWT** (sin ignorar el aviso en el CI). La guarda de confusión de algoritmo se queda. |
| 2 | #318 | Los enlaces legales de `/auth` siguen **en línea dentro de la frase** (excepción de WCAG 2.5.8); `touchTargets` la reconoce. |
| 3 | #315 | Se cierra: su único commit va en #321. |
| 4 | PR unificado | Los PR #309–#314 y #316–#321 se integran en un solo PR; los individuales se cierran como sustituidos cuando el unificado esté en verde. |
| 5 | H.51 | **Se firma ADR-63** con los valores recomendados: prior 0,10/0,20/0,30 por experiencia, encogimiento k = 4 con tope 0,94, y la puerta de «dominada» (≥ 0,95 y ≥ 7 respuestas) solo con práctica. |
| 6 | H.52 | Duelos: con el opt-out de ligas no se reta ni se es retado; un reto caduca a los 7 días; los duelos no dan XP; el desempate es por tiempo de servidor. |
| 7 | H.53 | `exam_pass_predictor` sale de `backend/app/services/` a `backend/app/ml/` (ningún código de la app lo importa; solo su test y un script de calibración). |
| 8 | H.56 | Se retira de `docs/legal/b2b_pilot_offer_*.md` la promesa de un «panel de equipo» que no existe. |
| 9 | H.57 | La tabla de modelos de `CLAUDE.md` no cambia. |
| 10 | H.44 | Firecrawl, Amplitude, Mailchimp y Lusha se quitan. Desconectarlos es un paso del dueño en los ajustes de conectores de claude.ai; ningún código los usa. |
| 11 | H.46 | No se activa el monitor de uptime de Sentry: puede gastar cuota de pago. |
| 12 | H.47 | El correo de contacto de `/evidence` se queda hasta que exista un alias (`support@`), que depende de Cloudflare Email Routing (cuenta del dueño). |
| 13 | H.58 | Las preguntas escaladas por el barrido de la Oleada 0 se resuelven con su opción recomendada, que es la primera de cada una. |

**Lo que sigue en manos del dueño.**
- Lo que él mismo excluyó: H.12, H.35, tiendas (H.2, H.3, H.5, H.14), H.10 y el contenido.
- H.54 (jurisdicción): depende de la entidad legal, la misma cuestión que Paddle T1.
- H.16 (proteger `master` en GitHub): la integración de esta sesión no tiene permiso sobre la protección de ramas (`GET …/branches/master/protection` → 403); se hace en Settings → Branches.
- Lo que exige cuentas o personas: publicar en redes (H.23), la revisión legal profesional (H.20), los pagos a instructores (H.25), el staging con coste (31.1) y reconectar GitHub en Railway tras su incidente del 2026-10-21.

## ADR-70 — Decisiones del dueño del 2026-10-22: precios que faltaban, titular, edad mínima y contenido (DUEÑO; y por delegación lo marcado)

**Origen.** Sesión del 2026-10-22. El dueño contestó a las preguntas que ADR-69 dejó en sus manos. Lo marcado «por delegación» lo decide la sesión con el valor que ya estaba escrito en el ledger, como en ADR-69.

| # | Fila | Decisión | Quién |
|---|---|---|---|
| 1 | H.35 (1) | **Plan anual = «2 meses gratis»:** Pro 149,99 $/año y Pro Max 199,99 $/año (`app/core/prices.py`). La bandera `ANNUAL_PLAN_ENABLED` sigue apagada en el piloto (ADR-61 §3). | Dueño |
| 2 | H.35 (2) | **Tarifa regional:** LatAm −40 % (Pro ≈ 8,99 $, Pro Max ≈ 11,99 $), con precios por país en Paddle. España y el resto de la UE, precio pleno. | Dueño |
| 3 | Paddle T1 / H.54 | **Titular: persona física** hasta constituir la empresa (destino: Chipre, ADR-61 §22). Entonces cambian titular y código (`payment_service.py`). Falta que el dueño dé su nombre legal para los Términos. | Dueño |
| 4 | ADR-61 | **Fiel**, con una corrección: **edad mínima 16 años**, no 13. Cambia la casilla del alta, su error, los Términos (`termsP2`), la Privacidad (`privacyCoppaDesc`), el mensaje del backend y los e2e. Lo vigila `tests/unit/test_edad_minima.py`. | Dueño |
| 5 | ADR-62 / H.55 | **Se mantiene la pausa de contenido.** Nada nuevo, tampoco correcciones de los defectos del piloto de auditoría, hasta después del piloto con usuarios. | Dueño |
| 6 | H.35 (4) | El 80 % del creador se sigue calculando como hoy: tras la comisión de la pasarela y la retención de H.29. | Delegación |
| 7 | H.35 (5) | Cupo del tutor en Pro: 20 al día (valor de ADR-47). | Delegación |
| 8 | H.35 (6) | Certificación a 39,99 $ con los valores de ADR-49. | Delegación |
| 9 | H.13 | **Cerrada:** Actions vuelve a tener runner desde el 2026-10-21. El CI del PR unificado salió verde (run 39763272777). | Delegación |
| 10 | H.20 | La revisión legal profesional se aplaza hasta tener ingresos; los textos siguen marcados como borrador. **Corregido por ADR-76 #4:** lo publicado nunca llevó esa marca; está vigente, sin revisión profesional. | Delegación |
| 11 | H.25 | Los pagos a instructores se aplazan hasta su primera venta; la venta del marketplace sigue cerrada. | Delegación |
| 12 | H.27 | Certificados solo como Open Badges, sin cNFT. | Delegación |
| 13 | H.48 | No hace falta clave de API de Anthropic: ningún código la usa. | Delegación |

**Sigue en manos del dueño.** Su nombre legal (T1); dar de alta los precios anual y regional en Paddle; rotar la clave de Groq (H.12); las tiendas (H.2, H.3, H.5, H.14); la cohorte beta (H.10); y las acciones con cuentas personales (H.23, 26.7, 27.5, 27.6, H.38–H.40, H.28).


## ADR-71 — Decisiones de UI del 2026-10-23, tomadas por delegación del dueño (DELEGACIÓN)

**Origen.** Revisión completa de la app y de los documentos del 2026-10-23. El dueño pidió el PR de fallos y el de documentación, y delegó todas las decisiones en la sesión («toma todas las decisiones tú como dueño»). Cada una lleva su guarda.

| # | Asunto | Decisión | Guarda |
|---|---|---|---|
| 1 | ADR-60, landing | **El «75 %» de «acierto objetivo por pregunta» se queda.** No es una estimación del alumno: es el objetivo fijo del selector (`TARGET_SUCCESS_PROBABILITY = 0.75`, `backend/app/services/quiz.py`). Si el parámetro cambia, la cifra cambia con él. | `adr60.sinPorcentajeDelModelo.test.ts` ata la cifra a la constante |
| 2 | ADR-60, Rutas | **La nota del umbral no dice «95 % de probabilidad de conocimiento (BKT)».** Dice en palabras que una habilidad cuenta como dominada cuando el motor tiene evidencia fuerte. | `tracks.thresholdNote` entra en la lista de claves sin `%` |
| 3 | ADR-60, prueba de nivel | **Se quita la barra «Nivel estimado»** que se llenaba con theta durante la prueba: era un % del modelo dibujado. El resultado ya se dice en palabras (`placement.abilityResult`). | La misma guarda: `PlacementScreen.tsx` sin `thetaAPorcentaje` |
| 4 | D-28 (34.8) | **Las capturas aprobadas viven en el repo:** las 64 PNG de `frontend/e2e/__screenshots__/linux/` que usa `playwright.visual.config.ts`. Solo se regeneran en un PR que lo diga, con el antes y el después. | 34.8 pasa a esperar solo axe por ruta |
| 5 | Documentos de diseño | Donde un documento de `docs/design/`, `SEGMENTOS.md` o un plan choca con un ADR posterior o con el código verificado, **manda el ADR más reciente**; el documento se corrige con una nota de fecha, sin reescribir su historia. | `check_docs.py` |

## ADR-72 — Lenguaje visual «estilo Duo» aprobado por el dueño el 2026-10-25: relieve, efectos y un solo PR (DUEÑO)

**Origen.** El dueño aprobó el prototipo «Whetzy · estilo Duo» (una adaptación de una referencia tipo Duolingo a los datos reales de la app) y pidió llevar a ese formato todas las pantallas, con los iconos propios, todas las animaciones, sonido completo y una gamificación coherente con la lógica de negocio, en un solo PR. Las cuatro decisiones de abajo las tomó él respondiendo a la sesión. Plan: `PLAN_UI_AVANZADA.md` §8; ledger: serie 47.

| # | Asunto | Decisión | Guarda |
|---|---|---|---|
| 1 | Relieve | **Vuelven los botones y superficies con relieve que se hunden al pulsar** (`--le-depth`, `--le-shadow-mix`). Enmienda `design/v2/GUIA.md`, que lo había quitado. La paleta Obsidian no cambia: no entra la de Duolingo. | `tokens.duo.test.ts`, `button.duo.test.tsx` |
| 2 | Un solo PR | **Toda la serie 47 va en #330**, un commit por fila. Es una excepción a la mitad viva de 31.5 (ADR-68 #1, PRs ≤ 500 líneas). #327, #328 y #329 se cierran porque #330 los contiene enteros. | `git merge-base --is-ancestor` en la fila 47.0 |
| 3 | Efectos | **Dial de efectos 0–4, por defecto 3**, además de los interruptores de sonido y vibración, que no cambian (sonido encendido, ADR-67 D3). El dial gobierna lo visual; con «reducir movimiento» del sistema nunca pasa de 1. | `motionGuard.test.ts`, `store.fxLevel.test.ts` |
| 4 | Capturas | **Las 64 baselines visuales se regeneran en este PR** (ADR-71 #4), con el antes y el después. | `playwright.visual.config.ts` sin `-u`: 64/64 |
| 5 | Iconos | Solo los propios (`public/iconos/`). Créditos, duelo, simulacro, comodín e informe no tienen icono propio: se usan los existentes de forma provisional y el dueño genera los nuevos en Canva con su procedencia. | `iconosPropios.test.tsx` |
| 6 | Fuera | Mascota (ADR-67 D2), cofre o azar (plan §6.0), lista de amigos, duelo «fantasma» con tiempos, una regla de apertura del simulacro que el servidor no tiene, porcentajes del modelo (ADR-60) y contenido nuevo (ADR-62). | `adr60.sinPorcentajeDelModelo.test.ts` |
| 7 | Modelo | El dueño fijó **Opus 5.5** para el hilo de esta sesión el 2026-10-25 (`/model`), después de un cambio a Fable que ADR-52 prohíbe. Se aparta de «hilo: Sonnet 5» solo para esta sesión; Fable y Opus 4.x siguen prohibidos. | — |

## ADR-73 — Porcentajes que quedaban ante el alumno e iconos que faltaban, 2026-10-25 (DELEGACIÓN)

**Origen.** El dueño, sobre las dos preguntas abiertas de #330: «decide tú» (porcentajes) y «créalos» (iconos).

| # | Tema | Decisión | Guarda |
|---|---|---|---|
| 1 | Barra de dominio del quiz | Se queda: solo existe en desarrollo (`!import.meta.env.DEV`), el alumno no la ve. | `adr60.sinPorcentajeDelModelo` (excepción ya anotada) |
| 2 | Prueba de nivel, «3 de 5 correctas · 60 %» | Se queda: es un **% de aciertos observados**, no una estimación del modelo; UX-DEC-01 prohíbe porcentajes de Knowledge, Retention y Readiness, y esta guarda ya permitía el de aciertos. | la misma |
| 3 | Cartera, «al 80 % de dominio» | **Fuera**: era el umbral BKT (`MODULE_SKILL_MASTERY = 0,8`) dicho como %. Ahora: «cuando el motor da por aprendidas todas sus skills». No se dice «Fuerte»: la banda pide 0,95 y un 70 % de aciertos, y la frase mentiría. | la misma, ahora también sobre todo el i18n del alumno |
| 4 | Iconos | `creditos`, `duelo`, `simulacro`, `comodin`, `informe` y `ajustes`, generados en Canva (`generate-image`) con la hoja de 2026-10-18 como referencia de estilo y vectorizados con `scripts/iconos/hoja_a_svg.py`, procedencia en cada SVG (`design/iconos/PROCEDENCIA.md`). Sustituyen a `gema` (créditos), `graduacion`/`musculo` (simulacro/duelo), el escudo dibujado a mano del comodín y `FiSettings`. | `iconosPropios` |

**Límite conocido.** El conector de Canva solo deja descargar una vista previa de 200 px: tres iconos salen de imágenes sueltas (200×200) y tres (`comodin`, `informe`, `ajustes`) de una hoja de 200×133 reescalada antes de vectorizar, porque la cuota de créditos de Canva se agotó. Se ven bien a 20–96 px; para más nitidez, regenerarlos desde el original de 1536×1024 (`MAHZBYEq8aU`).

> **Enmienda 2026-10-26:** `comodin` (`MAHZEhTYnjs`) e `informe` (`MAHZErbhN1I`) se regeneraron como imágenes sueltas de 200×200, como `creditos`, `duelo` y `simulacro`. `ajustes` sigue saliendo de la hoja reescalada: la cuota de Canva volvió a agotarse tras dos imágenes. Para cambiarlo, otra generación cuando haya cuota o el original de la hoja. **Cerrado el mismo día:** `ajustes` (`MAHZF4orFPI`) también se regeneró como imagen suelta de 200×200; ya no queda ningún icono de la hoja reescalada.

## ADR-74 — Compras dentro de la app: RevenueCat con StoreKit y Google Play Billing, 2026-10-26 (DUEÑO)

**Origen.** Revisión de App Store del 2026-10-26, guía 3.1.1: un plan de pago que se desbloquea dentro de la app
tiene que venderse con la compra de la tienda, no con `/checkout` de Paddle. La sesión propuso tres salidas y el
dueño eligió la A («sí, opción A»). Cierra la decisión que esperaba la fila 17.14 y completa H.29 (web = Paddle,
tiendas = RevenueCat).

| # | Asunto | Decisión |
|---|---|---|
| 1 | Raíl en las apps | **RevenueCat** sobre StoreKit (iOS) y Google Play Billing (Android), con los productos de `STORE_LISTING.md` §4. La web sigue con Paddle (H.29); el backend ya distingue el raíl (`subscription_provider`) y ya tiene el webhook de RevenueCat. |
| 2 | Descartadas | B, app gratuita «acompañante» sin compras (3.1.3(f)): depende del revisor y obliga a esconder Pro, créditos y certificaciones. C, enlace a pago externo: solo vale en la tienda de EE. UU. y su estado judicial no está cerrado. |
| 3 | Orden | Primero el SDK `@revenuecat/purchases-capacitor`, la pantalla de compra nativa y «restaurar compras», probados con la *Test Store* en el APK de depuración, sin gastar nada. Dentro de la app nunca se muestra `/checkout`. El cobro real se enciende cuando el dueño pague H.2 y H.3 y se den de alta los productos. |
| 4 | Límite | La clave de API de la Test Store nunca va en una build de tienda (`STORE_LISTING.md` §4). |

## ADR-75 — Hoy: una sola acción, el detalle plegado (DUEÑO, 2026-10-26)

**Origen.** El dueño vio Hoy sobrecargado («la información debería estar disponible al sombrear», «la sección de herramienta no tiene sentido») y eligió, tras la investigación del 2026-10-26, «Hoy: una sola acción». Hoy pintaba 10 bloques con cuatro llamadas a la acción que competían («Practicar esta certificación», «ESTUDIAR AHORA», «Repasar» y una por dominio), y «Herramientas» era un título con un único botón a Proyectos, que abre una lista vacía (0 proyectos en `content/`).

| # | Asunto | Decisión | Guarda |
|---|---|---|---|
| 1 | Regla | **«Hoy toca» enseña una sola acción**, con un orden total: repasos vencidos → palanca de la certificación (la de `readinessLever.ts`, solo con alguna respuesta, 46.3c) → siguiente lección pendiente (43.5) → práctica adaptativa. La palanca practica **solo ese dominio** (alcance de 47.10). Se decide con todas las entradas cargadas y con la preparación de la certificación que toca: no salta de una acción a otra al llegar los datos. Si falla el currículo, solo la lección y la práctica esperan a «Reintentar»: el repaso y la palanca no dependen de él. | `todayAction.test.ts`; `homeScreen.unaAccion.test.tsx` (incluido «la primera acción que se pinta ya es la palanca») |
| 2 | Tu estado | **Una línea** (banda en palabras y evidencia, ADR-60) con «Ver detalle»: el detalle (recuentos, `BandBar` y las filas por dominio o módulo de `GroupSummary`) va plegado. Sin `Tooltip`: el patrón es el de plegar con `aria-expanded`, que funciona igual con el dedo. | `homeScreen.unaAccion`; `hoy-47` (CLS < 0,01; axe plegado y desplegado) |
| 3 | Racha y misiones | En una **tira**: «Tu racha: N días · Mejor · Comodines» y «Misiones del día n/m», que despliega la lista; se abre sola cuando hay una misión recién completada (su check, 46.3b). Sin misiones o si fallan, no se pinta nada (antes, una tarjeta vacía). | `homeScreen.unaAccion`; `hoy-contadores` |
| 4 | Fuera de Hoy | «Tu mayor palanca» como tarjeta (sigue en Preparación), «Repaso pendiente» y la lista de lo que se olvida, «Otras rutas en curso» (con su contador de 46.12) y «Herramientas». | `homeScreen.unaAccion` («no quedan…») |
| 5 | Cartera | Los **hitos de racha** y la **compra de comodines** pasan a Yo → Cartera, junto a lo que se gana y se gasta con créditos. | `walletScreen.v2` |
| 6 | Proyectos | Se abren **solo desde el detalle de la ruta** (ADR-65 D8), que solo enseña la tarjeta si la ruta tiene proyectos. | `proyectos`, `aprender`, `editor-contraste` (helper `openTrackProjects`) |

## ADR-76 — Huecos legales del 2026-10-26: ley griega, analítica, normas y marcas (DUEÑO)

**Origen.** Revisión de lanzamiento del 2026-10-26, punto «huecos legales». La sesión contrastó lo
publicado (`legal.*`, ADR-55) con el código y con fuentes externas, y el dueño respondió a tres
preguntas. Contexto que dio: es ciudadano venezolano e italiano, vive y trabaja en Grecia (la
residencia griega, sin tramitar todavía), y quiere lanzar en Europa, Estados Unidos y Latinoamérica.

| # | Asunto | Decisión | Guarda |
|---|---|---|---|
| 1 | Ley aplicable | **Ley y tribunales de Grecia**, donde opera el titular, sin perjuicio de las normas imperativas del país del consumidor. Sale la remisión a la plataforma ODR de la UE, cerrada el 20-07-2025 (Reglamento 2024/3228; fuentes secundarias, no EUR-Lex). Precisa ADR-61 §22: la empresa irá a Chipre o Estonia y, si no, a Grecia; al constituirla cambian titular, ley y tribunales. Se descartó Venezuela: Paddle no admite vendedores que operan desde allí (su página de países no admitidos) y no es donde trabaja el titular. | `legal.huecos.test.tsx` |
| 2 | Analítica | **Enmienda ADR-61 §2.** Los tres hitos con `user_id` (`user_registered`, `first_quiz_answer`, `subscription_started`) se guardan mientras exista la cuenta; al borrarla quedan sin `user_id` (`account_deletion.py`, `_DETACHED_TABLES`). Los eventos del cliente ya se guardan sin `user_id` ni IP. Una purga a 30 días habría borrado los `subscription_started` que necesita la conversión a 35 días (`analytics.py`). La privacidad lo dice así. | `legal.huecos.test.tsx` |
| 3 | Textos | Términos §7: acoso, nombres ofensivos o de suplantación y spam, y qué pasa con un reporte (pedir el cambio de nombre o suspender, y cómo pedir revisión); App Store 1.2 remite a «your terms of service, or your community standards». §8: Whetzy no está afiliada a los titulares de las marcas ni emite sus certificaciones; también en el pie de la landing y en Preparación, con el proveedor de la ruta. Privacidad: los hitos de analítica y los reportes entre alumnos, para qué y cuánto duran. | `legal.huecos.test.tsx`, `readinessScreen.v2.test.tsx` |
| 4 | Estado | Lo publicado está **vigente, sin revisión profesional** (H.20 sigue aplazada). Corrige ADR-70 #10: las páginas nunca llevaron marca de borrador y no se les pone. | — |

**Sigue en manos del dueño.** Su nombre legal y una dirección postal en Grecia para firmar los
textos (directiva 2000/31/CE art. 5.1, leída en copias secundarias). La verificación de su cuenta de
Paddle como vendedor desde Grecia. La revisión profesional (H.20).

## ADR-77 — Paddle solo en la web y la app nativa solo con email, 2026-10-26 (DUEÑO)

**Origen.** Revisión de los bloqueos de tienda del 2026-10-26. La app de Capacitor seguía enlazando al pago
de Paddle (Perfil y Simulacro llamaban a `checkoutHref` sin mirar la plataforma; la portada, con precios,
era la pantalla sin sesión) y su login abría Google dentro del WebView. El dueño preguntó cómo mantener
Paddle solo para la web y diferenciarlo de App Store y Google Play en el repositorio, y eligió «solo email
en la app».

| # | Asunto | Decisión | Guarda |
|---|---|---|---|
| 1 | Un código, dos vías | Un solo `frontend/src` para la web y las apps. **`lib/billing`** decide la vía con `Capacitor.isNativePlatform()`: `web` = Paddle por `/checkout` (H.29); `store` = la compra de la tienda vía RevenueCat (ADR-74), que **no vende nada hasta que exista su cliente**. Ninguna pantalla llama a `checkoutHref` por su cuenta. Nada de ramas ni repositorios separados por plataforma. | `billing.appNativa.test.tsx` (incluye la guarda de `checkoutHref`) |
| 2 | Qué deja de verse en la app | Las tarjetas Pro y Pro Max del Perfil, el precio y la compra de la certificación en el Simulacro, el botón «Mejora a Pro» del tutor (el texto que dice que es de Pro se queda), la portada de marketing (sin sesión va al login) y la ruta `/checkout`. La Cartera ya ocultaba el canje (24.6). | ídem |
| 3 | Login en la app | **Solo email** en la primera versión de las tiendas. Google, GitHub y Apple siguen en la web. Google bloquea su OAuth en WebView (`disallowed_useragent`, anuncio de Google de 2021) y la guía 4.8 solo se aplica a apps con login de terceros (texto leído el 2026-10-26), así que no exige Sign in with Apple. El login social nativo es 19.3. | ídem |
| 4 | Manifiesto de privacidad iOS | `PrivacyInfo.xcprivacy` pasa del borrador de `docs/store/ios/` al target de Xcode (`frontend/ios/App/App/`, fase Resources). Fuera «datos de errores» (no hay SDK de Sentry en la app); dentro «nombre» y «otro contenido del usuario» (mensajes al tutor y reportes). | `iosPrivacyManifest.test.ts` |
| 5 | Lo que no resuelve | La guía 3.1.3(b) solo deja usar en la app lo comprado en la web si también se puede comprar dentro ("provided those items are also available as in-app purchases within the app"). **iOS no se envía hasta tener el cliente de RevenueCat** (17.14, B1 de la checklist). | checklist de App Store |

## ADR-78 — Proyectos: verificación, contenido, tutor, creadores, entradas y créditos (PROPUESTA de la sesión, 2026-10-26; FIRMADA por el dueño el 2026-10-27, H.64: ver «Firma» al final)

**Origen.** El 2026-10-26 el dueño pidió quitar «Herramientas» de Hoy (hecho en ADR-75) e investigar dónde
crea el usuario proyectos: plantillas, pasos tipo cuestionario y huecos, subir PDF, la guía de la IA de
Whetzy, un panel del proyecto tipo GitHub (público o privado) y el segmento de creadores. Eligió «ADR de
Proyectos» para decidirlo él. Esta ADR no cambia código: propone, y nada se construye hasta la firma.

**Hechos** (leídos en `master` `cadcffe5` el 2026-10-26):

- **Modelo.** `Project` (`backend/app/models/project.py:15-43`) tiene ruta, runtime `python|sql|js`, textos
  ES/EN, dificultad y `source_url`/`source_license`; sus pasos llevan `starter_code`, `test_code` y
  `solution_code` (`:46-62`). No tiene dueño, estado, visibilidad ni plantilla.
- **API.** Listar, ver, empezar, progreso y entregar un paso (`endpoints/project.py:35,50,63,94,117`).
  Ningún endpoint crea ni edita proyectos.
- **Verificación.** SQL se ejecuta en el servidor (`project.py:155`); Python y JS los da por buenos el
  navegador si el código cambió (`:161`), y solo SQL termina `verified` (`:168`; nota D8 de ADR-65). La
  respuesta ya expone `verified` (`schemas/project.py:57`) y la pantalla ya lo dice al terminar
  (`ProjectScreen.tsx:299`, `project.unverified`): lo que el plan de la sesión proponía como D1 ya existe (43.6).
- **Contenido.** 0 proyectos (`CATALOGO_MAESTRO.md:60`). `services/content_loader.py` no carga proyectos (no
  contiene «project»); solo hay la semilla de e2e `backend/scripts/seed_e2e_project.py`. 37.11 (10 por track
  ejecutable) está BLOCKED por 37.6, y ADR-62, firmada el 2026-10-22 (ADR-70), mantiene la pausa de contenido.
  De Exercism solo `exercism/python` (MIT) está dado de alta (`content/sources/index.json:128-136`).
- **Tutor.** Explica una pregunta: `explain(questionId, mode)` (`services/api.ts:954`), modos `why|how|deep`
  (`services/ai/tutor.py:52`; la petición lleva `question_id`, `endpoints/tutor.py:44-46`). No conoce los proyectos.
- **Creadores.** Los cursos de instructor van por `draft|published|archived|rejected` y solo el admin cambia el
  estado (`endpoints/admin.py:1478-1492`); flujo de aprobación en `MARKETPLACE.md:79-84`. **No hay subida de
  ficheros** en la app: en `backend/app` no hay `UploadFile` y `multipart` solo sale en el MIME del correo
  (`services/email.py:33`); en `frontend/src` no hay `type="file"`.
- **Entradas.** Solo el detalle de la ruta (ADR-65 D8, ADR-75 #6). El perfil público enseña los proyectos
  `verified` (`endpoints/profiles.py:81-99`), además de racha y dominio medio (`:108-109`), tras la bandera
  `PUBLIC_PROFILES_ENABLED` y el opt-in (`:6-8`).
- **Créditos.** `ECONOMIA.md:81` lista 200 por proyecto entregado; la misma sección dice que no se paga
  (`:100`) y `services/learning_rewards.py:25-28` lo deja sin cablear hasta que el backend verifique los tests.

| # | Asunto | Recomendado | Alternativas | Guarda al firmar |
|---|---|---|---|---|
| D1 | Python y JS sin verificar | **Dejarlo como está** (43.6): terminan sin `verified`, no salen en el perfil, no cobran créditos y la pantalla lo dice. Un sandbox en servidor, solo si la demanda lo pide y con otra ADR. | (b) sandbox de servidor ya (infraestructura y superficie de ataque nuevas); (c) solo proyectos SQL hasta tener sandbox. | Ya cubierto con `verified=false` (`frontend/src/test/proyectos.test.tsx:136-141`; backend, `test_proyectos_43_6.py:136,189`); falta el caso `verified=true` sin aviso |
| D2 | Contenido | Levantar la pausa de ADR-62 **solo para proyectos**: 10 curados por track ejecutable (37.11), con semilla Exercism (MIT), `source_url` y `source_license` en cada uno y cada repositorio dado de alta en `content/sources/index.json` (ADR-11, ADR-61 §25). Cargador de proyectos en `content_loader`; autoría según ADR-59 con la puerta de `CATALOGO_MAESTRO.md` §7. **Primero SQL**, el único runtime verificado. | (b) mantener la pausa: Proyectos sigue vacío y la tarjeta no sale en ninguna ruta; (c) proyectos originales, sin semilla. | `check_source_licenses.py` verde; cargador idempotente; e2e de un proyecto por runtime |
| D3 | Tutor por paso | Sí, después de D2: el tutor actual con un contexto `project_step` (instrucciones, código del alumno y salida de los tests; **nunca** `solution_code`) y los mismos límites del plan. | (b) sin tutor en proyectos; (c) pistas fijas por paso, escritas con el contenido. | Test de backend: el prompt no contiene `solution_code`; el límite diario es el mismo |
| D4 | Creadores | **Plantillas curadas**: el instructor propone un proyecto con la forma de `ProjectStep` y pasa por el flujo de aprobación de los cursos (`MARKETPLACE.md:79-84`). Backend mínimo: `owner_id` nulo para los de Whetzy, `status draft\|review\|published`, `visibility public\|unlisted`, `list` solo con `published` y `PATCH /admin/projects/{id}/status`. Los pasos de cuestionario o de huecos reutilizan los tipos de pregunta que ya existen. **No ahora:** subir PDF u otros ficheros, panel tipo GitHub (ramas, issues, colaboradores), precio o reparto por proyecto. | (b) proyectos de alumnos públicos tipo GitHub (moderación, almacenamiento y abuso que hoy no existen); (c) sin creadores hasta tener instructores fundadores (28.9). | Test: un proyecto `draft` no sale en `list` ni se puede empezar; solo el admin publica |
| D5 | Entradas y perfil | Solo desde el detalle de la ruta (ADR-65 D8, ADR-75 #6). Perfil público: solo los `verified`, **enmendando ADR-61 §6** (`DECISIONS.md:1619`: «no muestra … proyectos»). | (b) quitar los proyectos de `profiles.py` para cumplir ADR-61 §6 tal como está. | `test_public_profile.py` con la opción firmada |
| D6 | Créditos | 200 solo con `verified=true`, por `learning_rewards.py`, una vez por proyecto y dentro del tope de 1.500 al mes. | (b) no pagar proyectos. | Test: un proyecto Python/JS terminado no paga; uno SQL paga una sola vez |

**Fuera de alcance.** Sandbox de Python/JS, subida de ficheros (PDF incluido), paneles de proyecto tipo
GitHub, revisión por pares (40.8), grupos de estudio (40.7), vídeo y la app nativa.

**Contradicciones que la firma resuelve.**
1. ADR-61 §6 (`DECISIONS.md:1619`) dice que el perfil público no muestra dominio medio, racha ni proyectos;
   `profiles.py:81-109` devuelve los tres y `PublicProfileScreen.tsx:85` pinta la racha. D5 decide los proyectos;
   racha y dominio medio quedan anotados para la misma firma.
2. La fila 28.5 dice «split 70/30»; ADR-41 y `MARKETPLACE.md:22,44` dicen 80 %. D4 hereda el reparto del
   marketplace: la fila se corrige al firmar.
3. `MARKETPLACE.md:71`: 10 preguntas por skill decididas (H.58), pero `instructor_quality_gate.py` aún exige 15.
   D4 hereda esa puerta.
4. `CATALOGO_MAESTRO.md:434` pide «e2e 1 proyecto por runtime», y solo SQL se verifica en el servidor (D1, D2).
5. `ECONOMIA.md:81` lista 200 créditos que la misma sección (`:100`) no paga (D6).

**Qué cambia al firmar.** `CATALOGO_MAESTRO.md:60,434`; `MAPA_PRODUCTO.md:75,109`;
`PLAN_FLUJO_ALUMNO.md:35-36,114`; `ECONOMIA.md:81,100`; `MARKETPLACE.md` (plantillas de proyecto, si D4);
notas bajo ADR-61 §6 y ADR-62; ledger 37.11 (desbloqueo solo de proyectos), 40.8, 43.6 y 28.5, y una fila nueva
por cada decisión firmada.

**Firma (dueño, 2026-10-27, H.64).** Transcrita de su mensaje: «d1- dejarlo como esta d2- mantener pausa d3- si
activarlo de manera avanzada d4- procede a dejarlo todo perfectamente preparado d5- recomendacion d6- procede», y
«todo el resto todas las recomendaciones».

| # | Firmado |
|---|---|
| D1 | La recomendada: Python y JS siguen sin `verified`; sin sandbox de servidor. |
| D2 | **La alternativa (b): se mantiene la pausa de ADR-62 también para proyectos.** No se carga contenido de proyectos; 37.11 sigue BLOCKED. |
| D3 | Sí, «de manera avanzada»: el tutor con el contexto `project_step` completo (instrucciones, código del alumno y salida de los tests; **nunca** `solution_code`) y los límites del plan. Se construye **sin esperar a D2**; hasta que haya contenido solo lo usa la semilla de e2e (`seed_e2e_project.py`). |
| D4 | La recomendada, «todo perfectamente preparado»: `owner_id`, `status draft\|review\|published`, `visibility public\|unlisted`, `list` solo con `published`, `PATCH /admin/projects/{id}/status` y la propuesta del instructor por el flujo de aprobación de los cursos. Sin subida de ficheros ni panel tipo GitHub. |
| D5 | La recomendada: el perfil público enseña solo los `verified`, enmendando ADR-61 §6 en lo que toca a proyectos. Racha y dominio medio del perfil (contradicción 1) **no** se decidieron: siguen abiertos. |
| D6 | La recomendada: 200 créditos solo con `verified=true`, una vez por proyecto y dentro del tope de 1.500 al mes. |

Las contradicciones 2 a 5 se corrigen como dice «Qué cambia al firmar», en el PR que construya D3–D6 (serie 50).

## ADR-79 — Tipografía disciplinada sin rediseño (DUEÑO, 2026-10-26)

**Origen.** El dueño juzgó las letras de la app «1/10 frente a la competencia» y eligió, tras la investigación del
2026-10-26, «Pasada de tipografía»: poner orden en la escala sin cambiar familias, pesos, colores ni maquetación.
El inventario de partida: ~209 `font-size`, ~94 `line-height` y ~59 `letter-spacing` literales en el CSS
(0.875rem ×24, 0.75rem ×19, 0.95rem ×14…), mínimos de 9 y 10 px y un cuerpo que en el móvil bajaba a 14 px.

| # | Asunto | Decisión | Guarda |
|---|---|---|---|
| 1 | Escala | Los tamaños salen solo de `--le-fs-*`: `xs` 11 · `sm` 13 · `base` 15 · `md` 17 · `lg` 20 · `xl` 24 · `2xl` 28 · `3xl` 40 · **`4xl` 48** · **`5xl` 60** (solo el titular de la portada y los iconos de resultado), **`input` 16** (campos en el móvil, por el zoom de iOS), **`apple` 19** (botón propio de Apple: la HIG fija el título en el 43 % de 44 px) y **`code` 0.9em** (código dentro de un párrafo). Sin paso de 14 px: ese empate va a `base` en texto de lectura y a `sm` en etiquetas, pestañas y meta. | `tipografia.tokens.test.ts` R1 y R4; `e2e/apple-boton` |
| 2 | Interlineado y tracking | `--le-lh-none/tight/snug/normal/relaxed` (1 · 1,15 · 1,3 · 1,5 · 1,6) y `--le-ls-heading/normal/caps/wide` (−0,02em · 0 · 0,06em · 0,15em). | R2 y R3 |
| 3 | Suelo | **11 px**: fuera los 9 y 10 px (`ProgressBar` 9 px, Liga 10 px, `Badge`, `DistributionBanner` y `TracksScreen` ~10 px). | R4 (ningún `--le-fs-*` < 0.6875rem) |
| 4 | Cuerpo en el móvil | **15 px**, como en el escritorio: sale el `body { font-size: 14px }` de `≤ 480px`. | visual a 390, `primer-minuto` |
| 5 | Estilos en línea | También con tokens, en `.ts` y `.tsx` (objetos de estilo y props JSX), y el atajo `font:` solo como `inherit`. Monaco, que pide el tamaño como número en px, lo lee del token con `lib/tokenPx.ts` (`--le-fs-sm`, 13 px; antes, 14 px fuera de la escala); sin el token devuelve `undefined` y Monaco usa su tamaño por defecto, porque la app no tiene ErrorBoundary y lanzar la desmontaría. Sin excepciones. | R5 y R6; `tokenPx.test.ts`; `monacoTheme.contraste` (el editor recibe 13, y sin token se pinta igual); `tipografia.excepciones.json` = `[]` (una excepción que no casa también falla) |
| 6 | Fuera | Familias (Inter, Bricolage Grotesque, JetBrains Mono), pesos, colores y maquetación. Hacer el texto más grande en general sería otra decisión. | — |

**Qué cambia a la vista.** Según el registro del conversor, de las 190 conversiones automáticas de `font-size`, 185 son tamaños absolutos: 50 quedan igual, 52 suben y 83 bajan, casi todas
±1 px (14 → 13, 16 → 15, 18 → 17). Además, 16 textos de lectura pasan de 14 a 15 px. Los saltos de 2 a 6 px
son pocos: 2rem/32 px → 28, 2,125rem → 28, 2,25rem → 40 y el icono de resultado de 64 → 60. El código dentro
del enunciado cabe ahora en una línea a 390 px. Antes y después en `docs/ui-snapshots/tipografia/`.

**Desviaciones del plan de la sesión.** El cuerpo en el móvil no era de 15 px sino de 14 (`global.css`, `≤ 480px`).
Hay un `5xl` para que el titular de la portada no baje de 60 a 48 px. El código en línea lleva su propio token
relativo en vez de `inherit`, que lo habría agrandado. El comentario de la época Nunito en `global.css` se queda,
porque su razonamiento de privacidad sigue vigente.

## ADR-80 — Sistema Evidencia: una gramática visual para toda la app y la landing (PROPUESTA de la sesión, 2026-10-26; el dueño pidió proceder; FIRMADA el 2026-10-27, H.65: ver «Firma» al final)

**Origen.** El dueño pidió, sobre dos capturas de Hoy y de Preparación (2026-10-26), detalles «realmente útiles,
interactivos y parte de la gamificación» para la tarjeta de repasos y una alternativa al detalle por dominio, que
«ocupa mucho espacio y es poco creativo». Dos prototipos (el de la sesión y el de una IA externa sin acceso al repo)
se cruzaron contra el código; el resultado es este sistema, que el dueño pidió montar y propagar «a todas las páginas
y esquinas». Prototipos: `whetzy-evidencia.html` (app) y `whetzy-landing-evidencia.html` (landing), fuera del repo.

**La idea.** La firma visual de Whetzy es la **marca de evidencia**: siete celdas, una por respuesta hasta las
`MIN_EVIDENCE_ANSWERS = 7` de las bandas (`frontend/src/lib/evidenceBand.ts:9`). Un acierto llena una celda, un
fallo la deja en anillo, la séptima es la puerta a la banda. Solo pinta lo observable (respuestas y aciertos), así que
cumple ADR-60 y a la vez enseña progreso en cada pantalla. Siete piezas, cada una con su fuente de datos declarada:
marca (`EvidenceMarks`), banda (`BandChip`, en palabras), llama (racha), nodo (ruta), mapa híbrido del examen
(`ExamMap`), recibo de sesión y ceremonia.

| # | Asunto | Decisión | Hechos que la sostienen |
|---|---|---|---|
| A | Tarjeta «Hoy toca» con repasos | Pila con cada skill que vence, cuándo (vencido hace N días / hoy) y su marca; recompensa «+10 XP por acierto · ×2 desde 3 seguidos»; llama apagada hasta la primera respuesta del día y encendida después; «Después» nombra lo que sigue en el orden de `todayAction`. Sin «40–55» ni «lo repasaste hace N días». Hoy sigue con **un solo botón** (ADR-75). | `GET /progress/decaying` devuelve `skill_id, name_*, track_id, p_known, due_at, days_until_due` y nada más (`services/api.ts:755`); la marca sale de `SkillMasteryDetail.attempts/correct_count`. XP: fallo 3, acierto 10 × multiplicador (×2 desde combo 3, ×3 desde 7, ×5 desde 15), +5 con `grade == 4`; el combo cuenta la respuesta actual (`backend/app/services/quiz.py:663,752`). Racha: `_update_streak` (`quiz.py:725`); «hoy cuenta» = `last_active` del panel en la fecha UTC de hoy. |
| B | Preparación y detalle por dominio | El **mapa híbrido** sustituye a la barra de recuentos (47.4): un tramo por dominio, ancho = peso oficial (dato del proveedor, permitido por ADR-60), relleno = respuestas hacia 7, color = banda, rayado sin evidencia. Es un resumen (`role="img"`), no un control: la lista de dominios es lo que se toca (un tramo del 12 % no llega a 44 px a 360 px). Anillo «Desbloquea tu banda» con las respuestas que faltan entre todos los dominios. Cada fila lleva su marca y la palanca su etiqueta. En Hoy, el mapa en miniatura (oleada 2). «Desbloquea tu banda» es un anillo en pantalla, no una misión (las misiones las define el servidor). | `DomainReadiness.{weight_pct, answers, correct, ready}` (`api.ts:1476`); palanca = peso × (0,75 − `p_known_mean`) sin enseñar el porcentaje (`lib/readinessLever.ts:5`). |
| C | Catálogo | Tres pestañas: Aprender (8 áreas que cubren las 24 rutas: Programación, Desarrollo web, Ingeniería de software, Datos, IA, Cloud, DevOps e infraestructura, Seguridad y redes), Certificarse (por proveedor, con código y formato) y Rutas profesionales (ruta → certificación). Nivel por ruta (Fundamentos / Intermedio / Avanzado) como **campo nuevo** `level` por track en `tracks.json` con `content_loader`: el `level` que existe hoy es por módulo (1–3 dentro de cada ruta; `tracks.json:43`) y las rutas 18+ no lo tienen. «Prepárala con» y las rutas profesionales, como datos, no como pantalla. Oleada 2. | 24 rutas y 11 certificaciones en `content/curriculum/tracks.json`; Microsoft sin número oficial de preguntas (ADR-61 §4). |
| D | Efectos | Cada pieza declara qué hace en cada nivel del dial 0–4 que ya existe (`lib/fxLevel.ts`; `global.css:115` apaga `[data-fx]` en 0 y la animación en 1; «reducir movimiento» lo deja en 1). Marca: `mark-in` en 2, chispas al llenar la séptima en 3. Llama: cambio de icono/color en 0–1, respira en 2, chispas al encenderse en 3, confeti solo en hito de racha en 4. Mapa: el relleno sube en 2. Recibo: recuento en 2, chispas en XP en 3. Ceremonia «banda desbloqueada»: **solo con un evento del servidor** (`Ceremony.tsx:4`: el cliente no inventa recompensas); mientras no exista `band_unlocked` en `events[]`, el recibo lo dice como tarjeta quieta y suena `unlock`. | — |
| E | Landing | La landing es la portada del sistema: en el hero, una pregunta real pinta **la primera marca** del visitante (prerenderizada; la interacción se hidrata después del LCP); «Cómo funciona» = marca → banda → recibo; el mapa híbrido vacío con «Ver cómo se llena»; práctica real con recibo mini; «Lo que ves es lo que sabes» (sin porcentajes inventados + las cuatro pruebas actuales) **sustituye a la comparativa: ningún competidor se nombra**; planes y FAQ con las cadenas actuales de `landing.*`; un solo «Empieza gratis» por pantalla. Oleada 3. La prueba de nivel pide cuenta (`placement.py:28`): el CTA no promete hacerla sin registrarse, y la demo no promete que su respuesta cuente al registrarse mientras no exista ese traspaso. Sin «Más popular» (ningún dato lo sostiene) y sin MLA-C01 como vigente (retirada en inglés el 28-09-2026, `tracks.json`). | Cifras de la landing desde el repo: 35 rutas, 12.037 preguntas, Pro 14,99 $ y Pro Max 19,99 $ (ADR-41), tutor Pro 20/día (`lib/plans.ts:7`). |
| F | Propagación | Oleada 1: `EvidenceMarks`, `ExamMap`, Hoy, Preparación, `GroupSummary`, UiKit (esta sesión). Oleada 2a: resumen del quiz con la marca de cada skill y las celdas de la sesión animadas, Rutas (detalle de skill y fila de «Currículo» con marca). Oleada 2b: catálogo (C) y Yo. **Corrección (2026-10-26):** `EvidenceScreen` no es una lista de skills sino la página pública del motor (BKT/DKT), así que sale de la propagación; y el calendario de racha «esta semana» de Yo necesita un endpoint de actividad por día que hoy no existe (`/progress` no lo sirve): sin él no se pinta. Oleada 3: landing (E), capturas de tienda, OG; **la landing entera, comparativa incluida, la lleva otra sesión (rama `claude/eager-turing-we9rna`) por decisión del dueño del 2026-10-26, partiendo de `master` tras #342 y usando `ExamMap` y `EvidenceMarks` sin componentes paralelos**. Oleada 4: Lección, Práctica, Simulacro, Informe, Estadísticas, Liga, Duelos, Perfil público, Certificado, Cartera, Onboarding, Prueba de nivel, correo y push. | Mapa completo en el panel «Sistema» del prototipo. |

**Guardas.** `evidenceMarks.test.ts` (celdas, +N, recortes), `examMap.test.tsx` (ancho = peso, relleno = respuestas/7,
color = banda, nombre accesible con peso y estado, leyenda sin `listitem`), `homeScreen.evidencia.test.tsx` (pila con
marcas desde las skills, un solo botón, nada de «repasaste hace», llama apagada/encendida, «Después» sin botones),
`readinessScreen.evidencia.test.tsx` (mapa por peso, anillo, marcas y una sola etiqueta de palanca).
Mutaciones vistas en rojo y restauradas: fallos pintados como aciertos, ancho sin peso, llama siempre apagada.

**Abierto, para el dueño (H.65).** 1) Firma formal de A, B y C. 2) ¿Las respuestas de un duelo suman marcas? 3)
`skills_assessed` cuenta skills con estimación del modelo, no practicadas (`backend/app/services/domain_mastery.py:71,77`):
¿se muestra o se retira el texto «N de M skills practicadas»? 4) ¿`band_unlocked` como `FxEvent` del servidor para la
ceremonia de nivel 4?

> **Ejecución de §E (49.3, sesión eager-turing, 2026-10-26).** La lleva esta sesión por decisión del dueño, en
> la rama `claude/eager-turing-we9rna`:
> - **Hecho:**
>   - hero con «Prepárate para tu certificación. Sabrás cuándo estás listo.»;
>   - botón principal «Crea tu cuenta y haz la prueba de nivel», que va al registro y luego al onboarding, donde
>     se ofrece la prueba;
>   - la barra solo con «Entrar»: un «Empieza gratis» como mucho por sección;
>   - demo con la pregunta real `q080102004`, pre-renderizada sin responder, que al responder pinta la primera
>     marca y el mapa y dice que la respuesta no se guarda (no hay traspaso a la cuenta);
>   - bloque por dominio con `ExamMap` y los pesos de `tracks.json`, rotulado como ejemplo;
>   - franja con las 10 certificaciones vigentes (MLA-C01 fuera);
>   - comparativa borrada (`lib/comparison.ts`, su test, la sección 04 de `/evidence`); la guarda de marcas ya no
>     tiene excepciones.
> - **Datos:** `lib/certCatalog.ts` y `lib/landingDemo.ts` se comparan con `content/` en
>   `certCatalog.datos.test.ts`.
> - **Formato publicado:** solo el que tiene fuente. AZ-900 y DP-900 traen un rango 40–60 que su
>   `format_source` dice que no está publicado, así que no se muestra; AI-901 enlaza a su guía.
> - **Queda de §E:** «Cómo funciona» como marca → banda → recibo, el mapa vacío con «Ver cómo se llena», la
>   práctica con recibo mini, el título «Lo que ves es lo que sabes» y la imagen OG
>   (`scripts/generate-icons.mjs:118` aún tiene el titular viejo). Van en otro PR, con la página
>   `/certificaciones/clf-c02` y el pre-render ES/EN.

**Firma (dueño, 2026-10-27, H.65).** Transcrita de su mensaje: «3.1 alternativa, 3.2 recomendacion, 3.3
recomendacion, 3.4 recomenzacion, 3.5 recomendacion».

| # | Firmado |
|---|---|
| A y B | Como están construidas (49.1, 49.2; la alternativa de 3.1 solo cambia C). |
| C | **La completa**: tres pestañas (Aprender con las 8 áreas, Certificarse por proveedor, Rutas profesionales) y `level` por ruta en `tracks.json` con `content_loader` (49.4). |
| Duelos | Suman marcas si el servidor ya los cuenta como intentos, y los cuenta: `quiz.py:188-189` copia `attempts` y `correct_count` del BKT para todas las fuentes. Nada que construir. Hallazgo: la puerta del servidor solo cuenta práctica (`practice_attempts`, `evidence_policy.py:39`) y la banda del cliente cuenta `attempts` (`lib/evidenceBand.ts:21-22`), así que 7 respuestas de duelo pintan banda en el cliente sin pasar la puerta del servidor. Va como fila aparte (50.5). |
| `skills_assessed` | «N de M con respuestas», contado con `attempts > 0`, en vez de «N de M skills practicadas». |
| `band_unlocked` | Sí: `FxEvent` del servidor en `events[]` para la ceremonia de nivel 4. |
| Racha en Yo | Endpoint de actividad por día después de `band_unlocked`, y el calendario en Yo. |

## ADR-81 — Decisiones del dueño del 2026-10-27: orden de trabajo, B1–B7, datos y CI (DUEÑO, 2026-10-27)

**Origen.** Las preguntas que dejaron las sesiones `eager-turing` y `keen-maxwell` al cerrarse, juntadas en
`youthful-allen`. El dueño contestó «1.a», «5. 345 lo fusiono yo», «6 recomendacion» y «todo el resto todas las
recomendaciones». Las firmas de ADR-78 y ADR-80 van en sus propias ADR.

| # | Decisión | Hechos |
|---|---|---|
| 1 | Orden: después de cerrar 49.1 y 49.2, un PR pequeño con la imagen OG y el zoom de iOS en los campos; luego el PR 2 de la landing (`/certificaciones/clf-c02` en ES y EN y lo que falta de ADR-80 §E). | OG: `frontend/scripts/generate-icons.mjs:118` aún tiene el titular viejo. Zoom: `--le-fs-input` (`global.css:236`) lo rebajan `NewsletterForm.module.css:9`, `DeleteAccountScreen.module.css:54`, `widget.module.css:19` (`fs-base`) y `ReportQuestion.module.css:34` (`fs-xs`); falta medir qué cae sobre un `<input>` real. |
| 2 | B1–B7 (propuesta de `eager-turing` sobre el prototipo «Next Level», nunca en el repo): **B1** sí, `Figure` con `source` y una guarda contra cifras literales en JSX. **B4, B6, B7** ya existen: `ExamMap` usa `weight_pct` como ancho (`ExamMap.tsx:41`), Hoy apaga la llama hasta la primera respuesta (`HomeScreen.tsx:428`) y el camino marca los repasos vencidos (`ProgressMap.tsx:91`). **B5** necesita el desglose en el servidor: `QuizAnswerResponse` lleva `xp_earned`, `combo` y `grade`, no el desglose (`schemas/session.py:141-149`). **B2 y B3** tras la serie 49, en esta sesión. | Comprobado el 2026-10-27 en `master` `5d7cf44d`. |
| 3 | Datos de `tracks.json`: quitar el rango 40–60 de AZ-900 y DP-900 que su `format_source` dice no publicado, y corregir «Arquitectura e Servicios de Azure» (`dom4402`). No es contenido nuevo (ADR-62). | — |
| 4 | CI: los jobs vuelven a quedarse sin runner (`runner_id: 0`, 2 s), visto en los PR de la serie 49 y #345. H.13 está cerrada desde el 2026-10-22: es una caída nueva, H.66. Causa sin comprobar. | — |
| 5 | #345 lo fusiona el dueño. | — |
| 6 | Serie 51 (el motor medido con un simulador, solo código) va **tras 50.1 y antes de 50.2** (dueño, 2026-10-27). 51.1 absorbe la parte de la banda de 50.5. | Plan contrastado con el código el 2026-10-27 (filas 51.1–51.7 del ledger). |
| 7 | La rama «DKT» del A/B se retira ahora (opción B, dueño 2026-10-27): sin torch en producción es una media móvil (`services/dkt.py`) y el A/B no compara lo que dice; el LSTM vuelve con datos del piloto (H.10). | `requirements.txt` sin torch. |
| 8 | **La banda de una skill cuenta solo la práctica** (dueño, 2026-10-28), como la puerta de `is_mastered` (ADR-63): un duelo mueve el dominio pero no da banda por sí solo. Las marcas siguen contando todas las respuestas (H.65); lo que falta para la banda, solo práctica. La regla vive en `core/mastery.evidence_band` y la app la recibe en `/progress`. | Antes, 7 respuestas de duelo pintaban banda en la app y el servidor decía que faltaba evidencia (`lib/evidenceBand.ts` contaba `attempts`; `quiz.py:188-191`). |

## ADR-82 — Serie 52: la interfaz al nivel gráfico de las referencias; dirección 52.0 aprobada (DUEÑO, 2026-10-28)

**Origen.** La sesión `f95cda43` comparó Whetzy con cinco maquetas de referencia que adjuntó el dueño y propuso una
serie de 22–30 PR en 6 oleadas. La llamó «serie 50», pero ese número ya estaba usado. Esta sesión (`youthful-allen`)
la contrastó con el repo, montó las maquetas de 52.0 y se las enseñó al dueño en PNG. Las referencias son de terceros
y no entran al repo.

| # | Decisión | Hechos |
|---|---|---|
| 1 | Es la **serie 52** y va **tras la 51** (dueño: «Serie 52 tras la 51»). | `ledger.py series 50` ya existía: 50.1 = #350 |
| 2 | Los patrones A (onboarding, una pregunta por pantalla) y B (acceso con cuatro botones de la misma forma y el correo en una subvista) van **dentro de la serie**, en 52.4.2 y 52.5.2. | Prototipo: `whetzy-patrones.html`, artifact `QFzXehavZ31DMTjBP6t2Sg` |
| 3 | La serie la ejecuta esta sesión; la otra queda en solo lectura. | — |
| 4 | **Dirección 52.0 aprobada.** El dueño vio las 10 pantallas de dirección, las 27 restantes y la landing, y respondió «me gusta absolutamente todo» (2026-10-28). La sesión lo lee como un sí a las tres preguntas de 52.0, porque las maquetas ya las aplican: el cristal solo en la barra superior, el color de campo solo en iconos y nodos, y el brillo solo en la pieza de foco. También lo lee como un sí a lo que las maquetas cambian: el botón primario en cian de marca (hoy verde), la lección sin barra superior, el logotipo en texto y el selector «ES / EN» en la landing, y una pieza de foco por tramo visible en la landing. **Si alguno de esos puntos no era la intención, se cambia aquí antes de su fila.** | `docs/ui-snapshots/52.0-direccion/` |
| 5 | Se mantienen: ADR-60 (sin porcentajes del modelo; las maquetas sustituyen «dominada desde el 95 %» del informe por un umbral de respuestas), ADR-72 (el relieve solo en botones primarios y nodos de ruta), la paleta Obsidian y no la de Duolingo, y el arte en este orden: CSS/SVG propio → conectores → Adobe Stock con un sí del dueño por lote. La mascota queda fuera (ADR-67 D2). | — |
| 6 | **52.6**, el pedido del dueño de anillos, porcentajes y tiempo «a lo avanzado»: (a) anillos y barras solo con datos observables, el acierto por dominio con su n y el intervalo de Wilson; (b) la «probabilidad de aprobar» como rango, tras una bandera `calibrated_display` que hoy vale siempre `false` (H.10). Esto **enmienda ADR-60** y se propone aparte, para que el dueño lo firme antes de su PR; (c) el «tiempo activo» (la suma de `response_time_ms` con tope por respuesta), solo en Estadísticas y nunca como pieza principal. | `exam_pass_predictor.py` sin API; `Response.response_time_ms` |
| 7 | El cristal **reutiliza el dial de efectos que ya existe**, `<html data-fx>` (47.2, ADR-72 #3; `lib/fxLevel.ts`, `global.css`): se apaga con `data-fx="0"` y con `prefers-reduced-transparency: reduce`. El plan pegado proponía un `data-fx` nuevo, que habría chocado con este. | Visto en código el 2026-10-28 |
| 8 | La landing entra en la serie como **52.7**: el plan pegado la dejaba fuera, pero el dueño aprobó su maqueta. | `landing.html`, `landing-390-*.png` |
| 9 | **Coordinación con la sesión de lanzamiento** (`dreamy-faraday`, 2026-10-28, a petición del dueño: «que no existan conflictos»):<br>• Su anexo «serie 50 — interfaz al nivel gráfico de las referencias» queda **sustituido por esta serie 52**. La numeración 50.x es la del ledger (50.1 = #350), y los nombres del anexo no se usan: aquí van `--le-s0..3`, `--le-field-*` y `--le-glass-bg/filter`.<br>• La ADR siguiente, la del examen certificador desbloqueable con créditos (aclara ADR-58), es la **ADR-83**.<br>• Su PR de créditos no necesita migración: `CertificationPurchase` ya tiene `source` y `external_ref`. Si alguna sesión abre una, la que se fusione en segundo lugar reapunta su `down_revision`. La 51.5 (`20261028_response_selection`) cuelga de `20261027_project_sub_unique`.<br>• Ficheros: la pantalla de acceso al examen certificador es de esa sesión hasta que se fusione su PR; 52.4.3 la rediseña después, desde `master`. El ledger y DECISIONS los toca esta serie; esa sesión los cambia por «Delta» en su PR. | Verificado en `master` el 2026-10-28: `models/exam.py` (`source` String 20, `external_ref` String 128) y `services/mastery_report.py:89` (`spend_fifo`) |

## ADR-83 — El examen certificador se cobra ya y también se desbloquea con créditos (DUEÑO, 2026-10-28; aclara ADR-58)

**Origen.** La sesión de lanzamiento (`dreamy-faraday`) recogió la decisión del dueño de cobrar la
certificación y de abrirla también a los créditos, y pasó la parte de código a esta sesión. El dueño
lo confirmó aquí el 2026-10-28: «Sí, ahora» y un precio de 3.000 créditos.

| # | Decisión | Hechos |
|---|---|---|
| 1 | La certificación **se cobra ya**: precio único de 39,99 $ en Paddle, `PADDLE_PRICE_CERTIFICATION` y `CERTIFICATION_PAYWALL=true` en Railway. Es configuración y la hace el dueño. | `config.py`: `CERTIFICATION_PAYWALL` vale `False` por defecto; `certification.access()` |
| 2 | **ADR-58 se aclara:** los créditos siguen sin comprar simulacros ni cursos, pero **sí el examen certificador de Whetzy** de un track. Son créditos ganados estudiando y con referidos; un examen oficial de un tercero no se compra nunca. | `POST /exams/certification/{track_id}/unlock-with-credits` |
| 3 | El precio es **3.000 créditos** por track (`CERTIFICATION_PRICE_CREDITS`), una constante que se cambia en un solo sitio. 1 crédito ≈ 0,01 $ nominal (ECONOMIA §2.1), así que 39,99 $ serían unos 4.000, pero con el tope de 1.500 al mes y la caducidad a 90 días esa cifra es casi inalcanzable. Con 1.500 basta un mes y se canibaliza el pago. 3.000 equivalen a unos dos meses de estudio constante o a referidos. Es criterio sin datos de usuarios. | ECONOMIA §2.2–2.4 |
| 4 | **Sin migración.** El derecho es la misma fila `certification_purchases` (`source="credits"`, `price_usd=0`, `external_ref="credits:<request_id>"`). Es único por usuario y track, así que repetir la petición o haber pagado ya con Paddle no cobra dos veces. Un reembolso de Paddle no lo toca: busca por id de transacción. El gasto queda en el ledger como `spend_certification`. | `test_certification_credits.py` (11 tests, 5 mutaciones en rojo) |
| 5 | Con el cobro apagado, desbloquear responde 409 `certification_unlock_not_required` sin cobrar, porque el examen ya es gratis. Sin banco reservado responde 409 `certification_not_available`, también sin cobrar. | idem |
| 6 | La app nativa no lo ofrece, como no ofrece el pago (ADR-77). Si una tienda lo permitiera con créditos ganados, lo decide el dueño. | `MockExamScreen.tsx`, `canSell()` |
| 7 | **Pendiente de S4 y del dueño:** las condiciones de los créditos (`docs/legal/credits_terms_*`, `legal.*`) dicen en qué se gastan y no nombran este sumidero. Su redacción publicada es de S4 (ADR-55). | — |

## ADR-84 — Titular en los textos legales, qué se cobra en noviembre y banco reservado (DUEÑO, 2026-10-29)

**Origen.** El plan maestro del 2026-10-29 («de producto en producción a primeros ingresos»), revisado en
`youthful-allen` contra el repo. El dueño eligió entre opciones: «Nombre solo donde la ley obliga», «Las dos»,
«Esperar a las 821», y después: «las 800 y pico reservadas las voy a agregar inmediatamente», «el contenido de
último» y su nombre legal.

| # | Decisión | Hechos |
|---|---|---|
| 1 | **El nombre legal del dueño sale solo en el bloque «Responsable y vendedor»** de Privacidad, Términos y Reembolso: «Federico Galindez Tarricone, persona física». El resto de los textos sigue diciendo «el equipo de Whetzy». Enmienda la decisión del 2026-10-28 (textos sin titular) solo en ese bloque. | El RGPD, art. 13.1.a, pide «la identidad y los datos de contacto del responsable», y `/privacy` no nombraba a nadie (búsqueda de «responsable» y «controller» en `frontend/src/i18n`, 2026-10-29). Paddle revisa que el vendedor de los Términos coincida con el de la cuenta (página de socios de Paddle y un rechazo publicado; no está en su página pública de verificación, que confirma que particulares y autónomos no pasan verificación de empresa). Una sola constante: `frontend/src/lib/legalOperator.ts`. Cuando haya empresa (ADR-61 §22), cambia ahí. Sin dirección postal todavía (CAN-SPAM, ADR-58: el correo comercial sigue apagado). |
| 2 | **En noviembre se venden las dos cosas**: Pro (14,99 $/mes, ADR-41), con el cupo de Free encendido al abrir el cobro (`FREE_DAILY_QUOTA_ENABLED`, 30 preguntas nuevas y 5 lecciones al día), y la certificación (39,99 $ o 3.000 créditos, ADR-49/83) cuando su banco reservado esté completo (#3). | Los simulacros y los repasos quedan fuera del cupo (`content_quota.py`). Nada se cobra hasta que Paddle tenga el checkout activo (H.29). |
| 3 | **La certificación espera a las 821 reservadas**; ADR-54 no cambia. Las añade el dueño de inmediato. | `catalog_coverage.py` (2026-10-29): CLF-C02 96/130 reservadas y 348/300 de práctica; AIF-C01 116/130 y 225/300. El examen certificador se abre con `MOCK_EXAM_RESERVED_POOL_ENABLED` (global, `certification.py:78`). |
| 4 | **El contenido nuevo hecho por las sesiones va el último**: la espera sigue (ADR-62 propuesto). **Enmendada el mismo día por ADR-85.** | — |

---

## ADR-85 — Vuelve el contenido nuevo, por lotes y empezando por la práctica de certificación (DUEÑO, 2026-10-29)

**Origen.** El dueño, en el chat del 2026-10-29: «toma el control total. procede con contenido».
Sus respuestas a la pregunta de la sesión, ese mismo día: primero la práctica de certificación,
y por Workflow «por lotes», con la sesión parando antes de cada lote nuevo para dar el coste real.

| # | Decisión | Dónde |
|---|---|---|
| 1 | **Termina la pausa de ADR-62** (contenido nuevo en espera por consumo de tokens, firmada el 10-22). Se vuelve a escribir contenido con el método de ADR-59: escribe Sonnet desde un fragmento de la fuente, revisa Sonnet en adversario y corrige Sonnet | `PLAN_CONTENIDO.md` |
| 2 | **Enmienda ADR-84 #4** («el contenido que producen las sesiones va el último»): ahora va en paralelo a los PR de producto | — |
| 3 | **Orden:** primero las 113 preguntas de práctica que faltaban en las certificaciones (AIF-C01 +75, PCEP +33, AZ-900 +5). Después, los tracks a 32 × 10. Las 821 reservadas siguen siendo del dueño (ADR-84 #3) | `catalog_coverage.py` |
| 4 | **Un lote = un track = un PR.** La sesión para e informa antes de cada lote nuevo: aceptadas, descartadas, defectos por etiqueta, tokens reales y coste por pregunta. El lote siguiente espera al «sí» del dueño | `PLAN_CONTENIDO.md` §7 |
| 5 | **Qué es una gemela** (dueño, 2026-10-30, en el chat tras el §7 de #375): una pregunta que evalúa el mismo hecho, con la misma respuesta o trampa, que otra de la **misma certificación** (práctica o simulacro reservado) o de **otra certificación**. Repetir un hecho de un track de aprendizaje (p. ej. el track01 en PCEP) es refuerzo, no gemela. Lo que se evita es filtrar el simulacro y duplicar la práctica de un examen | `docs/PLAN_CONTENIDO.md` §7 (lote 2) |

---

## ADR-86 — Serie 53: Whetzy idéntico a las maquetas neón; la ejecuta `dreamy-faraday` (DUEÑO, 2026-10-30; sustituye ADR-82 #3 y #4 en lo visual)

**Origen.** El dueño aprobó con ChatGPT un acabado «neón» (navy `#0A0E1A`, azul eléctrico, cristal, brillos,
iconos y piezas 3D) y lo quiere idéntico en toda la app, como máxima prioridad y sin conflictos con la serie 52.
Subió los 25 PNG a `master` (`75b8ba8`); esta sesión los ordenó en `docs/design/neon/` (#371). Pidió que la otra
sesión autorizara el trabajo. Esa sesión no dijo ni sí ni no: estaba ocupada con el CI de #367. Al preguntarle
cómo seguir, el dueño eligió «Autorizo yo» (2026-10-30).

| # | Decisión | Hechos |
|---|---|---|
| 1 | **La serie 53 la ejecuta la sesión `dreamy-faraday`.** `youthful-allen` deja la UI de pantallas, hace el §7 adversario de cada PR de la serie y sigue con contenido y con 52.2 y 52.6. **Sustituye ADR-82 #3** («la serie la ejecuta esta sesión; la otra queda en solo lectura») para lo visual. | Autorización del dueño en el chat de `dreamy-faraday`, 2026-10-30 |
| 2 | **52.4, 52.5 y 52.7 pasan a la serie 53.** Quedan en TODO con un puntero a su fila nueva y se cierran cuando se fusione esa fila. **52.6 se queda en la serie 52**: no es acabado visual, sino datos (Wilson, rango calibrado) y una enmienda de ADR-60 que firma el dueño. **52.2 también se queda**: falta `Illustration`, un componente nuevo, y N1 solo cambia el estilo de los que ya existen. | `ledger.py series 52` |
| 3 | **Brillo y cristal.** Las maquetas neón los ponen en casi todas las tarjetas. **Sustituye ADR-82 #4** (cristal solo en la barra superior, brillo solo en la pieza de foco): ahora mandan las maquetas. Sigue valiendo el dial de efectos (ADR-82 #7): `data-fx="0"` y `prefers-reduced-transparency: reduce` apagan cristal y brillos. El relieve de ADR-72 se mantiene donde la maqueta lo muestra. | `lib/fxLevel.ts`, `global.css` |
| 4 | **Lo que no se copia, aunque salga en una maqueta.** El comportamiento y los textos son los de la app: ADR-60 (sin porcentajes del modelo), datos reales del examen (CLF-C02: 65 preguntas y 90 minutos, sus 4 dominios), `publicCopy.honesty`, contraste AA (axe en e2e), sin logos de marca, cabecera con 🔥, ⚡ y ⚙ (sin campana) y el icono y el logo oficiales sin tocar (decisión del dueño). | `docs/design/neon/README.md` |
| 5 | **Tema oscuro y claro**, los dos (dueño, 2026-10-30). Las maquetas solo existen en oscuro; la versión clara se deriva en código del mismo sistema y se enseña al dueño en capturas antes de pedir la fusión. | — |
| 6 | **Arte de ChatGPT.** Iconos y piezas salen de las hojas aprobadas. La guarda `iconosPropios` exige hoy una procedencia de Canva; la oleada de arte (53.2) la amplía a OpenAI tras leer sus términos, en un PR pequeño y propio. | `frontend/src/test/iconosPropios.test.tsx` |
| 7 | **Orden por el recorrido del alumno**, un PR por oleada con preview de Cloudflare Pages y capturas antes, después y maqueta a 390 px: 53.0 maquetas y ADR → 53.1 reacabado global → 53.2 arte → 53.3–53.12 pantallas. 53.0–53.2 van en serie; las de pantallas, en paralelo y con ficheros disjuntos. | Plan de la sesión, aprobado por el dueño el 2026-10-30 |
| 8 | **Ampliación v2 (dueño, 2026-10-31).** El dueño mandó en el chat una guía de estilo (tipografía, paleta, espaciado, radios, sombras, componentes, estados, gráficos, avatares, efectos), dos hojas de iconos nuevas («Básicos» 16, «Avanzados» 17) y una maqueta nueva de la landing, y pidió llevar a toda la app lo que no hay. Oleadas nuevas: 53.13 sistema v2, 53.14 iconos v2, 53.15 landing v2, 53.16 repaso v2 de 53.1–53.8; 53.9–53.12 se hacen ya con v2. **De la landing se copia el diseño, no los datos**: ni testimonios inventados, ni «12.153 estudiantes», ni «75 % mejora», ni Pro a 9,99 $ (son 14,99 $, `lib/plans.ts`), ni otro reparto de funciones por plan (ADR-49); sin testimonios hasta que existan de verdad (#4, `publicCopy.honesty`). Los PNG originales los subió el dueño el mismo día (`docs/design/neon/v2/`). La norma que se aplica está en **ADR-87**. | Respuestas del dueño en el chat de `dreamy-faraday`, 2026-10-31 |

## ADR-87 — Sistema de diseño global v2: una sola norma para toda la app (DUEÑO, 2026-10-31; amplía ADR-86)

**Origen.** El dueño subió tres PNG de ChatGPT, con su C2PA de OpenAI, y una especificación de sistema de diseño.
Los PNG están en `docs/design/neon/v2/`:
- `30-landing-v2.png`;
- `31-iconos-v2-y-guia-de-estilo.png`;
- `32-objetos-3d-v2.png`.

Pidió: «analiza esto y toma lo que veas que nos puede hacer mejorar y es coherente». Esta ADR es lo que se toma,
contrastado con el código el 2026-10-31, y lo que no.

| # | Decisión | Hechos |
|---|---|---|
| 1 | **Orden: tokens → componentes globales → pantallas → efectos por flujo.** Las pantallas cambian sobre todo a través de los tokens y los componentes, no una a una. Oleadas: 53.13 (tokens y componentes), 53.14 (bibliotecas de arte), 53.15 (landing v2), 53.16 (repaso de 53.1–53.8), 53.9–53.12 (pantallas que faltan) y 53.17 (efectos). | Especificación del dueño, §5 y §7 |
| 2 | **Dos bibliotecas independientes.** `public/iconos/` es la funcional: navegación, botones, estados, rutas y campos. `public/arte/` es la decorativa: objetos 3D, piezas y portadas para la landing, los estados vacíos y las cabeceras. Un objeto 3D no se usa como icono, ni un icono como ilustración. | Ya existían las dos carpetas (53.2); la guarda llega en 53.14 |
| 3 | **Paleta v2** en oscuro. **El azul domina, el violeta da profundidad y el magenta solo va en detalles**; nunca todos a la vez. Se adopta cada valor que pase `tokens.contraste` (AA). Donde un color crudo no llegue a 4,5:1 sobre su fondo, se quedan sus tokens `*-text`. El tema claro se deriva igual que en ADR-86 #5. | Ver la tabla de la paleta debajo |
| 4 | **Inter como única tipografía.** Sale Bricolage Grotesque de los títulos: una fuente web menos y una sola voz. Escala, con el tamaño de escritorio / móvil y el peso: H1 48/34 (700), H2 32/27 (650), H3 24/21 (600), título de tarjeta 18/17 (600), texto 16/15 (400), secundario 14/13 (400), etiquetas 12 (600), botones 15 (600), legal 12 (400). No más de tres pesos por pantalla. Interlineado 1,5–1,6 en texto largo y 1,15–1,25 en títulos. **Enmienda ADR-79 #6** en la familia y los tamaños; su disciplina (solo tokens, sin literales) sigue. | `--le-font-display` hoy es Bricolage (`design-tokens.css`) |
| 5 | **Espaciado de 8 px:** XS 4 · S 8 · M 16 · L 24 · XL 32 · 2XL 48 · 3XL 64 · 4XL 96. Margen de 20 px en móvil y de 40–64 px en escritorio. 64–96 px entre secciones de la landing. 16 px entre tarjetas y 20–24 px de padding dentro. 8 px entre título y descripción. 16 px entre campos. | — |
| 6 | **Radios:** botones 12 px, chips 999, tarjetas 16, modales 20 y contenedores 24. **Excepción:** el botón principal sigue en píldora, porque así lo muestran todas las láminas aprobadas y la landing v2. | `--le-radius-card` hoy son 20 px |
| 7 | **«Si todo brilla, nada destaca».** Sombras `card`, `glow` y `active`, y bordes `default` (#203454) y `active` (#00D5FF). El halo se reserva para la pieza de foco, lo elegido y lo activo. Las tarjetas normales llevan línea y sombra, sin halo. Corrige que 53.1–53.8 pusieran halo en casi todas las tarjetas, y se corrige en el token (`--le-neon-glow`), no pantalla a pantalla. <br>**Enmendado por el dueño el mismo día (opción A, «idéntico a los PNG»):** toda tarjeta lleva la línea azul eléctrica y un halo azul, como las maquetas; el foco, lo elegido y lo activo, el halo cian más fuerte (`--le-neon-glow-strong`). Sigue en el token y lo vigila `tokens.neon`. | Especificación §2 |
| 8 | **Movimiento en tokens:** hover 150 ms, pulsar 100, pestaña 200, modal 250, entrada de tarjeta 350, página 300 e ilustración flotante 4–7 s. Curva `cubic-bezier(0.2, 0.8, 0.2, 1)`. Todo tras `prefers-reduced-motion` y el dial `data-fx`. Nada infinito sin `fx-budget` (46.16). Ningún efecto retrasa una acción. | `lib/motion.ts`, `motionGuard` |
| 9 | **Componentes globales.** El mapa de la especificación a lo que ya existe: AppHeader = `TopBar`; BottomNavigation = `BottomNav`; Primary y SecondaryButton = `Button`; GlassCard = `Surface`/`Card`; ProgressBar, Modal, EmptyState y LoadingState, los existentes; StatCard = `StatTile`. **Nuevos:** StatusChip con cinco estados (éxito, en proceso, advertencia, error e info); `QuestionOption`, que unifica las cuatro opciones duplicadas de Quiz, Duelo, Prueba de nivel y Examen; `Pagination`; `AvatarGroup`; Input con icono; `Select`; y gráficos de barras, donut y línea. Todos en `/_ui`. | `components/common/`; `.option` repetida en 4 hojas |
| 10 | **Efectos por flujo** (53.17), cada uno tras el dial. La landing puede ser espectacular; el quiz, rápido y limpio; los resultados, claros; y la administración, densa y sin efectos decorativos. <br>- **Landing:** entrada escalonada, cubos flotantes lentos, parallax suave, elevación al pasar el ratón, cifras que cuentan al aparecer y FAQ en acordeón. <br>- **Hoy:** partículas y un destello verde breve al completar una misión. <br>- **Rutas:** el camino se ilumina según el dominio; el nodo activo late. <br>- **Detalle de habilidad:** lo bloqueado, con desenfoque ligero. <br>- **Lección:** la salida aparece línea a línea. <br>- **Quiz y simulacro:** confirmación en modal con el fondo desenfocado. <br>- **Resultados:** barras que crecen al entrar. <br>- **Certificado:** borde metálico y sello verde. <br>- **Checkout:** selección en cian y éxito animado. <br>- **Perfil y ranking:** borde del avatar según el nivel y transiciones de posición. | Especificación §4 |
| 11 | **Lo que no se copia,** además de ADR-86 #4: <br>- el logotipo ⚡ de las láminas v2: el logo oficial se queda (decisión del dueño); <br>- el chip «Beta», mientras no sea un estado declarado; <br>- testimonios; <br>- cifras de uso inventadas («12.153 estudiantes», «75 % mejora»); <br>- etiquetas de popularidad sin datos; <br>- precios y funciones distintos de `lib/plans.ts` y ADR-49. | `publicCopy.honesty`, ADR-49 |

La paleta v2 (#3):

| Token | Color | Uso |
|---|---|---|
| Fondo | #0A0E1A | Fondo general |
| Superficie | #101A2E | Tarjetas |
| Superficie elevada | #14213B | Modales y tarjetas destacadas |
| Primario | #00D5FF | Botones principales |
| Secundario | #287BFF | Bordes y selección |
| Violeta | #8B5CFF | Acentos y gradientes |
| Magenta | #EC4CFF | Detalles decorativos |
| Texto | #F5F7FF | Texto principal |
| Texto secundario | #A4B4D0 | Texto secundario |
| Borde | #203454 | Separadores |
| Éxito | #22C55E | Correcto |
| Error | #EF4444 | Incorrecto |
| Aviso | #F59E0B | Advertencias |


## ADR-88 — «Idéntico a la maqueta»: qué significa y cómo se mide (DUEÑO, 2026-10-31; amplía ADR-86 y ADR-87)

**Origen.** Tras la primera landing v2 en producción (#383), el dueño preguntó si era «realmente idéntica» y si
llevarlo a toda la app era «un reto o imposible». Señaló:
- el espaciado;
- los fondos de las tarjetas;
- los tamaños;
- los efectos;
- la posición de los objetos;
- los colores;
- el fondo.

Respondió: «Idéntico es todo lo que describes».

| # | Decisión | Hechos |
|---|---|---|
| 1 | **Idéntico** quiere decir que la pantalla y su maqueta, vistas lado a lado al ancho de la maqueta, tienen la misma **composición, proporciones, espaciado, fondo, fondos de tarjeta, tamaños entre piezas, colores, efectos y posición de los objetos**. | Definición del dueño en el chat de `dreamy-faraday` |
| 2 | **Mandan sobre la imagen:** <br>- los datos reales (ADR-86 #4 y ADR-87 #11); <br>- la legibilidad: el cuerpo nunca baja de 14 px ni lo pequeño de 11 px, y el contraste AA lo comprueba axe; <br>- la función. <br>Una maqueta generada por IA no es una especificación: sus textos inventados y su letra pequeña no se copian. | Lo medido en `30-landing-v2.png` (#384) |
| 3 | **Método:** <br>- medir la maqueta sobre una cuadrícula; <br>- llevar cada medida a una unidad proporcional (`--u`, como en la landing); <br>- comparar lado a lado al ancho de la maqueta y a 390 px; <br>- adjuntar esa comparación en el PR, que es la prueba de cada pantalla. | #384 |
| 4 | **Pantallas sin maqueta.** No pueden ser idénticas a nada. El dueño decide si las genera él con el mismo estilo o si se derivan y se le enseñan **antes** de construirlas. **Eligió B, derivarlas (2026-10-31).** Se hace una lámina por flujo en `docs/design/neon/derivadas/`, con su HTML y su PNG (`scripts/disenio/render_laminas.cjs`). Una lámina aprobada pasa a ser la maqueta de esas pantallas. Lo mismo vale para el tema claro y para el escritorio de las pantallas de la app: las láminas 00–03 solo existen a 390 px y en oscuro. | Inventario en `docs/design/neon/README.md` |
| 5 | **Una oleada por flujo**, en el orden del alumno (plan de la serie 53), cada una con su comparación y con `check-deployed` al fusionar. | ADR-86 |

## ADR-89 — Control total del dueño para cerrar la serie 53: las pantallas sin maqueta se construyen con el lenguaje neón, sin lámina previa (DUEÑO, 2026-10-31; enmienda ADR-88 #4)

El dueño escribió el 2026-10-31, tras fusionar el #387: «procede con todo hasta el final, deja los test para el final, hazlo lo más rápido y perfecto posible […] toma el control total y todas las decisiones».

| # | Decisión | Fuente |
|---|---|---|
| 1 | **Sin lámina previa.** Para las 25 pantallas que no tienen maqueta, la lámina derivada que aprobaba el dueño (ADR-88 #4) la sustituye la propia pantalla, construida con el lenguaje neón que ya fijan las láminas 00–03 y D1. El brief de ese lenguaje, con sus reglas, va al PR. Las decisiones de forma las toma la sesión y quedan declaradas en el PR, pantalla por pantalla. | Mensaje del dueño del 2026-10-31 |
| 2 | **Sigue en pie todo lo demás:** <br>- los datos reales y ADR-60; <br>- AA; <br>- no quitar información ni funciones (lo largo va tras «Más información»); <br>- `master` lo fusiona el dueño (ADR-45). | ADR-45, ADR-60, ADR-88 #2 |
| 3 | **Pruebas al final, no fuera:** la oleada se prueba entera antes del PR. Eso incluye Vitest, `tsc`, oxlint, `check_docs`, la suite visual con axe y la comparación de capturas. | CLAUDE.md, «Evidencia ejecutable o no pasó» |

## ADR-90 — Modelos de autoría y revisión: Haiku 5.5 escribe y revisa bajo la puerta G1 (PROPUESTA, 2026-10-31; **RETIRADA por el dueño el 2026-11-06**, ADR-99 #1: sigue ADR-59, Sonnet escribe y revisa)

**Origen.** El dueño, en el chat del 2026-10-31, pidió que Haiku 5.5 haga la autoría de contenido
y también la revisión, con todo documentado para poder auditarlo. Sus respuestas a las preguntas de
la sesión: prueba de detección antes de producir nada; canal `Workflow` con la suscripción, sin
clave nueva ni Batch API (H.48).

**Decisión propuesta (transcrita, no ampliada).**
1. **Haiku 5.5 (`claude-haiku-5-5`) escribe y revisa** contenido para el alumno. Cada línea de
   procedencia registrará el modelo que escribió y revisó: la forma de hacerlo dentro del repo está
   abierta (ver «Procedencia»).
2. **Condición: puerta G1.** Haiku revisa solo si, en la prueba de detección sobre el banco de
   defectos conocidos (`scripts/content_qa/known_defects/`), detecta casi lo mismo que Sonnet 5.5.
   Los umbrales de G1 los fija el dueño **antes** de correr la prueba. Si G1 no se cumple, Haiku
   escribe y Sonnet 5.5 revisa (Plan A de `PLAN_CONTENIDO.md`).
3. **Lo que no cambia sin firma:** ADR-52 y ADR-59 siguen vigentes hasta firmar esta ADR. Enmienda
   propuesta de la tabla de modelos de `CLAUDE.md` y de `PROTOCOLO_VERIFICACION.md` §2. Ninguna de las
   dos se edita en esta propuesta.
4. **Pilotos previos (hechos del repo).** Haiku 4.5 falló dos pilotos de escritura: track28 (7 de 10
   con problema) y 39.37 (6 de 10 redundantes). Haiku 5.5 no tiene piloto en el repo.
5. **Puertas que no cambian:** `CATALOGO_MAESTRO.md` §7, `scripts/content_qa/` y la revisión
   adversaria de otro agente (`PROTOCOLO_VERIFICACION.md` §7). Un lote nunca pasa solo por el modelo
   que lo escribió.

**Procedencia (decisión provisional del dueño, 2026-10-31).** La procedencia del repo usa roles
(«escritor», «revisor 1», «revisor 2», «auditor»), con el mapeo a modelos fuera del repo, hasta que el
dueño diga otra cosa. Las reglas del repo prohíben identificadores de modelo en artefactos del repo;
la alternativa de poner el id real dentro del repo queda abierta.

**Fuera de esta ADR.** Tamaño por track (ADR-91) y formato de la lección larga (ADR-92).

## ADR-91 — Tamaño por track según su temario, no por la media del mercado (PROPUESTA, 2026-10-31; **FIRMADA solo para track01–03 el 2026-11-06**, ADR-99 #2: el resto sigue en 32 × 10)

**Origen.** El dueño, 2026-10-31: el tamaño de cada track se decide por el temario de ese track, no
por la media del mercado. Rompe la regla de 300 preguntas de práctica por certificación.

**Decisión propuesta (transcrita).**
1. **Meta por track según su temario.** Cada track tiene su meta propia, calculada desde el mapa de
   skills a nodos del temario (fila 37.21), que aún no existe para todos los tracks.
2. **Sustitución.** La meta de volumen de ADR-54 (32 skills × 10 preguntas por track, y práctica de
   certificación ≥ 300) queda sustituida por esta ADR. Las cifras de ADR-54 se conservan como
   historia.
3. **Sin número nuevo todavía.** Esta propuesta no fija cifras por track. Empezar por los tres tracks
   de Python (01–03), que comparten un temario de 87 nodos. Las cifras salen del mapa, no de esta ADR.
4. **Competencia como referencia secundaria** (`COMPETENCIA.md` §A.2d). No sirve como meta: no se
   encontró duración por lección ni visuales de ningún competidor.

**Guardas afectadas (no se tocan sin firma).** `scripts/metas_catalogo.json`,
`scripts/catalog_coverage.py`, `backend/tests/test_cobertura_plan.py`, `scripts/audit_tracks.py` y la
frase de `CATALOGO_MAESTRO.md` §7. Mover la regla exige esta ADR firmada.

## ADR-92 — Lección larga: formato, esquema y autoría (PROPUESTA, 2026-10-31; **FIRMADA por el dueño el 2026-11-06**)

**Origen.** El dueño, 2026-10-31: lecciones mucho más largas y ricas que las actuales, y con visuales.
Sus respuestas a las preguntas de la sesión: el esquema es un campo nuevo en la misma fila de la
lección; la lección corta no se toca.

**Decisión propuesta (transcrita).**
1. **Dos versiones por lección.** La corta sigue igual. La larga es un campo nuevo en la misma fila.
2. **Quién escribe.** Según ADR-90 (Haiku 5.5, bajo G1). Si G1 no se cumple, Sonnet 5.5.
3. **Cierra la pausa de lecciones** de ADR-70 #5 y la deuda H.55 cuando el dueño firme.

**Propuestas de la sesión, no decididas por el dueño** (`[Guessing]`, sujetas al piloto):
- Bloques tipados: escenario, concepto, ejemplo resuelto con pasos (código ejecutado), visual,
  errores típicos, 1–2 mini-preguntas reutilizadas del banco, resumen y fuentes para profundizar.
- Tamaño orientativo de 1.200 a 1.800 palabras. El rango real sale del piloto de 10 lecciones.
- Visuales como datos con el componente propio y los tokens del tema. Texto alternativo ES/EN
  obligatorio. Sin imágenes de stock ni generadas, y sin librerías nuevas.

**Estado actual, citado del plan y no re-medido aquí.** 730 lecciones; cuerpo de 151 a 300 palabras
(mediana 217); sin campo de visual.

**Bloqueos.** Cualquier cambio de esquema, migración, cargador o pantalla (Fase 5 del plan) exige
`[S1] NECESITO` en el issue #89 y aviso a la sesión de la serie 53 (dueña de la UI de Lección).

**Firma (dueño, 2026-11-06, en el chat de la sesión coordinadora).** El dueño firmó esta ADR sobre la
línea del plan de contenido «solo versión corta; la larga es ADR-92, sin firmar» («actualízalo con esto
firmado»). Queda decidido lo numerado 1–3: dos versiones por lección con la larga como campo nuevo en la
misma fila, la corta intacta; termina la pausa de lecciones de ADR-70 #5 y H.55 pasa a decidida. Con la
puerta G1 en rojo (`docs/AUDITORIA_CONTENIDO_2026-10-31.md` §3), el punto 2 resuelve hoy en **Sonnet
escribe y revisa** (ADR-59; ADR-97 #4 si escribe Haiku). **No queda firmado** lo marcado como propuesta
de la sesión (bloques tipados, 1.200–1.800 palabras, visuales como datos): lo fija el piloto de 10
lecciones largas que exige `PLAN_CONTENIDO.md` §5.4. El piloto Haiku 5.5 del 2026-11-01 (rama
`claude/haiku-piloto-2026-11-01`, 6 de 10 contra un criterio de 8 de 10) **no cuenta como ese piloto**:
hay que repetirlo con el modelo que esta firma deja vigente. ADR-90 y ADR-91 siguen como propuestas.

## ADR-93 — Sistema visual v3: Manrope, escala 32/24/18/16/14/12/11, paleta y estados; sin barra de escritorio (DUEÑO, 2026-10-31; enmienda ADR-87 #3, #4 y #6)

Decisiones que el dueño dio en el chat de la sesión `youthful-allen` y transcribió en `docs/design/neon/v3/README.md` (rama `claude/youthful-allen-i8k7zb-neon-v3`). En `dreamy-faraday` las mandó aplicar («procede») y descartó la barra superior de escritorio («descartalo Barra superior de escritorio»).

| # | Decisión | Dónde |
|---|---|---|
| 1 | **Navegación:** la barra inferior sigue con 5 pestañas (Hoy, Rutas, Practicar, Ranking, Tú), sin «Tienda». **Sin barra superior de escritorio:** la app sigue siendo de una columna. | `BottomNav.tsx`, sin cambios |
| 2 | **Manrope** es la única familia de la interfaz, alojada en local (`@fontsource-variable/manrope` 5.3.0) y sin CDN. Inter queda instalada solo para `scripts/generate-icons.mjs`, porque el icono y el logo oficiales no se tocan. | `global.css`, `--le-font` |
| 3 | **Escala:** H1 32 · H2 24 · H3 de tarjeta 18 · secundario 16 · texto 14 · auxiliar 12 · etiquetas 11 (`--le-fs-3xl … xs`). Titulares a 800, que es el máximo de Manrope (`--le-fw-black`). | `design-tokens.css` |
| 4 | **Paleta:** <br>- superficie `#101A30` y tarjetas `#121E35` (`--le-card`, aparte de `--le-surface-2` para que los escalones s1→s3 sigan distinguiéndose); <br>- bordes `#1D477A`; <br>- azul `#087BFF` y violeta `#885BFF`; <br>- texto `#F3F6FF` y `#A3B2CC`. <br>Fondo `#0A0E1A` y cian `#00D5FF`, sin cambios. | `design-tokens.css` |
| 5 | **Estados (oscuro):** <br>- en desarrollo `#20C5F5`; <br>- fuerte `#20D99A`; <br>- evidencia insuficiente `#F16B73`; <br>- sin practicar `#8491A8`; <br>- en espera `#64748B`. <br>El rojo no indica «no practicado». En claro, los mismos papeles con tonos que pasan AA sobre blanco. | `--le-band-*` |
| 6 | **Radios:** tarjeta principal 20 (`--le-radius-card`); estándar 16 y botón 12, sin cambios. | `design-tokens.css` |

## ADR-94 — Vender el resultado, no la receta: qué se publica del motor adaptativo (DUEÑO, 2026-11-01; enmienda ADR-71 y ADR-80 §E)

El dueño dio la regla el 2026-11-01: «debes vender la superioridad del resultado, no revelar la receta que lo produce […]. No publicaría cómo funciona internamente, qué algoritmos utiliza, cómo combina sus señales ni cómo calcula sus estimaciones.» Y pidió el texto del landing, que se aplica aquí (ES y EN nativos; el lema también se traduce: «Aprende. Demuestra. Evoluciona.»).

| # | Decisión | Dónde |
|---|---|---|
| 1 | **Se publica:** el aprendizaje adaptativo y qué aporta, la evaluación personalizada, el seguimiento del progreso, la identificación de debilidades y **las limitaciones metodológicas** (qué no puede concluir). **No se publica:** los nombres de los algoritmos, fórmulas, pesos y umbrales, cómo se seleccionan y secuencian las preguntas, la calibración y los parámetros, ni la arquitectura del motor. | Tabla del dueño |
| 2 | **Landing**, en el orden del dueño: hero → demo → preparación adaptativa → evaluación (con los tres estados por dominio) → certificaciones → precios → filosofía y confianza → CTA. Titular «No solo estudies. Sabe dónde estás.» y «No te vendemos la ilusión de estar listo». Fuera el «75 %», que era el objetivo de acierto del selector (ADR-71 lo permitía como parámetro fijo; ya no) y la tarjeta «Algoritmos publicados». | `LandingScreen.tsx`, `landing.*` |
| 3 | **`/evidence` se queda como página de transparencia, sin receta:** qué mide Whetzy, qué no puede concluir, de dónde salen las preguntas y dónde vamos por detrás. Salen el inventario de modelos, los parámetros, la calibración, el benchmark y las cifras del simulador (`lib/engineSim.ts` y su test). | `EvidenceScreen.tsx`, `evidence.*` |
| 4 | **Textos del alumno sin nombres de modelo:** informe de dominio, preparación, política de privacidad (misma información, sin nombrar los modelos: es texto legal, ADR-55, y va a la fecha de la política) y las claves huérfanas de Elo en Hoy y Perfil. | `report.method`, `readiness.ctaSubtitle`, `legal.privacyL3` |
| 5 | **Blog:** los dos artículos que contaban la receta (motor y fórmula del repaso) se reescriben, en los dos idiomas, hablando del resultado y de las limitaciones, con slug nuevo y sin nombres: `how-whetzy-adapts` y `reviews-at-the-right-time`. La comparativa deja de nombrar BKT y FSRS. Decisión del dueño: reescribir, no retirar. Los slugs antiguos dejan de existir. | `content/blog/**` |
| 6 | **Se queda privado, y puede nombrar los modelos:** el repo, los docs internos, el panel de administración y la documentación técnica. Lo vigila `publicCopy.sinReceta`: ningún texto i18n del alumno (salvo `admin`) ni ningún artículo del blog nombra un algoritmo, y la landing no publica el umbral. | `publicCopy.sinReceta.test.ts` |
| 7 | **Tres niveles:** público (qué consigue el alumno y por qué es distinto), privado (algoritmos, parámetros, lógica de selección, metodología interna) y validación (resultados, calidad de las evaluaciones y evidencia de que el sistema funciona; se publican las conclusiones, no el método). | Tabla del dueño |

## ADR-95 — Command Center: sin escritura en producción, costes de IA con fuente verificable y módulos futuros condicionados (DUEÑO, 2026-11-01; transcrita)

Decisiones que el dueño dio en el chat de la sesión del Command Center (`wonderful-pasteur`) el 2026-11-01, después de revisar el PR #363 (fusionado ese mismo día), y sus respuestas a cuatro preguntas de la sesión. La sesión las transcribe; el dueño confirma su fidelidad al fusionar este PR (mismo procedimiento que el ADR-61). Se numera 95 porque el 94 lo tomó la serie 53 ese día.

| # | Decisión | Dónde |
|---|---|---|
| 1 | **Modelo B rechazado por ahora.** El Content Studio mantiene el flujo por parche descargable (`git apply`). **Sin permisos de escritura sobre producción y sin capacidad de crear PR directamente desde el Command Center.** El propietario conserva el control de los cambios (refuerza ADR-45). | `docs/COMMAND_CENTER.md` §6 |
| 2 | **Contabilidad, SEO y experimentos, pospuestos.** No se construye ningún panel sin fuentes de datos verificables; no se inventan métricas ni se usan estimaciones como si fueran datos. | filas 54.3–54.5 |
| 3 | **Costes de IA: instrumentación prioritaria.** Registrar proveedor, modelo, tokens de entrada y salida, latencia, errores y coste **cuando exista una fuente de precios verificable**. Sin históricos ni costes inventados. | fila 54.1 |
| 4 | **Esas capacidades no salen de la visión del Command Center**: quedan documentadas como módulos pendientes de integración y condicionadas a disponer de fuentes fiables. | filas 54.3–54.6, `docs/COMMAND_CENTER.md` §7 |
| 5 | **El Command Center crece según las necesidades reales de Whetzy**, no por acumular pestañas, gráficos o funcionalidades. Criterio para aceptar cualquier fila futura: qué decisión concreta ayuda a tomar y con qué dato verificable. | `docs/COMMAND_CENTER.md` §7 |
| 6 | **Se registra la serie 54.** No existía (la más alta era la 53 y ADR-54 es el catálogo 32 × 10); el dueño pidió «continuar con el alcance aprobado de la serie 54» y eligió que la cree la sesión con este contenido. | `docs/AUTONOMOUS_STATE.md` §54 |
| 7 | **Un bloque por vez** (palabras del dueño). Cómo lo aplica la sesión, y eso es interpretación suya: un PR por bloque, y la instrumentación (54.1) no empieza hasta que se fusione el bloque documental (54.0). | procedimiento |
| 8 | **El registro de llamadas a un LLM no guarda a la persona**: sin `user_id`, y tampoco el texto del prompt ni de la respuesta. Solo la llamada (proveedor, modelo, tokens, latencia, error, coste). El coste por usuario, si hace falta, sigue saliendo de `tutor_usage`. | fila 54.1 |
| 9 | **El primer bloque solo registra**: sin pantalla nueva. La lectura en Operación es la fila 54.2, y solo cuando haya datos que mirar. | filas 54.1 y 54.2 |

**Qué NO queda decidido (y por tanto no se hace):**
- **Los precios.** El repo no tiene ninguna tabla de precios de LLM. Los aporta el dueño con su fuente y su fecha; hasta entonces el coste se guarda como `NULL`, nunca como 0 ni como estimación. La sesión no los escribe de memoria.
- **Retención de `llm_calls`.** No se incluye ninguna purga en 54.1; la tabla crece como mucho al ritmo de `LLM_DAILY_CALL_LIMIT` por proceso. Se revisa si el volumen lo pide.
  - **Nota de implementación (2026-11-28, PR #489 draft):** la cuota de llamadas LLM propuesta en esa rama se comparte por entorno y fecha UTC mediante `llm_daily_budgets` en PostgreSQL; el límite no se multiplica por worker cuando el cambio llegue a producción. La decisión de no añadir purga en 54.1 sigue vigente; esta nota no añade retención por usuario ni cambia el registro sin `user_id`.
- **Coste por persona exacto** (guardar `user_id`): rechazado por ahora (#8). Si se quisiera, es un bloque aparte con cambio en la política de privacidad y borrado en cascada.
- **Qué fuente concreta** desbloquea cada fila 54.3–54.6 (una integración contable, Search Console, una plataforma de experimentos…): la elige el dueño.

---

## ADR-96 — Enmienda propuesta a ADR-72 y ADR-82 #5: el camino de Rutas es una lista y su nodo no lleva relieve (propuesta de la sesión, 2026-10-31; **FIRMADA por el dueño el 2026-11-01**)

**Origen.** Al comprobar la documentación viva contra el código de `master` (`fd8f20f`) tras la serie 53, el camino de
Rutas que describen ADR-72 (por su plan, `PLAN_UI_AVANZADA.md` §8: «camino en zigzag por skill», fila 47.4) y ADR-82 #5
(«el relieve solo en botones primarios y nodos de ruta») ya no existe como se firmó. El cambio lo hizo la fila 53.5, en el
commit `b165267` («feat(53.5): elegir y aprender en neón…», fusionado en #379, `fd8f20f`), y su mensaje dice que es
decisión del dueño del 2026-10-30: «el camino es la lista de la lámina 1 (fuera el zigzag de 47.4)». **No se edita el
texto de ADR-72 ni el de ADR-82**: esta entrada solo deja la enmienda por escrito para que el dueño la firme o la
rechace.

| # | Dice lo firmado | Hace el código desde 53.5 | Se propone |
|---|---|---|---|
| 1 | ADR-72 y su plan §8: el camino de Rutas es un zigzag de nodos por skill dentro de cada módulo | `ProgressMap.tsx` pinta cada módulo como una lista de filas unidas por una línea, sin carriles; `SkillNode.tsx` es una fila (círculo con icono, nombre, estado en palabras, ›) con la misma etiqueta accesible y el mismo `data-testid="path-node"` | El camino de Rutas es la lista de la lámina 1 («Camino») de `docs/design/neon/`; el zigzag de 47.4 queda como historia |
| 2 | ADR-72 #1 y ADR-82 #5: el relieve que se hunde al pulsar está también en los nodos de ruta | `SkillNode.module.css` ya no compone `Pressable.module.css` ni lleva sombra de `--le-depth`; el relieve sigue en `Button` (`primary`, `success`, `danger`) | El relieve de ADR-72 #1 se limita a los botones y a las superficies que la maqueta muestra con él (ya lo dice ADR-86 #3: «se mantiene donde la maqueta lo muestra»); el nodo de ruta no lo lleva |
| 3 | ADR-72 y su plan: la vista «Currículo» y el glosario se conservan junto al camino (§8.1) | Siguen: `TracksScreen` conserva Camino, Currículo y Glosario | Sin cambio |

**Guardas que lo sostienen.** `progressMap.skills.test.tsx` («53.5: una fila por skill, en su orden y sin carriles de
zigzag»), `skillNode.test.tsx` y `neon.elegirAprender.test.ts`.

**Firma.** Firmada por el dueño el 2026-11-01 («acepta todo por el dueño», en el chat de la sesión coordinadora). Desde esa fecha el camino de Rutas es una lista y su nodo no lleva relieve; los textos de ADR-72 y ADR-82 no se editan y esta entrada es la que los enmienda.

---

## ADR-97 — Aceptación en bloque del 2026-11-01: las recomendaciones de la sesión coordinadora pasan a ser decisiones del dueño (DUEÑO, 2026-11-01)

**Origen.** El dueño escribió en el chat de la sesión coordinadora: «acepta todo por el dueño». Se entiende como la aceptación de lo que esa sesión dejó abierto con una recomendación (issue #89). No cubre acciones fuera del repositorio ni nada que dependa de un hecho sin comprobar.

| # | Decisión | Estado de lo ya hecho |
|---|---|---|
| 1 | **ADR-96 firmada** (el camino de Rutas es una lista; el nodo sin relieve). | Ya está así en el código desde 53.5. |
| 2 | **C-03.** Reactivar una cuenta con borrado RGPD pendiente responde 200, levanta solo la suspensión y el borrado sigue. Manda la decisión RGPD del alumno. | Implementado en #366 (`tests/unit/test_admin_fase0.py`). No se vuelve al 409. |
| 3 | **C-12.** El libro de transacciones de Paddle es fuente verificada de ingresos solo cuando tenga filas reales. Hasta entonces, las cifras de ingresos se rotulan «sin verificar». | Pendiente de implementar en el Command Center (serie 54). |
| 4 | **Contenido con Haiku (Plan C): opción B.** Todo lo que escribe Haiku pasa por revisión adversaria completa de Sonnet 5 antes de integrarse (ADR-52/59). Sin segunda ronda de Haiku sin esa revisión. | La sesión de contenido lo aplica en su propio chat. |
| 5 | **`is_internal`** se queda como bandera que marca el owner (sin regla automática). | Ya está en master (#366). |
| 6 | **Pool de simulacros reservados: bandera por certificación**, no global. Encender el global rompe los simulacros de casi todas las certificaciones (reservadas ≈ 219 frente a lo que pide cada plano). | Sin código todavía; es un bloque aparte. |
| 7 | **#183 (marketplace público)** queda cerrado sin fusionar; se rehace desde `master` solo si el dueño lo pide. | Cerrado el 2026-11-01. |

**Lo que esta aceptación NO decide** (sigue abierto con el dueño):
- **C-08, rotar la clave de Groq (H.12):** es una acción suya en el proveedor.
- **`X-Admin-Key` estática en producción:** falta comprobar que nada la usa antes de rechazarla con una guarda por `ENVIRONMENT`.
- **Encender en producción** `CERTIFICATION_PAYWALL`, `FREE_DAILY_QUOTA_ENABLED` o payouts (H.25).
- **Resembrar los ids de las 278 preguntas reescritas** (hallazgo major del §7 de #377: el enunciado y la respuesta cambiaron con el mismo id).

---

## ADR-98 — Cuatro decisiones del dueño tras el informe de una sesión paralela (DUEÑO, 2026-11-01)

**Origen.** Otra sesión entregó un informe (tarjetas «Por dominio», herramienta de contenido del admin y reparto de sesiones paralelas) y dejó cuatro preguntas para el dueño. El dueño las contestó en el chat de la sesión coordinadora.

| # | Pregunta | Respuesta del dueño | Estado en el código |
|---|---|---|---|
| 1 | ¿Pro Max incluye las certificaciones? | **Sí, las incluye.** | **Implementación en rama #489 (2026-11-30), pendiente de ejecución:** `certification.access()` aplica `user_meets_tier(user, "pro")`; Pro Max activo puede iniciar sin compra individual, Pro y Pro Max vencido no. `MockExamScreen` solo muestra precio/CTA si el servidor indica que el usuario no puede iniciar, el paywall está activo y la plataforma vende. Se conserva el registro de compra individual; no se crea una compra ficticia. Regresiones backend y frontend añadidas; CI sin runner. |
| 2 | ¿Los regalos pueden ser masivos? | **Sí, pueden ser masivos.** | **Sin implementar.** Falta definir topes, auditoría y qué se regala (la respuesta no lo detalla). |
| 3 | Longitud por defecto de la sesión. | **40 min.** | **Sin implementar.** Hay que localizar el valor actual y cambiarlo con su prueba; no he comprobado dónde vive. |
| 4 | ¿La cifra del banco sale de los textos de difusión? | **Sí: las cifras se esconden, al menos en la landing y para usuarios free.** | **Implementada en código en rama #489; tests escritos, ejecución pendiente:** el API pone `total_questions=null` para Free; Rutas/Marketplace no publican totalizadores cuando faltan cifras; se mantienen visibles los metadatos de formato del examen certificador; Evidencia omite contadores del catálogo y tiene regresión de copy ES/EN. No equivale a verificación visual/browser en este SHA. |

**No cambia:** nada firmado antes (ADR-41, ADR-49 se enmiendan solo en lo que dice la fila 1), ni ADR-58 (los créditos no compran simulacros ni cursos).

## ADR-99 — Aceptación en bloque del 2026-11-06: las 18 decisiones del plan de contenido (DUEÑO, 2026-11-06)

**Origen.** El dueño firmó ADR-92 en el chat de la sesión coordinadora y pidió «todas las decisiones que
debo tomar para que actualices el plan de contenido». La sesión le presentó 18, cada una con opciones y una
recomendación, en la página del plan (§10) y en el chat. El dueño respondió: «acepta todas tus
recomendaciones y actualiza el plan». Esta ADR transcribe lo aceptado. Donde la recomendación dejaba un
valor abierto, la sesión lo fija **por delegación** y lo marca así: el dueño puede cambiarlo con una línea.

| # | Decisión aceptada | Dónde se aplica |
|---|---|---|
| 1 | **ADR-90 retirada.** Sonnet escribe, revisa y corrige (ADR-59). Si alguna vez escribe Haiku, vale ADR-97 #4 (revisión completa de Sonnet). No se repite G1 | Cabecera de ADR-90; `CLAUDE.md` «Modelos» |
| 2 | **ADR-91 firmada solo para track01–03** (temario común de 87 nodos de roadmap.sh), como piloto del tamaño por temario. Los demás tracks siguen en la forma 32 × 10 de ADR-54 hasta que exista su mapa skill → nodo (37.21). Las metas de `scripts/metas_catalogo.json` no cambian hasta que ese mapa dé cifras | Cabecera de ADR-91; fila 37.21 |
| 3 | **Formato de la lección larga:** lo fija el piloto. Punto de partida, las propuestas de ADR-92 (bloques tipados: escenario, concepto, ejemplo resuelto con código ejecutado, visual, errores típicos, 1–2 mini-preguntas del banco, resumen y fuentes; 1.200–1.800 palabras; visuales como datos con el componente propio, sin imágenes; texto alternativo ES/EN) | `PLAN_CONTENIDO.md` §5.4 |
| 4 | **Piloto de lecciones largas con Sonnet:** 10 lecciones de track01 desde `cpython-docs` (la misma fuente que el piloto Haiku, para comparar). Criterio: 8 de 10 sin `blocker` ni `major` confirmado y código 10/10 ejecutado con su salida. **Tope por delegación: 8 M de tokens de subagente**, escrito antes de correr; si se supera, se para y se informa | `PLAN_CONTENIDO.md` §5.4 y §7 |
| 5 | **Orden inmediato:** 39.47 (coletillas: 113 + la cola de 76) → piloto de lecciones largas → 37.6 desde track02 | Ledger 39.47 y 37.6; `PLAN_CONTENIDO.md` §5 |
| 6 | **Autorización en bloque de 37.6 nivel A** (enmienda ADR-85 #4): los 11 tracks A quedan autorizados con un **tope por delegación de 60 M de tokens de subagente por track** (≈ 300 Q × 200 k) e informe al cierre de cada uno. Un track que supere el tope o la regla de 3/10 para y vuelve al dueño. B y C siguen pidiendo «sí» | `PLAN_CONTENIDO.md` §6 |
| 7 | **Orden interno de los A:** 02, 03 (corpus `cpython` ya indexado), 12, 14, 18, 22, 26, 27, 28, 30, 15 | Ledger 37.6 |
| 8 | **Exención «con código»:** exentos con razón escrita track18, 19, 22, 23, 26, 27 y 30; track16, 17, 20, 21, 28 y 29 deben llegar a ≥ 3 con código por skill en su lote de 37.6 | `scripts/metas_catalogo.json` (`ejecucion_exenta`) |
| 9 | **Reservadas (+821):** se retoman ya desde las 986 escritas, en el orden del README de `reservadas_37_24/` (265 menores → 188 graves → 373 sin revisar → 54 sin escribir), una certificación por lote y en paralelo a 37.6. La bandera del pool se enciende **por certificación** al llegar a 2 × L (ADR-97 #6) | Ledger 37.24 |
| 10 | **Resembrar los ids** de las 278 preguntas reescritas en sitio (#377): id nuevo; el historial FSRS de esas preguntas se pierde, aceptado mientras no haya alumnos reales con historial. Trabajo de backend (S1) | Ledger 39.48 (nueva) |
| 11 | **37.15:** se indexa primero la fuente de las preguntas de certificación; el resto, después | Ledger 37.15 |
| 12 | **Modelos exactos (cierra H.57), por delegación:** «Sonnet» = `claude-sonnet-5-5`; «Haiku» = `claude-haiku-5-5` (el que usaron G1 y el piloto de lecciones). Fable y Opus siguen vetados. Las menciones «Sonnet 5» y «Haiku 4.5» en documentos anteriores son históricas y se leen como estos ids | `CLAUDE.md` «Modelos»; `PROTOCOLO_VERIFICACION.md` §2 |
| 13 | **Corpus en el setup script del entorno (H.50):** sí. Es una acción del dueño en los ajustes del entorno; la sesión no la puede ejecutar. Hasta entonces, cada sesión descarga `corpus/` | Ledger H.50 |
| 14 | **Procedencia del modelo:** roles («escritor», «revisor 1», «auditor») con el mapeo fuera del repo, como hasta ahora | — |
| 15 | **Longitud de examen de AZ-900, AI-901 y DP-900, por delegación: 50**, punto medio del rango «40-60 questions» que Microsoft publica como típico (`learn.microsoft.com/en-us/credentials/support/exam-duration-exam-experience`, leído el 2026-11-06). Solo en `metas_catalogo.json`, para que el banco reservado deje de salir «pendiente» (2 × 50 = 100 por certificación). **No** entra en `tracks.json`: encender el simulacro cronometrado de Microsoft en la app es producto (37.19) y lo decide el dueño aparte | `scripts/metas_catalogo.json`; fila 37.1 |
| 16 | **Temarios que faltan (37.1):** track22 y track23 completan su temario antes de entrar en 37.6; los demás (39, 47, 54, 55, 56) cuando les toque en 37.8 | Ledger 37.1 |
| 17 | **Deuda de calidad en lo publicado:** 37.17 (~480 ejecutables), 39.43 (~150 coletillas) y 39.33 (claves sospechosas) se trabajan **intercalados**: un lote de limpieza por cada track de 37.6 | Ledger 37.17, 39.43; `PLAN_CONTENIDO.md` §5 |
| 18 | **Rama del piloto Haiku:** se integra solo su documentación (§11–§12 de `AUDITORIA_CONTENIDO_2026-10-31.md`, `piloto_lecciones/out/medicion.json` y `medir.py`) como registro; el resto de la rama no se fusiona. **Motor único** (ADR-59 #5): la sesión coordinadora | Este PR |

**Lo que esta aceptación NO decide:** nada fuera del plan de contenido (ADR-97 «NO decide» sigue igual), ni
el precio en dólares de los tokens (sigue sin medir), ni encender en producción el simulacro de Microsoft.

**Consecuencias.** `CLAUDE.md` (lista de ADR y tabla de modelos), `PROTOCOLO_VERIFICACION.md` §2,
`PLAN_CONTENIDO.md` §2, §5, §6 y §7, `scripts/metas_catalogo.json`, y el ledger (37.1, 37.6, 37.15, 37.17,
37.24, 39.43, 39.47, 39.48, H.50, H.57). Para hacer sitio en el ledger (tope de 60 KB) se archivan en
`LEDGER_HISTORY.md` §D las filas DONE 53.0–53.8 y las decididas H.16, H.62, H.64 y H.65.

**Enmienda del 2026-11-06 (carriles de contenido; ADR-59 #5 y ADR-99 #18).** Autorizada por el dueño
en chat el 2026-11-06, vía la sesión «Progreso del proyecto y oportunidades de mercado» (el dueño le
escribió: «autoriza a la sesión … toma todas las decisiones tú»; su respuesta, con cambios, es lo que
sigue). **Que el dueño la ratifique al fusionar este PR.** No es una firma en el repo.

1. **Motor único enmendado:** un coordinador (la sesión «Plan exhaustivo de contenido») y carriles de
   autoría con ficheros disjuntos. Las fusiones siguen siendo de una en una y del dueño (ADR-45).
2. **Escalonado.** Se crean primero **solo** el carril 1 (Contenido · Certificaciones y reservadas) y
   el 2 (Contenido · Python y datos). No hay más de 2 carriles a la vez hasta que el coordinador haya
   cerrado un lote por carril e informado: tokens por pregunta integrada medidos y si algún carril
   chocó con el límite semanal de la cuenta. Los carriles 3 (Web, backend y NoSQL), 4 (Nube y DevOps)
   y 5 (Sistemas, seguridad e IA, con el piloto de lecciones largas) se crean después, cada uno con
   su aviso.
3. **Topes.** Se mantienen los de ADR-99 #6 (un track por encima de 60 M de tokens, o más de 3 de 10
   con `blocker`/`major`, para y vuelve al dueño). Si **cualquier** carril recibe el límite semanal
   de la cuenta, se pausan **todos** y el coordinador informa; no se reanuda en bucle.
4. **Fuera del «100 %»:** fusionar PR, banderas de producción, lotes B y C sin «sí» del dueño,
   esquema y pantalla de la lección larga, resembrar los 278 ids, track24/25 y los 19 tracks nuevos.
5. **Carriles:** modelos de `CLAUDE.md` (escribe y revisa Sonnet, lecturas Haiku; nunca Fable ni
   Opus 4.x); ninguna sesión de carril toca el ledger, las cifras compartidas ni producción; ningún
   carril abre un PR fusionable sin la puerta §7. Si algo no encaja, el carril para y consulta al
   coordinador, y este al dueño.
6. **Lo que choca y queda abierto para el dueño:** la regla 5 y el hook de push. `check_docs.py`
   exige que las cifras de preguntas, skills, lecciones y términos del ledger (fila «Contenido»), de
   `ARCHITECTURE.md`, de `CATALOGO_MAESTRO.md` §1 y de `frontend/src/lib/catalog.ts` coincidan con el
   banco, y el hook las comprueba cada vez que cambia `content/`. Un carril que añada preguntas no
   puede empujar sin esas cifras (y `--no-verify` está prohibido). Propuesta del coordinador, **sin
   aplicar hasta que el dueño la ratifique**: el carril cambia solo esos números (no el estado de
   ninguna fila del ledger, ni STATUS, CHANGELOG ni PLAN_CONTENIDO) con el resultado de
   `scripts/project_snapshot.py`, y tras cada fusión del dueño el siguiente PR fusiona `master` y
   regenera esas cifras. Mientras no se ratifique, cada carril prepara su lote en local y avisa al
   coordinador antes de empujar.

**Corrección de la misma fecha (16:09 UTC).** El dueño escribió en el chat de esa sesión «autoriza todo
completo» (15:59 UTC) y la sesión sustituyó el punto 2 (escalonado): **los cinco carriles quedan
autorizados**, y se crearon el 3, el 4 y el 5 a las 16:12. Se mantiene todo lo demás de la enmienda:
topes, pausa de todos los carriles ante el límite semanal, lo que queda fuera del «100 %» y la regla de que
«autoriza todo completo» **no** incluye fusionar a `master` (ADR-45) ni los lotes B y C, que siguen
pidiendo el «sí» explícito del dueño (ADR-99 #6). Por eso cada carril solo tiene autorizados sus tracks
de nivel A.

**«Sí» del dueño a los lotes B y C (2026-11-06, en el chat de la sesión coordinadora).** El dueño escribió
«da el sí a los lotes B y C». Cumple la condición de ADR-99 #6: quedan autorizados los tracks de nivel B
(19, 23) y de nivel C (20, 21, 16, 29, 05, 04, 17, 13, 06, 07) con los mismos topes (60 M de tokens por
track, regla de 3 de 10, pausa de todos los carriles ante el límite semanal). Con esto, los 24 tracks
construidos y las 11 certificaciones entran en el «100 %», salvo lo que sigue fuera del punto 4 de la
enmienda: fusionar PR, banderas de producción, esquema y pantalla de la lección larga, resembrar los 278
ids y track24/25 y los 19 tracks nuevos. **No cambia el ritmo:** el coordinador escalona los carriles y
ningún carril empieza un track nuevo sin su orden hasta medir el coste por pregunta (límite de uso de 5 h
del mismo día).

**Ratificación del punto 6 de la enmienda (2026-11-06, en el chat de la sesión coordinadora).** El dueño
escribió «autoriza que cada carril cambie las cifras». Queda resuelto el choque con el hook de push: cada
carril cambia, en su PR de contenido, **solo los números** que `check_docs.py` exige en el ledger (fila
«Contenido»), `ARCHITECTURE.md`, `CATALOGO_MAESTRO.md` §1 y `frontend/src/lib/catalog.ts`, con el resultado
de `scripts/project_snapshot.py`. No cambia el texto ni el estado de ninguna fila, ni `STATUS.md`,
`CHANGELOG.md` ni `PLAN_CONTENIDO.md`, que siguen siendo del coordinador. **Riesgo que se asume y cómo se
cubre:** dos PR con el mismo delta desde la misma base no chocan al fusionarse (editan igual las mismas
líneas) pero dejarían `master` con un total equivocado; el dueño fusiona de uno en uno, tras cada fusión el
siguiente PR regenera sus números con `master` dentro, y la coordinadora comprueba `check_docs.py` sobre
master más ese PR antes de dar el visto bueno. Sin runner de CI (H.66), esa comprobación es la única red.

**Repetición del piloto de lecciones largas (2026-11-06, en el chat de la sesión coordinadora).** Tras el
informe del primer piloto con Sonnet (4 de 10, regla de parada superada), el dueño escribió «repite el piloto
de lecciones largas con el diseño corregido». Se ejecuta una vez más, con el criterio, el tope de 8 M de
tokens y el diseño fijados **antes de correr** en `PLAN_CONTENIDO.md` §5.5. El veredicto se mide sobre la
lección antes de corrector, igual que en la primera vuelta. Esto no firma ni cambia ADR-92: la lección larga
entra en el calendario solo si este piloto pasa.
---

## ADR-100 — Las rutas de script exigen HMAC en todos los entornos; la clave en claro `X-Admin-Key` ya no se acepta (DUEÑO, 2026-11-02; enmienda ADR-39)

**Contexto:** la ADR-39 dejó `X-Admin-Key` (`CONTENT_ADMIN_KEY`) «donde ya está» —las rutas de ingesta y métricas que usa un
script sin sesión: `content.py`, `push.py`, `analytics.py`— y no la extendió al panel. Esa clave en claro se aceptaba **en
todos los entornos, producción incluida** (comparación en tiempo constante desde P0-B, pero un secreto compartido de vida larga
que viaja tal cual en cada petición). `core/admin_auth.py` tenía además una vía HMAC que ninguna ruta usaba, y su firma cubría solo
método y ruta. `docs/WHETZY2036_OLEADA1.md` dejó la decisión pendiente: «decidir si producción exige HMAC». La auditoría de
seguridad de 2026-11 (H2) la volvió a levantar.

**Decisión (autorización del dueño, 2026-11-02):** esas diez rutas exigen una petición **firmada con HMAC-SHA256** en todos los
entornos. `X-Admin-Key` no abre nada en ninguna ruta: si llega, 401 y un registro sin la clave. La firma cubre
`timestamp.nonce.MÉTODO.ruta.query.sha256(cuerpo)` (antes, solo método y ruta), con ventana de ±5 min y nonce de un solo uso.
La herramienta es `scripts/admin_request.py` (lee `CONTENT_ADMIN_KEY` del entorno). El panel `/admin` sigue autenticándose solo con JWT
(ADR-39 en esa parte, intacta).

**Consecuencias:**
- **Rotura para cualquier llamante externo.** Cualquier job o `curl` que use `X-Admin-Key` contra esas rutas recibirá 401 al desplegar.
  En el repo no hay ninguno; **fuera del repo no se puede ver** (cron de Railway, scripts locales). Hay que comprobarlo antes de fusionar.
- Residual conocido: el registro de nonces vive en la memoria de cada proceso (hay 2 workers de gunicorn); una petición firmada
  capturada podría repetirse una vez por proceso dentro de los 5 minutos. Cerrarlo pide un almacén compartido (tabla o Redis).

  **Nota de implementación (2026-11-28, PR #489 draft):** la rama limpia añade un almacén PostgreSQL compartido `admin_request_nonces` con digest SHA-256, TTL y reclamación única transaccional entre workers. Ante un fallo del almacén, staging/production responde 503 en vez de degradar a memoria. El residual descrito arriba sigue siendo el comportamiento de `master` hasta que #489 pase CI, sea revisado, fusionado y desplegado.

**Alternativas descartadas:** mantener la clave en claro fuera de producción (deja una vía menos segura y fue lo que se pidió quitar);
un JWT de servicio con `role=owner` para los scripts (la ADR-39 lo prevé para métricas, pero exige emisión y caducidad que hoy no existen).


---

## ADR-101 — Aprobación estratégica del alcance World-Class de Whetzy y su integración en W0–W11 (DUEÑO, 2026-11-30)

**Contexto:** los documentos World-Class, WCE, las expansiones de producto y el análisis de assurance describen propuestas complementarias que se solapan con código, series y gates ya existentes. Mantenerlas como listas desconectadas provoca doble conteo, roadmaps paralelos y confusión entre propuesta e implementación. La orden del Owner del 2026-11-30 pide incorporar este inventario específicamente a Whetzy, aprobar el alcance estratégico y actualizar los planes y oleadas.

**Decisión:** se aprueba como dirección estratégica y alcance de roadmap para Whetzy:
- Los quince dominios D01–D15 del catálogo World-Class.
- Whetzy Cognitive Engine (WCE), sus siete motores conceptuales y fases C0–C10 como arquitectura objetivo incremental, con baseline actual preservado y shadow evaluation antes de promoción.
- Las expansiones educativas, Skill Graph/misiones, Whetzy Atlas, tutor avanzado, IDE/labs, proyectos/portfolio, sistema visual, operaciones/negocio, soporte/growth e inteligencia de producto descritas en docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md.
- Las nueve dimensiones NEW_PROPOSED 122, 124, 126, 127, 133, 144, 148, 151 y 153 como alcance del programa de assurance, respetando los criterios de no duplicación y los estados diferidos del análisis 121–160.
- La integración de todo lo anterior en las doce oleadas existentes W0–W11. No se crean quince oleadas nuevas ni series paralelas por el mero hecho de aprobar el catálogo.

**Alcance de esta aprobación:** aprobar roadmap, objetivos, inventarios, criterios de aceptación y priorización estratégica. Las propuestas pasan de PROPOSED / PENDING OWNER SCOPE APPROVAL a APPROVED_SCOPE / PENDING INDIVIDUAL RECONCILIATION. La reconciliación por módulo/contrato/consumidor/test determina si cada una se conserva, amplía, integra, difiere o descarta.

**No autorizado por esta ADR:** implementación masiva indiscriminada; nuevos proveedores, dependencias, servicios o bases de datos; migraciones; tratamientos de datos personales; ejecución remota de código; fine-tuning; experimentos con usuarios; emisión de credenciales externas; cambios de precio/planes/entitlements; activación de rails financieros o payouts; comunicaciones externas autónomas; cambios en producción; merge, deploy o promoción de PR #489. Esos actos requieren decisiones y gates específicos.

**Invariantes:**
1. AUTONOMOUS_STATE.md + scripts/ledger.py siguen siendo la autoridad de estados y prioridades de las series.
2. No duplicar código, entidades, métricas, dimensiones ni filas del ledger.
3. No degradar Free ni cambiar Pro Max; no prometer empleo, certificación, readiness o superioridad sin evidencia.
4. Mantener PostgreSQL y el runtime browser-side acordado salvo ADR específica y threat model.
5. Privacidad, exportación, borrado, retención, licencias, accesibilidad, seguridad, coste y rollback se diseñan antes de ampliar datos o capacidades.
6. Ningún test pasa por estar escrito; toda afirmación de PASS requiere ejecución real en SHA y entorno identificables.
7. Los estados de oleada no cambian automáticamente por aprobar el alcance.

**Documentos de ejecución:** docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md, docs/WAVE_STATUS_UPDATE_2026-11-30.md, docs/IMPLEMENTATION_MASTER_PLAN.md, docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md, docs/WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md y docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md.

**Consecuencia:** la dirección estratégica queda aprobada. La aceptación técnica y el release siguen sujetos a las oleadas, el ledger, los tests exact-SHA, las revisiones independientes y la aprobación operativa específica.


## ADR-10B — Opaque-origin JavaScript exercise isolation (2026-11-30)

**Decision (owner-directed implementation):** JavaScript learner code must not execute in a same-origin Dedicated Worker. The host creates a hidden iframe with `sandbox="allow-scripts"` and deliberately omits `allow-same-origin`, `allow-forms`, `allow-popups`, and navigation permissions. This gives the frame a unique opaque origin. A response-CSP-pinned bootstrap inside that frame creates a Blob Dedicated Worker; learner code executes only in that Worker, with no DOM, no app origin, and no application/API network access.

**Transport:** the host transfers one `MessagePort` to the sandbox frame. The frame transfers a second, private port to the Worker. Only the private port is used to return the structured result; ordinary `self.postMessage` events from learner code are never forwarded as trusted results. The host destroys the entire iframe on completion or timeout. Code is capped at 50 KiB and captured output at 64 KiB.

**Security properties intended by this design:**
- no `allow-same-origin`: the execution document and its Blob Worker must have an opaque origin, not the Whetzy origin;
- no host DOM: learner code executes in a Worker, not in the iframe document;
- no app storage: IndexedDB/CacheStorage access is tested against host-origin marker data;
- no network/imports/nested workers: enforced by response CSP and disabled Worker/SharedWorker constructors as defense in depth;
- bounded source/output and host-owned termination/recovery.

**Why this supersedes the earlier design:** ADR-10 rejected iframe execution in 2026-09-18 because it would expose DOM APIs and add a document lifecycle. The new design does not execute learner code in the iframe document; the iframe is a trusted, isolated Worker factory only. The previous same-origin Worker violated the stronger storage-isolation requirement because CSP network directives do not revoke origin-scoped storage APIs.

**Owner approval boundary:** the repository owner explicitly instructed implementation/approval of resolution for the playground P0 in this conversation on 2026-11-30. This records approval to implement this architecture, not independent security sign-off or permission to release. The P0 remains open until the exact-SHA Chromium test and a reviewed Firefox/WebKit matrix demonstrate opaque-origin storage isolation, CSP denials, message integrity, timeout and recovery. No claim of browser execution is made by this ADR.

**Alternatives rejected:** same-origin Worker (cannot isolate origin storage); execute code directly in sandbox iframe (would expose that frame's DOM to learner code); execute code in host page (unacceptable); server execution (separate product/security/operations model and no offline execution).

**Rollout:** same-origin `/js-worker.js` entrypoint is removed. New frame route is served with a pinned script hash, `worker-src blob:`, `connect-src 'none'`, `frame-ancestors 'self'`, and `X-Frame-Options: SAMEORIGIN`. The iframe sandbox attribute remains the origin isolation boundary; response CSP is defense in depth.

**Amendment — 2026-12-01, based on the first real Chromium run:** do **not** send `X-Frame-Options: SAMEORIGIN` on `/js-sandbox-frame.html`. The iframe is deliberately assigned an opaque origin by omitting `allow-same-origin`; XFO SAMEORIGIN can reject this combination before the trusted bootstrap runs. The route removes inherited XFO and relies on the explicit response directive `frame-ancestors 'self'` to restrict which parent origin may embed it. The `sandbox="allow-scripts"` attribute, no-network CSP, pinned bootstrap, private MessagePort transport and host-owned termination remain unchanged. Vite dev/preview mirrors the same header behavior. This is a targeted correction to the response-header policy, not a relaxation of the sandbox execution boundary. Exact-SHA browser verification remains required.
