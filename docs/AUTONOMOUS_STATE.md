# Whetzy — Ledger autónomo de ejecución

> **Este archivo es la fuente de verdad del progreso.** El orquestador lo lee al
> arrancar y lo escribe al cerrar. No lo edites a mano salvo para cambiar prioridades
> o desbloquear un ítem de `HUMAN-BLOCKED`.
>
> Formato de estado: `TODO` · `DOING` · `DONE` · `BLOCKED` · `HUMAN-BLOCKED` · `PARCIAL` · `REFUTADA`
> · `REGRESIÓN` (una fila cerrada que volvió a romperse; `24.5` la usa) · `RESUELTA` / `CORREGIDA` (filas de
> incidente `22x`, `24.5x`, `28x`…). Los cinco últimos los usaban las filas y la cabecera no los declaraba:
> `scripts/ledger.py` los tuvo que descubrir (2026-09-19) y la única PRI 0 abierta no salía en `next`.
>
> _Narrativas de sesión anteriores archivadas en `docs/archive/LEDGER_HISTORY.md`._

---

## 0. Invariantes del sistema (no romper nunca)

| Invariante | Valor |
|---|---|
| Backend prod | `https://api.whetzy.com` (#228; Railway sigue activo) |
| Frontend prod | `https://whetzy.com` / `https://whetzy.pages.dev` — **deploy AUTOMÁTICO desde `master`** (Cloudflare Pages conectado a… |
| Repo | `github.com/Neopram/whetzy` branch `master` |
| Autonomía | **ADR-45 (2026-09-24): la sesión trabaja en su rama y abre un PR por oleada; NUNCA `git push origin master` ni fusiona.… |
| DB local | Docker :5433, user `neurium`, pass `neurium_dev`, db `neurium` |
| Modelo LLM | `qwen/qwen3.8-27b` en Groq (llama-3.3-70b NO disponible) |
| Fuentes de contenido | **Solo gratuitas y legales** (ADR-11): reutilizable = MIT / Apache-2 / BSD / CC BY / CC0 / PSF / dominio público;… |
| Railway deploy | **AUTOMÁTICO DESDE `master` — el invariante anterior («MANUAL, sin webhook GitHub») es FALSO y llevaba meses ahí.**… |
| Alembic (punta fuente esperada) | `20261130_job_claim_token` (92 revisiones documentadas en rama #489; grafo y ScriptDirectory esperan esta punta; ejecución de heads/upgrade/downgrade/re-upgrade y alembic_version PostgreSQL pendientes) |
| Contenido | **14.141 preguntas** / 35 tracks / 963 skills / **963 archivos de lección (asociación por skill pendiente)** / **1.555 términos de glosario (1.068 asociados a skill; 487 transversales; 963/963 skills con al menos un término)**. Tracks 09/10/11 =… |

### Gotchas verificados

> → `docs/archive/LEDGER_HISTORY.md` §H

---

## 1. Estado por fase

> Generada desde las filas de `## 2` con `python scripts/ledger.py fases --write`; no se edita
> a mano (`ledger.py check` falla si no cuadra). Series ≤ 16 y 25: `LEDGER_HISTORY.md` §F y §M.

| Serie | Nombre | DONE/Total | % | Abiertas |
|---|---|---|---|---|
| 55 | Whetzy 2036: base técnica sobre lo que ya existe | 0/17 | 0 % | 55.1, 55.2, 55.3, 55.4, 55.5, 55.6 +11 |
| 54 | Command Center: costes de IA y módulos futuros con fuente verificable | 0/5 | 0 % | 54.2, 54.3, 54.4, 54.5, 54.6 |
| 53 | Whetzy idéntico a las maquetas neón | 0/10 | 0 % | 53.9, 53.10, 53.11, 53.12, 53.13, 53.14 +4 |
| 52 | La interfaz al nivel gráfico de las referencias | 0/5 | 0 % | 52.2, 52.4, 52.5, 52.6, 52.7 |
| 51 | El motor medido y mejorado, solo con código | 0/1 | 0 % | 51.4 |
| 50 | Decisiones del dueño del 2026-10-27 | 0/5 | 0 % | 50.2, 50.3, 50.4, 50.5, 50.6 |
| 49 | Sistema Evidencia | 0/1 | 0 % | 49.4 |
| 43 | Flujo del alumno listo para pruebas | 0/1 | 0 % | 43.6 |
| 42 | Ultracode: código tras la sincronización | 0/6 | 0 % | 42.1, 42.3, 42.7, 42.8, 42.10, 42.13 |
| 41 | Documentación al día con el código | 0/1 | 0 % | 41.3 |
| 40 | Superar a Brilliant y Kodree donde hoy ganan | 0/12 | 0 % | 40.2, 40.3, 40.4, 40.5, 40.6, 40.7 +6 |
| 39 | Noche 2026-09-26 — incidente de arranque, deuda de calidad y aprobaci… | 0/12 | 0 % | 39.8, 39.9, 39.10, 39.26, 39.27, 39.33 +6 |
| 37 | Catálogo uniforme 32 × 10, simulacros reservados y prioridad por dema… | 0/16 | 0 % | 37.1, 37.4, 37.5, 37.6, 37.7, 37.8 +10 |
| 35 | Lo que el mercado enseña: competencia verificada → producto | 0/1 | 0 % | 35.6 |
| 34 | Una sola interfaz: todas las pantallas al lenguaje visual de la landi… | 0/2 | 0 % | 34.4, 34.9 |
| 32 | Motor demostrable — calibración y evidencia de aprendizaje | 0/3 | 0 % | 32.2, 32.5, 32.6 |
| 31 | Fuente única de cifras, staging y migraciones con datos | 0/4 | 0 % | 31.1, 31.5, 31.6, 31.8 |
| 30 | Integridad del despliegue — incidente de login del 2026-09-24 | 0/1 | 0 % | 30.2 |
| 29 | Economía cerrada y rails — créditos, referidos, códigos, USDC, creden… | 0/1 | 0 % | 29.9 |
| 28 | Marketplace de instructores | 0/5 | 0 % | 28.1, 28.4, 28.5, 28.7, 28.8 |
| 27 | Distribución masiva EN | 0/11 | 0 % | 27.0, 27.1, 27.2, 27.3, 27.4, 27.5 +5 |
| 26 | Distribución masiva ES | 0/11 | 0 % | 26.0, 26.1, 26.2, 26.3, 26.4, 26.5 +5 |
| 24 | Interfaz que venda al verse — UI/UX + competencia en vivo + vídeo | 0/8 | 0 % | 24.0, 24.1, 24.2, 24.3, 24.4, 24.6 +2 |
| 23 | Dos segmentos, un producto — ES y EN sin mezclar | 0/2 | 0 % | 23.2, 23.3 |
| 22 | Blindaje, admin y preparación para un millón — todo a coste cero | 0/1 | 0 % | 22.5 |
| 21 | Legal y fiscal a coste cero — investigación, borradores, gates humanos | 0/4 | 0 % | 21.1, 21.2, 21.5, 21.6 |
| 19 | Lo que Educative y las tiendas exigen — social login, bootcamps, proy… | 0/7 | 0 % | 19.2, 19.3, 19.7, 19.8, 19.9, 19.10 +1 |
| 18 | Techo de código — todo el catálogo, sin racionar | 0/4 | 0 % | 18.9, 18.10, 18.11, 18.12 |
| 17 | De quiz a escuela + release definitivo | 0/7 | 0 % | 17.5, 17.6, 17.7, 17.10, 17.14, 17.15 +1 |
| 14 | La cuña | 0/6 | 0 % | 14.7, 14.8, 14.9, 14.10, 14.13, 14.14 |
| 11 | Superioridad medible | 0/2 | 0 % | 11.8, 11.9 |

---

## 2. Backlog ejecutable

> Orden de ejecución = por `PRI` ascendente, luego por ID. `PRI 0` es lo que
> desbloquea todo lo demás.

### 11 — Superioridad medible (cerrar las brechas honestas)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 11.6.
> Filas DONE/RESUELTA archivadas el 2026-11-06 en `LEDGER_HISTORY.md` §D.3: 39.20, 39.21, 53.0–53.8 y 54.1.
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 11.8 | 3 | **Prueba de aprendizaje real**: cohorte beta ≥ 30 usuarios | HUMAN-BLOCKED (H.10) | Dashboard 5.5 muestra D1 ≥ 40 % / D7 ≥ 20… |
| 11.9 | **2** | 11.9 | **PARCIAL** | **PARCIAL** → §I |

### 14 — La cuña (dirección aprobada 2026-09-14)
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 14.7 | 3 | **PCEP** — primera certificación del carril 1 (decisión #25) | TODO | → LEDGER_HISTORY.md §E |
| 14.8 | 4 | **Predictor beta-binomial de aprobado** con calibración pública | BLOCKED (11.8 · H.10) | → LEDGER_HISTORY.md §E · simulado `5dc7f6b` (#97) → §R |
| 14.9 | 4 | **Informe de dominio verificable** por URL | BLOCKED (11.8 · H.10) | → LEDGER_HISTORY.md §E · aritmética `432bdd2` (#97) → §R |
| 14.10 | 5 | **IRT (θ) — el modelo de Vicks** | BLOCKED (datos) | → LEDGER_HISTORY.md §E · JMLE simulado `b43424c` (#97) → §R |
| 14.13 | 2 | Cuatro tracks nuevos: Linux/CLI · SQL y bases de datos · Framework… | TODO | →… |
| 14.14 | 3 | **~50 animaciones Manim para los conceptos que un texto no explica** | TODO | → LEDGER_HISTORY.md §E |
### Serie 16 — CI en rojo (cerrada; detalle en LEDGER_HISTORY §B)

### 17. De quiz a escuela + release definitivo (web · App Store · Play Store)
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 17.5 | **3** | **Tracks nuevos desde fuentes con licencia permisiva** | PARCIAL | → LEDGER_HISTORY.md §E |
| 17.6 | **2** | **UI de clase mundial, medida** | TODO | → LEDGER_HISTORY.md §E |
| 17.7 | **4** | **Vídeos explicativos generados desde código** | TODO | → LEDGER_HISTORY.md §E |
| 17.10 | **3** | **Re-puntuar frente a la competencia con lo anterior hecho** | TODO | → LEDGER_HISTORY.md §E |
| 17.14 | **1** | Compras dentro de la app (la antigua 7.6, sin fila desde hace mese… | **PARCIAL** | backend hecho (webhook RevenueCat); raíl decidido (ADR-74); la app ya no vende con Paddle (`lib/billing`, ADR-77); falta SDK/UI con Test Store (bloquea iOS: 3.1.3(b)), cobro tras H.2/H.3 → §T |
| 17.15 | **1** | APK de depuración instalable sin Play Console (D.1) | PARCIAL (preparado, no verificado: smoke en dispositivo) | RUNBOOK «App Android de depuración» |
| 17.16 | **2** | Avisos nativos (FCM/APNs): la app solo tiene Web Push | TODO | RUNBOOK «App Android de depuración» |

**Verdad que condiciona toda la serie:** H.11 cerrado 2026-09-18 (frontend desplegado). Hasta que el dueño cierre **H.SEED** (cargar el…

#### Prompt de arranque — serie 17 (anatomía Fable)

> Copiar tal cual en la próxima sesión. Cada bloque tiene una función: sin uno de ellos la sesión improvisa.

```
[IDENTIDAD] Eres el orquestador autónomo de Whetzy (docs/ORCHESTRATOR.md). Hilo
principal Sonnet/Fable; Haiku para inventarios y autoría por fichero; Opus ≤ 2 y
solo para arquitectura irreversible.

[CONTEXTO] Lee docs/AUTONOMOUS_STATE.md entero antes de tocar nada. La serie 17
(«De quiz a escuela + release definitivo») es el roadmap vigente. Estado de
partida: 4.512 Q, lecciones 15/281, 7 tracks sin ejercicios ejecutables, Android
generado, iOS inexistente, prod con build viejo (H.11) y contenido sin cargar
(H.SEED). CI sin evidencia hasta H.13.

[MISIÓN] Ejecutar la serie 17 en este orden y no en otro: 17.0 → 17.8 → 17.1 →
17.9 → 17.2 → 17.6 → 17.3 → 17.4 → 17.5 → 17.10 → 17.7. Se sale del orden solo
para arreglar una regresión propia o CI en rojo.

[RESTRICCIONES] Líneas rojas del ORCHESTRATOR sin excepción: evidencia o no
pasó; ES/EN nativo; fuente real por cada contenido (inventarla es la falta más
grave); solo licencias permisivas dentro de la app (CC BY-NC se cita, CC BY-SA
espera H.LIC); ningún origen de terceros en prod; nunca create_all; nunca
rotar ni tocar la GROQ_API_KEY de docs/STATUS.md; ningún despliegue, submisión
ni acción de cuenta: eso es del humano y va a la cola HUMAN-BLOCKED con todo
preparado. Autoría siempre por fichero (≤ 32k tokens por agente). Máx. 3
workers en paralelo sobre ficheros disjuntos.

> [EVIDENCIA] → `LEDGER_HISTORY.md` §K

[SALIDA] Al cerrar cada ítem: fila del ledger actualizada con evidencia, commit
con Co-Authored-By, push a master. Al cerrar la sesión: fila en el Scorecard
con números medidos, cola HUMAN-BLOCKED al día, y el prompt de la siguiente
sesión reescrito si el orden cambió.

[CIERRE] Termina siempre recordando al dueño, en una línea cada uno, que H.11,
H.SEED, H.10, H.13, H.LIC, H.2, H.3, H.5 y H.14 son suyos y qué desbloquea cada
uno. Sin H.11 y H.SEED, nada de esta serie existe para un usuario.
```

### 18. Techo de código — todo el catálogo, sin racionar (abierta 2026-09-16, sesión au)
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 18.9 | **4** | **Vídeo explicativo — piloto que decide** | TODO | → LEDGER_HISTORY.md §E |
| 18.10 | **4** | **Resto del catálogo: tracks 24-26, 28-31 y certs P2-P3** | **PARCIAL** | 26/28/29/30 en `1d76762`+`6e2778a` (1.200 Q, 80 lecciones); faltan 24, 25, 31 y relleno a 300 → §E |
| 18.11 | **2** | **Store-ready sin cuenta** | **PARCIAL** | listing, borrado de cuenta y textos hechos; faltan capturas y build iOS (H.14) → §T |
| 18.12 | **3** | **Re-puntuación con URLs fechadas** | TODO | → LEDGER_HISTORY.md §E |

### 19. Lo que Educative y las tiendas exigen — social login, bootcamps, proyectos, autoría con fuentes libres (abierta 2026-09-18, sesión…
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 19.11, 19.12.
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 19.2 | **2** | Sign in with Apple — obligatoria: Google en vivo (21-10)… | PARCIAL (preparado, no verificado: H.2) | Código y tests con claves propias; RUNBOOK «App iOS». No la exige 4.8 mientras la app sea solo email (ADR-77) |
| 19.3 | **2** | Android: Google Sign-In nativo + Google Play Billing vía RevenueCa… |  | → §I (criterio archivado por 20.10) |
| 19.7 | **2** | **Biblioteca de autoría con fuentes libres + RAG local** | TODO | → LEDGER_HISTORY.md §E |
| 19.8 | **3** | **Landing y SEO de whetzy.com al nivel de Educative** | TODO | → LEDGER_HISTORY.md §E |
| 19.9 | **3** | **Assets de tiendas e iconos de todos los tracks** (plan ADR-53) | TODO | → LEDGER_HISTORY.md §E |
| 19.10 | **4** | **Vídeo: Manim + Remotion (`editor-pro-max`)** — absorbe 18.9 | TODO | → LEDGER_HISTORY.md §E |
| 19.13 | **1** | Proyecto de Xcode en git (`frontend/ios/`), iconos y splash de Whetzy | PARCIAL (preparado, no verificado: H.2, sin Mac) | RUNBOOK «App iOS» |

### Serie 20 — Verificación masiva código ↔ docs ↔ prod (cerrada; detalle en LEDGER_HISTORY §B)

### 21. Legal y fiscal a coste cero — investigación, borradores, gates humanos (abierta 2026-09-18, sesión bf — **H.20 SIGUE ABIERTO** — el…
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 21.1 | **1** | *(Premisa griega suspendida por ADR-47; destino Chipre por ADR-61… | BLOCKED (H.54) | → §I (criterio archivado por 20.10) |
| 21.2 | **1** | *(Premisa griega suspendida por ADR-47; valor por defecto: Merchan… | BLOCKED (H.54) | → §I (criterio archivado por 20.10) |
| 21.5 | **2** | **AI Act, DSA, EAA**: obligaciones de *deployer* del tutor… | **PARCIAL** | **PARCIAL** `5f7bd7b` (2026-09-19) → §I |
| 21.6 | **2** | **Propiedad intelectual**: búsqueda de marca «Whetzy» (EUIPO,… | **PARCIAL** | **PARCIAL** `8e7812a` (2026-09-19) → §I |

### 22. Blindaje, admin y preparación para un millón — todo a coste cero (abierta 2026-09-18, sesión bf — **ABIERTA 2026-09-18 (H.21)**;…
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 22.5 | **2** | Cloudflare free: WAF managed rules, rate limiting rules por ruta… |  | → §I (criterio archivado por 20.10) |

### 23. Dos segmentos, un producto — ES y EN sin mezclar (abierta 2026-09-18, sesión bf — **ABIERTA 2026-09-18 (H.21)**; ADR-17)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 23.1, 23.4, 23.5.
| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 23.2 | **2** | Landing y SEO por segmento: `/es` y `/en` con copy nativo (no trad… |  | → §I (criterio archivado por 20.10) |
| 23.3 | **2** | Tiendas, emails y soporte por idioma: listings ES/EN en `store/`… | **PARCIAL** | `3497429` (#93) → §S |

### 24. Interfaz que venda al verse — UI/UX + competencia en vivo + vídeo (sesión interactiva; **después** de 20-23; absorbe 17.6 y 19.8;…
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 24.7.

> **Estado:** `ABIERTA 2026-09-24` (ADR-45/47). Las filas BLOCKED pasan a PARCIAL: hay commits `24.x` en `master` pero son maquetas con…
> **Modo:** rama + PR + preview de Cloudflare (`<rama>.whetzy.pages.dev`); el dueño revisa el preview antes de fusionar, no cada pantalla…
> **Modelo:** Sonnet para código (`frontend/src` es fichero de riesgo); Haiku para inventarios y verificación.
> **Evidencia común a toda fila:** captura fechada en `docs/screenshots/<fecha>/`, `npx tsc -b --force` + `npx vitest run` + `npm run…

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 24.0 | **1** | **Investigación competitiva en vivo**: navegar el free tier de los 8… | **PARCIAL** | 7/8 capturadas; faltan las vistas con cuenta y Exercism/Platzi (bloqueados) → §T |
| 24.1 | **1** | **Identidad visual**: tokens de diseño (color con hue propio, tipografía… | **PARCIAL** | 2026-10-16: colores del logo aprobados por el dueño el 2026-10-13 y aplicados (#197) → §T |
| 24.2 | **1** | **Landing que vende** (`/es`, `/en`; absorbe 19.8 y 23.2): hero con el… | **PARCIAL** | Lighthouse (preview): perf 77-89, a11y 94. LCP 3965-4392ms, falla presupuesto 2500ms. Falta: demo 3 preguntas, remedir en prod, copy/A-B del dueño → §I |
| 24.3 | **1** | **Onboarding rediseñado**: 3 preguntas de segmento (`SEGMENTOS.md` §«Cómo… | **PARCIAL** | 2026-10-16: el alta lleva a la primera lección (D-20, #188; e2e en #220). Falta abandono por paso en admin (22.1) → §T |
| 24.4 | **1** | **Dashboard con el motor visible**: mapa de dominio por skill (BKT como… | **PARCIAL** | 2026-10-16: bandas con evidencia en Hoy y Preparación (#189); el Elo solo en DEV (#205, ADR-60) sustituye a «Elo visible». Falta fuente por número → §T |
| 24.6 | **2** | **Gamificación original + wallet de créditos**: racha con identidad… | PARCIAL `601b5bb`: canje e informe en nativo ocultos | saldo = ledger y e2e; decisión del dueño sobre el informe |
| 24.8 | **2** | **Perfil público** `/u/<handle>` (opt-in): dominio verificado,… | PARCIAL `0e26ec4`, `bbe8ded` (`/u/*` noindex) | e2e; imagen OG (fuera de alcance) |
| 24.9 | **2** | Panel B2B (`SEGMENTOS.md` segmento 5): progreso por empleado, tiem… |  | → §I (criterio archivado por 20.10) |

#### Dependencias

- La serie entera espera a **20.7, 21.7, 22.1 y 23.1** (`DONE`): sin CI local no hay evidencia, sin legales no hay landing, sin admin no…
- **24.1 antes que 24.2–24.12** (todos consumen los tokens).
- 24.6 usa datos reales solo con **29.0–29.2**; 24.7 con **17.2** y **29.10**; 24.9 y 24.14 con **22.1**; 24.10 y 24.11 son mock hasta…
- 24.13 al final (graba las pantallas ya aprobadas). **26.0 y 27.0** esperan a 24.13.

#### Grupos paralelos (ficheros disjuntos, ADR-6)

| Grupo | Tareas | Ficheros |
|---|---|---|
| G-A | 24.2, 24.3 | `LandingScreen*`, `OnboardingScreen*`, `AuthScreen*` |
| G-B | 24.4, 24.5, 24.6 | `HomeScreen*`, `QuizScreen*`, `components/gamification/*`, `components/wallet/*` |
| G-C | 24.7, 24.8 | `CertificationScreen*`, `ProfileScreen*`, `VerifyScreen*` |
| G-D | 24.9, 24.10, 24.11 | `admin-company/*`, `instructor/*`, `MarketplaceScreen*` |
| Secuencial | 24.0 → 24.1 → grupos → 24.12 → 24.13 → 24.14 | — |

### 26. Distribución masiva ES (ADR-23, ADR-27; spec `DISTRIBUCION.md`)

> **Estado:** `ABIERTA 2026-09-24` — 24.14 es DONE y H.23 queda decidido por defecto (ADR-47: sí). **La sesión redacta y construye todo;…
> **Dependencias:** 24.14 DONE. Ningún dato inventado en ningún activo (30.1/H.31).
> **PRI:** 3. **Modelo:** Sonnet para contenido (ADR-59) y para copy de landing/emails.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 26.0 | **4** | Canal YouTube ES creado: banner, descripción, links, 3 videos demo… |  | → §I (criterio archivado por 20.10) |
| 26.1 | **4** | 5 artículos en Dev.to / Hashnode ES sobre el motor técnico (BKT, F… | **PARCIAL** | `3497429` (#93) → §S |
| 26.2 | **4** | PR en `EbookFoundation/free-programming-books` agregando Whetzy en… | TODO (redactar/construir; publicar… | → §I (criterio archivado por 20.10) |
| 26.3 | **4** | Template de email para universidades LATAM + lista de 50 contactos | TODO (redactar/construir; publicar bajo cuenta nueva… | → §I (criterio archivado por 20.10) |
| 26.4 | **4** | Página de landing para segmento career-switcher ES (dentro de whet… | TODO (redactar/construir; publicar… | → §I (criterio archivado por 20.10) |
| 26.5 | **4** | Página de landing para segmento B2B ES (whetzy.com/es/empresas) | TODO (redactar/construir; publicar bajo cuenta nueva =… | → §I (criterio archivado por 20.10) |
| 26.6 | **4** | Show HN post en español (Hacker News): preparación + activos | TODO (redactar/construir; publicar bajo cuenta nueva =… | → §I (criterio archivado por 20.10) |
| 26.7 | **4** | Perfiles en comunidades ES: Python Argentina Discord, Dev En Españ… | HUMAN-BLOCKED (H.23: perfiles… |  |
| 26.8 | **4** | Superteam LATAM (México, Argentina, Brasil) como canal (ADR-38): p… |  | → §I (criterio archivado por 20.10) |
| 26.9 | **3** | Blog `/blog` ES/EN (SEO orgánico, `archive/SPEC_WEB.md:152`): Mark… | **PARCIAL** | `3497429` (#93) → §S |
| 26.10 | **3** | Newsletter (`archive/EXECUTION_PLAN_25-29.md:87`): alta con doble… | PARCIAL `2975cb2`: envío real depende de H.30 | proveedor de correo (H.30) |

### 27. Distribución masiva EN (ADR-27; spec `DISTRIBUCION.md`)

> **Estado:** `ABIERTA 2026-09-24` (ADR-47). Misma regla que la 26: se redacta y construye todo; publicar bajo cuenta nueva = H.23.
> **Dependencias:** ninguna para redactar; 26.0 DONE antes de grabar vídeo EN.
> **PRI:** 3. **Modelo:** Sonnet para contenido (ADR-59) y para copy.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 27.0 | **4** | Canal YouTube EN creado: banner, descripción, 3 videos EN (mismo c… |  | → §I (criterio archivado por 20.10) |
| 27.1 | **4** | Show HN EN: "I built an adaptive Python→AI learning engine in Span… | TODO (redactar/construir;… | → §I (criterio archivado por 20.10) |
| 27.2 | **4** | 5 artículos en Dev.to / freeCodeCamp News EN sobre motor técnico | **PARCIAL** | `3497429` (#93) → §S |
| 27.3 | **4** | PR en `jwasham/coding-interview-university` y… | TODO (redactar/construir;… | → §I (criterio archivado por 20.10) |
| 27.4 | **4** | Product Hunt preparación: assets, lista de 100 upvoters confirmado… | TODO (redactar/construir; publicar = H.23)… | → §I (criterio archivado por 20.10) |
| 27.5 | **4** | Product Hunt lanzamiento | HUMAN-BLOCKED (H.23) | Top 5 del día en categoría Education |
| 27.6 | **4** | Reddit strategy EN: 10 respuestas de valor en r/learnpython, r/csc… | HUMAN-BLOCKED (H.23: cuenta y karma… |  |
| 27.7 | **4** | Landing page segmento career-switcher EN (whetzy.com/en/career) | TODO (redactar/construir; publicar = H.23) | Lighthouse… |
| 27.8 | **4** | Landing page segmento B2B EN (whetzy.com/en/enterprise) | TODO (redactar/construir; publicar = H.23) | Demo request form… |
| 27.9 | **4** | Superteam global / Solana developer communities EN (ADR-38): Solan… |  | → §I (criterio archivado por 20.10) |
| 27.10 | **3** | Comparativa honesta frente a Coursera/Udemy (`DECISIONS.md` ADR-24… | **PARCIAL** | `3497429` (#93) → §S |

### 28. Marketplace de instructores (ADR-29; spec `MARKETPLACE.md`)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 28.2, 28.9.

> **Estado:** `ABIERTA 2026-09-24` (ADR-47). El código de 28.0–28.7 ya está en `master` (migración `u1v2w3x4y5z6_admin_tables`,…
> **Dependencias:** 22.1 PARCIAL (basta), 22.3 DONE. Ver spec completo en `docs/MARKETPLACE.md`.
> **PRI:** 3. **Modelo:** Sonnet (toca DB schema y auth — ficheros de riesgo).

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 28.1 | **4** | API: CRUD cursos instructor, upload contenido JSON, preview; códig… | **PARCIAL** | **PARCIAL** (2026-09-25) → §I |
| 28.4 | **4** | Marketplace público: catálogo con filtros, ratings, preview de pri… | **PARCIAL** — Verificado 2026-09-25… | → §I (criterio archivado por 20.10) |
| 28.5 | **4** | Checkout cursos de instructor: Stripe/Paddle, split automático 70/30 | **PARCIAL** — Verificado 2026-09-25 contra el… | → §I (criterio archivado por 20.10) |
| 28.7 | **4** | Payouts mensuales: job día 15 de cada mes, mínimo $50; rail elegid… | **PARCIAL** | **PARCIAL** (2026-09-25) → §I |
| 28.8 | **3** | UI del marketplace conectada: `MarketplaceScreen` e… | **PARCIAL** | `cb40bcd` (#100): panel de instructor por API; faltan flag `MARKETPLACE_PUBLIC`, catálogo público y aprobación (criterio en §I) → §S |

### 29. Economía cerrada y rails — créditos, referidos, códigos, USDC, credenciales verificables (ADR-33…37; spec `docs/ECONOMIA.md`)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 29.0, 29.1, 29.2, 29.3, 29.6, 29.7, 29.8.

> **Estado:** `ABIERTA` — desbloqueada por el dueño el 2026-09-19 (§1) y H.26 decidido por defecto el 2026-09-24 (ADR-47: la tabla de…
> **Dependencias:** 22.1 (admin), 22.6 (cola de trabajos y `RateLimiter`), 21.7 (ToS para 29.11), 24.6 (UI).
> **PRI:** 3. **Modelo:** Sonnet (migraciones, auth, billing = ficheros de riesgo); Haiku para tests, inventarios y verificación adversaria.
> **Invariante de la serie:** las tres reglas de `ECONOMIA.md` §1 se prueban con tests, no se prometen. Canje solo en web. Ningún «token»…

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 29.9 | **3** | USDC como rail (ADR-36): si H.19 = Stripe → activar *Pay with Cryp… |  | → §I (criterio archivado por 20.10) |


### 30. Integridad del despliegue — incidente de login del 2026-09-24 (PRI 0)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 30.4, 30.5, 30.9.

> **Estado:** `ABIERTA`. 30.0/30.7/30.8 DONE en producción (archivo §N). **30.9 solo en rama (PR #34): hasta que se fusione, un login válido en producción vuelve a la landing.**
> **PRI:** 0. **Origen:** captura del dueño — `POST whetzy.com/auth/login` → **405**, pantalla «Incorrect email or password».
> **Invariante de la serie:** un deploy del frontend no está hecho hasta que `node scripts/check-deployed.mjs` sale PASS contra…

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 30.2 | **1** | **Se puede publicar sin puerta** (6 commits desde la UI web de GitHub) | **PARCIAL** | puerta del build `5c3ab12` (#90); falta proteger `master` (dueño, RUNBOOK) → §Q |

### 31. Fuente única de cifras, staging y migraciones con datos (del plan del 2026-09-24, cuyo fichero no está en el repo: estas filas son…
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 31.4, 31.7, 31.9.

> **Estado:** `TODO`. **PRI:** 1. **Por qué:** los documentos vivos dan cifras distintas del mismo banco (6.233 frente a 6.305 preguntas)…

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 31.1 | **0** | Staging: un preview de Cloudflare Pages y un servicio de Railway d… | HUMAN-BLOCKED… | 2026-09-30: #34 fusiona 2 migraciones directo contra producción sin ensayarlas ahí — sin staging, cada fusión repite ese riesgo |
| 31.5 | **0** | Regla del dueño 2026-09-30: PRs pequeños (veto a analítica levantado, ADR-68) | DOING | mismo texto en `ORCHESTRATOR.md` |
| 31.6 | **2** | Tests de analítica sobre Postgres real, no solo SQLite — D1/D7/CUR… | PARCIAL: 48 passed con `WHETZY_PG_TEST_URL`; ningún gate la define | variable en un gate de CI |
| 31.8 | **0** | Lanzamiento piloto (prompt del dueño 2026-10-01): kit… | PARCIAL | kit escrito; invitar, día 4 y recuento = dueño |

### 32. Motor demostrable — calibración y evidencia de aprendizaje (del plan del 2026-09-24; ídem)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 32.3, 32.4.

> **Estado:** `TODO` (32.2 `BLOCKED` por H.10). **PRI:** 2. **Relación:** complementa 11.8 y 14.8; no las sustituye.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 32.2 | **3** | A/B BKT contra DKT con el framework 24.14 (asignación estable por… | BLOCKED (H.10) | DKT se adopta solo si AUC ≥… · potencia `e7ebd9a` (#97) → §R |
| 32.5 | **1** | `fsrs.py` → FSRS-6 (py-fsrs) | **PARCIAL** (PR) | → §U |
| 32.6 | **2** | FSRS lee `updated_at` | TODO | → §U |

### Serie 33 — Operación medible — SLO, restauración y offline idempotente (cerrada; detalle en LEDGER_HISTORY §B)

### 34. Una sola interfaz: todas las pantallas al lenguaje visual de la landing (abierta 2026-09-24, a petición del dueño)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 34.11, 34.12, 34.1, 34.2, 34.3, 34.5, 34.6, 34.7, 34.8.

> **Estado:** `ABIERTA`. **PRI:** 0 para 34.0–34.1 (hoy la app sale **sin estilos**), 1–2 para el resto.
> **Punto de partida medido (2026-09-24):** **276 de 761** referencias `styles.x` apuntan a clases que no existen en su `.module.css` —…
> **Cómo se trabaja (el bucle «tipo Lovable»):** una oleada = una rama y un PR. Cloudflare Pages publica un preview por push…
> **Invariantes de la serie:** (1) se copia el **estilo** de la landing, nunca su contenido inventado (30.1/H.31); (2) cero regresiones de…

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 34.4 | **1** | **Primer uso**: Auth (login, registro, OAuth, olvido/reset), Onboarding,… | **PARCIAL** | 2026-10-16: Auth y olvido/reset con `Button` (#214, #216); «atrás» y `replace` en la entrada (#215). Falta `ttfq-prod.spec.ts` contra producción (dueño) → §T |
| 34.9 | **2** | Verificación y re-puntuación: verificador adversario (protocolo §7… | **PARCIAL** | 2026-10-25: verificadores CONFIRMADOS en 34.2, 34.3, 34.6, 34.7 y 34.8; teardown §15 fechado. Su criterio cubre 34.0–34.8: espera a 34.4 (dueño) → §I |

### 35. Lo que el mercado enseña: competencia verificada → producto (abierta 2026-09-24, a petición del dueño)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 35.1, 35.4, 35.8, 35.9.

> **Estado:** `ABIERTA`. **PRI:** 1.
> **Origen:** captura en vivo de 33 sitios de competencia directa e indirecta (páginas públicas, sin registro), sintetizada en…
> **Hallazgo que ordena la serie:** varias «ideas nuevas» de los informes **ya existen en el código y no se ven**: la prueba de nivel está…

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 35.6 | **2** | Refresco trimestral de §A.1: re-descargar las páginas de precios… | TODO —… | → §I (criterio archivado por 20.10) |


### 37. Catálogo uniforme 32 × 10, simulacros reservados y prioridad por demanda (ADR-54, 2026-10-01; antes ADR-53 y ADR-46)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 37.14, 37.16, 37.18, 37.19, 37.22, 37.20, 37.25.

> **Estado:** `ABIERTA`. **PRI:** 1 (detrás de la serie 30). **Modelo:** ADR-59 (escribe Sonnet 5 desde la fuente, revisión completa Sonnet 5, piloto de 10; `PLAN_CONTENIDO.md`).
> **Orden (ADR-59):** en paralelo a 31.8; primero 37.25, luego 37.22, 37.10, 37.6, 37.7 y 37.8. **La guarda 37.0 sigue antes de cualquier pregunta nueva.**
> **Corpus (ADR-46 §4-5, vigente):** `corpus/` está en `.gitignore`. Se descarga con `git clone --depth 1`, dumps oficiales y **torrents solo cuando…
> **Unidad:** la skill. Forma por track: 32 skills · 10 Q (≥ 3 ejecutables) · 1 lección y 1 término por skill (`scripts/metas_catalogo.json`). Suelo e ideal de ADR-53: sustituidos. Cifras: `python scripts/catalog_coverage.py`. Un bloque = un PR verde.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 37.1 | **1** | Temario de referencia por track (ADR-54: solo elige qué 32 skills… | **PARCIAL** | ADR-99 #15–16: L de Microsoft = 50 (de trabajo) en metas; track22 y 23 antes de su lote de 37.6, los demás en 37.8; faltan objetivos de SY0-701 |
| 37.4 | **2** | **Descarga y verificación del corpus por área** (una subfila por área en… | **PARCIAL** | **PARCIAL** (2026-09-25); 11-06: `verify_license` rechaza `nodejs-docs`, usar como `cita` → §I |
| 37.5 | **2** | Generador desde corpus: `scripts/generate_track_content.py` (absor… |  | → §I (criterio archivado por 20.10) |
| 37.6 | **1** | Tracks construidos a la forma 32 × 10: A primero (02, 03, 12, 14… | **PARCIAL** — track02 (PR #445) y track14 (PR #444) verificados 11-06; ADR-99 #6–8: A, B y C autorizados, tope 60 M tok/track, ritmo de la coordinadora | `catalog_coverage.py`: el track sin pendientes; 37.0 y puerta §7 en verde; un track = un PR |
| 37.7 | **2** | track24 y track25 reconstruidos con la forma 32 × 10 desde la cuar… | TODO | ídem, fuera de `_quarantine` y `question_diversity.py` sin línea base |
| 37.8 | **2** | Tracks nuevos por demanda (`CATALOGO_MAESTRO.md` §2.0): A (38, 33… | TODO | ídem por track; `metas_catalogo.json` lo pasa a «construido» en el mismo commit |
| 37.9 | **2** | **Glosario ≥ 1 término por skill**, ES y EN nativos (absorbe 25.12) | TODO | `catalog_coverage.py`: términos ≥ skills en cada track |
| 37.10 | **1** | Certificaciones a la regla de ADR-54: 100 % de objetivos, práctica… | PARCIAL (ADR-85: lote 1 AIF-C01 225 → 311; lote 2 PCEP 267 → 301, ejecutable 15,5 %; lote 3 AZ-900 295 → 304; lote 4: 39.44. Práctica de las 11 completa; faltan +821 reservadas (dueño)) | `catalog_coverage.py`: práctica y reserva al 100 % por certificación; `test_certification_blueprints.py` |
| 37.11 | **3** | **Proyectos multi-paso**: 10 por track ejecutable (hoy 0; catálogo §1) | BLOCKED (37.6) | Cada proyecto con tests de… |
| 37.12 | **3** | Monitoreo trimestral de competencia (`CATALOGO_MAESTRO.md` §11.4 a… |  | → §I (criterio archivado por 20.10) |
| 37.13 | **3** | Scorecard ADR-54 (absorbe 25.13): `scripts/catalog_coverage.py` +… | **PARCIAL** | Hecho 2026-10-01 para ADR-54 (script, metas, 21 tests con mutación). Falta: cifras en `/evidence` y re-puntuar Contenido en el teardown al cambiar de tramo |
| 37.15 | **1** | Fuentes sin indexar: 3.906 de 6.305 preguntas… | **PARCIAL** | 3.903 sin indexar (2026-09-29); ADR-99 #11: primero certificaciones → §T |
| 37.17 | **1** | Inglés dentro del español y ejecutables con atajo… | **PARCIAL** | 219 de 699 exec revisadas; quedan ~480; ADR-99 #17: intercalado con 37.6 → §T |
| 37.21 | **3** | Mapa skill → nodo del temario, para elegir las 32 skills de cada t… | TODO (tras 37.6) | cada skill con su nodo |
| 37.23 | **2** | Alineación lección↔quiz (heredera de la 37.1 vieja, antes de ADR-5… | **PARCIAL** | 8 tracks cerrados (2026-09-29); queda la expansión hacia ADR-54 (37.6-37.8) → §T |
| 37.24 | **1** | Poblar el banco de simulacro reservado (2× la longitud del examen… | PARCIAL — 219/1.040; retomar ya (ADR-99 #9): 265 menores → 188 graves → 373 sin revisar → 54; una cert por lote; flag por cert; README en `reservadas_37_24/` | reservadas ≥ 2 × `exam_question_count` en las 8 con L publicada y flag en `True` → §T |

### Serie 38 — Negocio medible — KPIs, pilotos B2B, instructores, afiliados (cerrada; detalle en LEDGER_HISTORY §B)

### 39. Noche 2026-09-26 — incidente de arranque, deuda de calidad y aprobación en bloque (ADR-50)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 39.0, 39.28, 39.30, 39.31, 39.32, 39.34, 39.35, 39.36, 39.39, 39.40, 39.41, 39.42, 39.14, 39.25, 39.24.

> **Estado:** `ABIERTA`. Viene del prompt de control total v5 y de `docs/archive/EVALUACION_COMPLETA_WHETZY.md`. Lo que exige cuenta o dinero va a §3.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 39.27 | **2** | Reescribir las 12 parejas casi-duplicadas anotadas en `KNOWN` (tra… | **PARCIAL** | 10/12 reescritas (2026-09-29); las 2 restantes son el ciego de 39.40 → §T |
| 39.33 | **1** | Claves sospechosas previas: la explicación se parece más a otra op… | **PARCIAL** | track13 sk130104/204/304 corregidas (`a17a7c8`); falta muestrear el resto del commit masivo → §T |
| 39.43 | **2** | Cuarta familia de coletillas: cláusula de marketing cloud pegada a… | **TODO** | Revisión pregunta a pregunta (~150 candidatas, no regex) vía `Workflow`; ADR-99 #17: intercalado con 37.6 → §Q |
| 39.44 | **1** | Relleno de plantilla en la práctica de MLA-C01, AZ-900, AI-901 y DP-900: distractores de saco y explicaciones de plantilla (277 preguntas) | DOING — #377: reescritas en sitio; guarda mutada; 9 §7 REFUTADA (cola de 76 → 39.47); falta nivel 2 | guarda en verde; sin familias medidas ni explicación de plantilla; las 4 ≥ 300 |
| 39.45 | **2** | El cargador no retira preguntas: quitar una del JSON la deja viva en producción (`content_loader.py`, solo upsert; solo los tracks tienen `is_active`) | TODO — las 45 borradas en 39.42 siguen servidas [sin medir en prod] | migración `is_active` en Question + filtro en quiz/examen + retirada en el cargador, con test |
| 39.46 | **2** | track43: 36 explicaciones de plantilla («X: la respuesta correcta es…») | DOING — dentro de 39.44 (#377); la guarda las vigila | → 39.44 |
| 39.47 | **2** | 113 preguntas de práctica (AZ-900 41, AI-901 23, DP-900 49) con distractores con coletilla y explicaciones con «según el fragmento» | **PARCIAL** — PR #440 (146 tratadas; cola 76 → 23 con lista de excepción; verificado 11-06, sin fusionar) | coletillas y cola a 0 (`TAIL_BASELINE` 76); guarda de «el fragmento»; 44–46 ≥ 300 |
| 39.48 | **2** | Resembrar los ids de las 278 preguntas reescritas en sitio (#377): id nuevo; se pierde su historial FSRS (ADR-99 #10) | TODO (S1) | ids nuevos en banco y sidecars; `check_question_bank` PASS; antes de que haya alumnos con historial |
| 39.8 | **1** | Cerrar el índice de fuentes (37.15) | TODO | 0 % sin indexar o lista exacta de las imposibles |
| 39.9 | **2** | Explicaciones de < 2 frases en tracks 13, 15, 16, 17 | **PARCIAL** | track13 4/4; track15/16/17: 11 reescritas y `q160303005` corregida (`687426f`, #104); sin muestreo de los ~113 «falsos positivos» → §R |
| 39.10 | **3** | Mapa de tracks con rutas y recomendación | TODO | vitest + e2e, ES/EN, a11y |
| 39.26 | **2** | **Security+ V8 hacia el 17-11-2026** (comptia.org, leído 2026-09-26) | TODO | track42 revisado contra el temario V8 al publicarse |

### 40. Superar a Brilliant y Kodree donde hoy ganan (abierta 2026-09-28, a petición del dueño; spec `PLAN_EXPERIENCIA.md`)

> **Estado:** `ABIERTA`. **PRI:** 2. Origen: `COMPETENCIA.md` §A.2b. Nada de esto se anuncia hasta 40.13.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 40.2 | **2** | **Piloto 3 widgets** (búsqueda binaria, CIDR, JOIN) × 10 ítems ES/EN | PARCIAL — 3 widgets con demostración `5923d5a` (ADR-67 D1: sin los 30 ítems); sin medir peso ni LCP | e2e móvil+escritorio, axe 0, ≤ 30 KB gz/widget, LCP < 2,5 s 4G; sin piloto verde no hay 40.3 |
| 40.3 | **3** | Biblioteca de 15 widgets mapeados a dominios de cert (IAM, Git DAG… | TODO (tras 40.2) | contrato `render/serialize/check` testeado por widget; cada uno suma al readiness |
| 40.4 | **3** | **Widget ↔ código** en los dos sentidos (Pyodide, sql.js, Worker JS) | TODO (tras 40.2) | e2e: editar el widget cambia el código y ejecutar el código anima el widget |
| 40.5 | **3** | Tutor que señala: acciones estructuradas (resaltar línea, marcar n… | TODO (tras 40.2) | acción fuera de esquema rechazada (test); sin grounding lo dice (línea roja 2) |
| 40.6 | **3** | Tutor por voz ES/EN: TTS `speechSynthesis`; STT por Groq… | TODO (tras 40.5) | WER en ES medido con muestras propias; retención de audio de Groq leída con URL; consentimiento ES/EN; cuenta contra 38.6 y 39.11 |
| 40.7 | **3** | Comunidad con contexto: hilos por pregunta/lección, soluciones tra… | TODO (construir; abrir con ≥ 100 activos) | e2e: la solución ajena no se ve antes de resolver; notificación y retirada ES/EN |
| 40.8 | **4** | Grupos de estudio por cert + revisión por pares de proyectos (revi… | TODO (tras 40.7, 37.11) | readiness de grupo sin datos personales (test) |
| 40.9 | **2** | Plan anual junto al mensual; solo esos dos, sin vitalicio ni famil… | TODO | precio anual con su referente citado; cancelar en 2 toques (línea roja 7) y aviso de renovación (21.4) |
| 40.10 | **4** | Ruta Analista de datos ejecutable (pandas en Pyodide + SQL, datase… | TODO | cert confirmada con URL; fuentes ADR-11 |
| 40.11 | **4** | **TypeScript ejecutable** en el Worker, carga perezosa solo en su track | TODO | licencia del compilador verificada; peso fuera del bundle base |
| 40.12 | **4** | **Investigar Java en navegador y UX/UI** (runtime, peso, licencias) | TODO | informe con URL; nada entra sin fuentes H.LIC y línea roja 8 |
| 40.13 | **3** | Medir la superación: tabla criterio a criterio frente a Brilliant… | TODO (cierra la serie) | cada «mejor que» con evidencia ejecutable o URL; sin ella no sale a la landing (línea roja 9) |

### 41. Documentación al día con el código (Oleada 0 del plan ultracode; dueño 2026-10-16; `PLAN_ULTRACODE.md`)

> **Estado:** `ABIERTA`. **PRI:** 0. Antes de la serie 42. Sin contenido (ADR-62 prop.). Prompt: `PROMPT_SINCRONIZACION_DOCS.md`.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 41.3 | **0** | Corregir en sitio las contradicciones conocidas y las nuevas | PARCIAL (325/441; 116 abiertas en el claims file) | antes/después/`file:line` por cambio; `check_docs.py` verde |

### 42. Ultracode: código tras la sincronización (oleadas 1-9; dueño 2026-10-16; `PLAN_ULTRACODE.md` §5-§6)

> **Estado:** `ABIERTA`. **PRI:** 1. Sin contenido (ADR-62). Rama + PR, test rojo antes y verde después, verificador §7. Lo ya hecho desde `e85900b`: `PLAN_ULTRACODE.md` §0.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 42.1 | **0** | Prueba de nivel: estimador EAP con prior | PARCIAL (EAP hecho, #219; la siembra pasa a 43.3) | test rojo antes y verde después; simulación de la parada por SE adjunta |
| 42.3 | **1** | E2E: specs desfasados y `/auth` colgado | PARCIAL — PR #489 añade deadlines de API común (30 s general, 45 s tutor, 60 s exportación), flags (8 s), Web Push (8/12 s; browser API 12 s y permiso 60 s), newsletter (12 s), analytics (1,5 s) y health status (5 s). El timer cubre JSON body; `AbortError` de caller se conserva. Quiz timeout = outcome unknown, sin offline queue ni reenvío. El worker clasifica cancelación como outcome unknown; DB/provider/job timeout y E2E end-to-end siguen pendientes | ejecutar Vitest/typecheck/E2E, probar fetch/body bloqueado, caller abort, refresh transitorio, newsletter incierto, baja Push, health, rutas E2E y fallos server-side |
| 42.7 | **1** | `exam_pass_predictor`: retirar o conectar tras bandera | TODO (tras H.53) | sin importadores en `backend/app`, o endpoint con test |
| 42.8 | **1** | Prior del onboarding y siembra con encogimiento | BLOCKED (sustituida por 43.3: siembra por módulo, ADR-65 D4) | 1/1 deja de dar 0,94; prior por experiencia con test |
| 42.10 | **2** | Historial de pantallas; atrás de Android | PARCIAL (`pushState`, #218; Android sin probar) | prueba en dispositivo Android (cola humana) |
| 42.13 | **2** | Higiene: retirar `getPricingPlans`; jurisdicción según H.54 | TODO (tras H.54) | sin usos; test de precios visibles |

### 43. Flujo del alumno listo para pruebas (anexo del dueño 2026-10-17; `PLAN_FLUJO_ALUMNO.md`; ADR-65)

> **Estado:** `ABIERTA`. **PRI:** 0. Tras la Oleada 0 y antes del resto de la 42. Sin contenido (ADR-62). Puerta: `PLAN_FLUJO_ALUMNO.md` §6.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 43.6 | **1** | Proyectos dentro del track, con progreso y validación en servidor (D8; dueño 2026-10-17: SQL en servidor, Python/JS en navegador sin verificar) | PARCIAL — SQL en servidor (#247 `1fe864d`); Python/JS completan con `passed` del cliente si el código cambia (D8) | progreso sobrevive a salir; `passed=true` sin tests no completa |

### Serie 44 — Back-office de soporte (4/4 DONE; detalle en LEDGER_HISTORY §B)

### Serie 45 — Alta con correo (4/4 DONE; detalle en LEDGER_HISTORY §B)

### Serie 46 — Experiencia avanzada (20/20 DONE; detalle en LEDGER_HISTORY §B)

### Serie 47 — Lenguaje visual «estilo Duo» (11/11 DONE; detalle en LEDGER_HISTORY §B)

### Serie 48 — Hoy, tipografía y proyectos (3/3 DONE; detalle en LEDGER_HISTORY §B)

### 49. Sistema Evidencia (prototipos del 2026-10-26; ADR-80 firmada)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 49.1, 49.2, 49.3.

> **Estado:** `ABIERTA` (3/4). **PRI:** 1. Un PR por fila (ADR-45). ADR-80 firmada el 2026-10-27 (H.65).

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 49.4 | **2** | Oleada 2b: catálogo C completo (3 pestañas, 8 áreas, `level` por ruta; H.65); Yo con racha por días tras 50.5 | TODO | C firmada; endpoint de actividad |

### 50. Decisiones del dueño del 2026-10-27 (ADR-78 y ADR-80 firmadas; ADR-81)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 50.1, 50.7.

> **Estado:** `ABIERTA` (0/6). **PRI:** 1. En serie, un PR por fila (ADR-45), tras 49.1–49.2.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 50.2 | **1** | Landing PR 2: `/certificaciones/clf-c02` ES/EN prerenderizada y lo que falta de ADR-80 §E | TODO | prerender ES/EN; i18n; baselines |
| 50.3 | **1** | ADR-78 D4–D6: proyectos con dueño, estado y visibilidad, publica el admin; perfil solo `verified`; 200 créditos una vez con `verified` | TODO | `draft` fuera de `list`; Python/JS no pagan, SQL una vez |
| 50.4 | **2** | ADR-78 D3: tutor por paso con `project_step` (nunca `solution_code`) | TODO | test: el prompt sin `solution_code`; mismo límite diario |
| 50.5 | **2** | ADR-80: «N de M con respuestas»; `band_unlocked` del servidor; endpoint de actividad por día (la banda pasó a 51.1) | TODO | evento en `events[]`; contrato fx |
| 50.6 | **2** | ADR-81 B1: `Figure` con `source` y guarda sin cifras literales en JSX; B5 con desglose de XP del servidor; B2–B3 | TODO | guarda en rojo mutada |

### 51. El motor medido y mejorado, solo con código (dueño 2026-10-27/28; ADR-81 #6-#8)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 51.1, 51.2, 51.3, 51.5, 51.6, 51.7.

> **Estado:** `ABIERTA` (0/7). **PRI:** 1. Antes de 50.2 (dueño). Un PR por fila. Las filas son el plan.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 51.4 | **2** | Arreglos medidos: BKT con olvido o tope, selector, repaso/nuevo, prueba de nivel, K | DOING — K y filtro de adivinación medidos, sin aplicar: el corte necesita los tiempos reales (Railway) | informe antes/después |

### 52. La interfaz al nivel gráfico de las referencias (dueño 2026-10-28; ADR-82; maquetas en `docs/ui-snapshots/52.0-direccion/`)
> Filas DONE archivadas el 2026-10-31 en `LEDGER_HISTORY.md` §D: 52.0, 52.1, 52.3.

> **Estado:** `ABIERTA` (§1). **PRI:** 1. Tras la 51. Un PR por fila (las de varios números, un PR por número). Capturas ES/EN a 390 y 1280 en `docs/ui-snapshots/52.x/`.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 52.2 | **1** | a Surface, FocusCard, SectionHeader, QuestionCard · b Icon, IconTile, StatTile, Avatar · c RingGauge, Podium, Illustration | DOING — a, b (sin `Icon` propio: `AppIcon` previo), RingGauge y Podium. §7 10-29 ×4 REFUTADA, siempre por el alcance de las guardas (la app cumple); reforzadas, 9 mutaciones en rojo, y declaradas aviso, no prueba: no siguen props, otros ficheros, `function` ni inicializadores multilínea. Falta Illustration, su lote 1 y §7 al cerrarla | `uiKit.completo`; `RingGauge` nunca recibe `p_known` |
| 52.4 | **2** | 1–5 Lección, Prueba de nivel y Onboarding (patrón A), Simulacro y Examen, Duelo, Playground | TODO — pasa a la serie 53 (ADR-86 #2): 53.4, 53.5, 53.8, 53.9 y 53.11; se cierra con ellas | contención en estudio |
| 52.5 | **2** | 1–5 Estadísticas y Cartera, Auth (patrón B), Perfil público, Certificado e Informe, Checkout, Legal y Borrar cuenta, Admin e Instructor | TODO — pasa a la serie 53 (ADR-86 #2): 53.3, 53.8, 53.9, 53.10 y 53.12; se cierra con ellas | 8 capturas `auth-*` regeneradas |
| 52.6 | **2** | a anillos y barras observables (Wilson) · b probabilidad de aprobar en rango tras calibración (enmienda ADR-60) · c «tiempo activo» | TODO | b: `calibrated_display` siempre `false` hoy |
| 52.7 | **2** | Landing en la dirección 52.0 | TODO — 53.3 (#376) en `master`; falta EN en `prerender-landing.mjs` | prerender ES/EN; textos de `landing.*` |

### 53. Whetzy idéntico a las maquetas neón (dueño 2026-10-30; ADR-86; maquetas en `docs/design/neon/`)

> **Estado:** `ABIERTA` (§1). **PRI:** 1. La ejecuta `dreamy-faraday`; el §7, `youthful-allen`. Un PR por fila, con preview de Cloudflare Pages y capturas `antes | después | maqueta` a 390 px, en oscuro y claro, en `docs/ui-snapshots/53.x/`. 53.0 → 53.1 → 53.2 en serie; 53.3–53.12 en paralelo, con ficheros disjuntos.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 53.9 | **2** | Social: Liga, Duelo (reto, en curso, desenlace), Perfil público | TODO | hoja de estados |
| 53.10 | **2** | Lo mío: Yo, Estadísticas, Cartera, Ajustes, Tutor | TODO | hoja de estados; sin porcentajes del modelo |
| 53.11 | **3** | Herramientas: Playground, Editor SQL, Proyecto | TODO | hoja de estados |
| 53.12 | **3** | Resto: Legal, Estado, Encuesta, Comentario, Borrar cuenta, Marketplace, Instructor, Admin | TODO | textos legales sin cambiar (ADR-55) |
| 53.13 | **1** | Sistema global v2 (ADR-87 #3–#9): paleta, Inter única, escala, espaciado, radios, halo en toda tarjeta (#7 enmendado: A) y movimiento en tokens; StatusChip, `QuestionOption` unificado, `Pagination`, `AvatarGroup`, Input con icono, `Select`, gráficos; en `/_ui` | DOING — a) tokens en #383; b) componentes, después | `tokens.*`, `uiKit.completo`; axe 0 |
| 53.14 | **1** | Bibliotecas v2 (ADR-87 #2): iconos «Básicos» y «Avanzados» y los 18 objetos 3D a WebP con procedencia (`docs/design/neon/v2/`); guarda de las dos bibliotecas | DOING — extraídas enteras en #383 (18 + 33, `scripts/iconos/extraer_v2.sh`); falta llevarlas por la app | `iconosPropios` |
| 53.15 | **1** | Landing v2 (`v2/30-landing-v2.png`) con los datos de la app (ADR-87 #11) | DOING — #383 fusionado; acabados a escala en #384 | prerender ES/EN; axe 0; `publicCopy.honesty` |
| 53.18 | **1** | Fidelidad por pantalla (ADR-88): cada pantalla idéntica a su maqueta, con la comparación lado a lado; las que no tienen maqueta, con la maqueta del dueño o una derivada y aprobada | DOING — con maqueta: D1, Hoy, Rutas, Practicar, Quiz, Lección y Simulacro (#384, #387); sin maqueta, las 25 con el lenguaje neón (ADR-89), en PR | comparación en el PR; axe 0 |
| 53.16 | **2** | Repaso v2 de 53.1–53.8: lo que no llegue solo por tokens y componentes | TODO | visual sin regresiones |
| 53.17 | **2** | Efectos por flujo (ADR-87 #8 y #10) tras el dial y `prefers-reduced-motion` | TODO | `motionGuard`; axe 0 |

### 54. Command Center: costes de IA y módulos futuros con fuente verificable (dueño 2026-11-01; ADR-95)

> **Estado:** `ABIERTA` (0/2). **PRI:** 1. Un PR por fila. 54.3–54.6 esperan una fuente verificable que aporte el dueño: sin ella no hay panel (ADR-95 #2, #4). Fila nueva solo si dice qué decisión ayuda a tomar y con qué dato verificable (#5).

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 54.2 | **2** | Lectura de 54.1 en Operación | TODO | tras 54.1 y con datos; axe 0 |
| 54.3 | **3** | Contabilidad | HUMAN-BLOCKED — fuente contable | cada cifra con fuente y fecha |
| 54.4 | **3** | SEO | HUMAN-BLOCKED — fuente (Search Console u otra) | ídem |
| 54.5 | **3** | Experimentos: resultados | HUMAN-BLOCKED — hoy solo asignación y banderas | ídem |
| 54.6 | **3** | Riesgo y observabilidad | HUMAN-BLOCKED — sin fuente ni decisión | ídem |

### 55. Whetzy 2036: base técnica sobre lo que ya existe (dueño 2026-10-31; índice en `docs/IMPLEMENTATION_MASTER_PLAN.md`)

> **Estado:** `ABIERTA` (0/17). **PRI:** 1 para 55.1–55.5. Orden: A Integridad → B Operaciones → C Inteligencia → D Futuro; un bloque, una rama y un PR, y no se avanza sin informe del anterior. **Fuera de alcance:** microservicios, data warehouse, multi-tenancy, API comercial, white label, asistente IA admin, marketplace, credenciales nuevas, LMS. **Sin decidir (dueño):** regla de «cuenta interna» (55.3); Sentry en frontend frente a `check-no-third-party` (55.8); ADR-70 #5 y G1 (55.16); H.29 (55.10); H.10 (55.13, 55.15). **DONE exige**, cuando proceda: prueba que falló antes, extremo a extremo, permisos en backend, auditoría si hay mutación admin, cifra con entrada en el Metric Registry si es cifra admin, migración reversible solo si hace falta, suite entera, docs iguales a lo hecho y §7 de otro agente.

| ID | PRI | Tarea | Estado | Criterio de aceptación |
|---|---|---|---|---|
| 55.1 | **1** | A · Estado de cuenta: suspensión y borrado pendiente no se pisan | PARCIAL — la rama serializa solicitud/restauración/purga con lock de usuario y revalidación; tests de carreras PostgreSQL están escritos, no ejecutados. Sigue abierto DEBT-PAY-02/03: la baja no tiene outbox durable ante fallo de cancelación Paddle y restaurar la cuenta local no revierte una cancelación futura de Paddle | reactivar no cancela un borrado pendiente (C-03); cancelar el borrado no levanta una suspensión; 5 transiciones probadas y mutadas; reconciliar solo cancelaciones creadas por Whetzy |
| 55.2 | **1** | A · Auditoría de acciones admin: resultado y `request_id` | PARCIAL — `admin_action_log` conserva éxitos correlacionados; `admin_action_failures` registra excepciones y HTTP 5xx de rutas admin con sesión independiente. No cubre rechazos 4xx ni cada fallo de proveedor/finanzas. Código, migración y tests escritos; no ejecutados ni validados en PostgreSQL | todo endpoint admin que muta escribe en `admin_action_log`; fallos 5xx sobreviven al rollback; sin IP ni texto libre innecesarios; validar migración y suites en SQLite/PostgreSQL |
| 55.3 | **1** | A · Cuentas internas y de prueba fuera de las métricas; MRR desde `prices.py` | TODO — la regla de «interna» la decide el dueño | alternativas e impacto presentados antes; KPI y MRR iguales con y sin marcadas, salvo el filtro |
| 55.4 | **1** | A · Payouts por `payout_id` en el webhook | PARCIAL — el handler identifica el pago por `payout_id` + `instructor_id` + `status=processing`, bloquea la fila y ahora falla cerrado ante importe ausente/no entero/distinto. Tests escritos, no ejecutados; payouts siguen apagados (H.25); el modelo no define moneda ni contrato provider-specific para conciliar Stripe Connect/USDC/Wise; aceptación sandbox y concurrencia PostgreSQL pendientes | dos payouts a la vez no se cruzan; discrepancia de importe nunca completa; definir moneda/currency per payout y external payout reference; pruebas de concurrencia/idempotencia; payouts siguen apagados hasta autorización |
| 55.5 | **1** | B · Metric Registry: definición, fórmula, fuente, límites y validación | TODO — dep. 55.3 | cada cifra admin tiene entrada; ninguna fórmula duplicada con otro significado |
| 55.6 | **2** | B · Admin Command Center: primero las pestañas leen del registro; después se reorganizan | TODO — dep. 55.5 | test: ninguna cifra sin entrada; solo entonces módulos y navegación |
| 55.7 | **2** | B · Data lineage y versionado de metodología (despliegues, algoritmos, precios, contenido) | TODO — dep. 55.5 | cambios fechados que anotan series; sin atribuir causa |
| 55.8 | **2** | B · Observabilidad y alertas accionables (sintéticos, alerta → acción → verificación) | TODO — Sentry frontend, no sin decidir `check-no-third-party` | alerta con origen, responsable y cierre verificado; sin tercero nuevo sin decisión |
| 55.9 | **2** | B · Tutor: modelo, tokens y latencia por llamada | BLOCKED — la cubre la 54.1 (#398, fusionada: `llm_calls`); no se duplica aquí | datos nuevos desde su fecha; ningún coste histórico inventado |
| 55.10 | **2** | B · Economía real: reconciliación de Paddle, retención y coste por usuario | BLOCKED — H.29; dep. 55.3, 55.5, 55.9 | solo con eventos verificados; sin pagos productivos |
| 55.11 | **2** | C · Semántica del registro de respuestas y versión del algoritmo | TODO — dep. 55.7 | cada campo (`p_known_*`, `expected_p`, `elo_*`) con significado documentado y probado |
| 55.12 | **2** | C · Competencias: taxonomía, prerrequisitos y relación pregunta–skill–evaluación (37.21) | TODO — dep. 55.11; empezar por Python | ids estables intactos; sin deducir competencias del nombre de un curso |
| 55.13 | **3** | C · Calidad de evaluación: dificultad, discriminación, defectos, cobertura | PARCIAL — calibración BLOCKED por H.10; dep. 55.11, 55.12 | umbral de muestra por métrica; ECE y Brier solo con resultados observados |
| 55.14 | **3** | C · Evidence Profile: evidencia observada, dominio estimado y predicción por separado | TODO — dep. 55.11, 55.12, 55.7 | cada conclusión con traza, incertidumbre y versión; sin porcentajes del modelo (ADR-60) |
| 55.15 | **3** | C · Tutor y aprendizaje: agregado descriptivo, sin causalidad | BLOCKED — H.10; dep. 55.9, 55.14 | sin atribuir causas; celdas pequeñas agregadas |
| 55.16 | **3** | C · Content Studio versionado: revisiones, estados editoriales, UI | BLOCKED — ADR-70 #5 y prueba G1 (ADR-90..92) | tabla de revisiones antes de permitir ediciones; evaluaciones históricas conservan su versión |
| 55.17 | **3** | D · Contratos escritos: credenciales (revocación, caducidad), `Organization` y API | TODO — dep. 55.13, 55.14 | solo documentos; sin credencial nueva sin metodología validada |

## 3. Cola HUMAN-BLOCKED

> → `docs/archive/LEDGER_HISTORY.md` §J
> Decididas archivadas el 2026-11-06 en `LEDGER_HISTORY.md` §D: H.16, H.62, H.64, H.65.

| H.12 | PRI 0 de seguridad — rotar la `GROQ_API_KEY`. Estuvo commite… |
| H.13 | **CERRADA** 2026-10-22 (ADR-70): runners de vuelta desde el 2026-10-21; CI verde en #322. **2026-11-06: de nuevo rojo** — `master` y las ramas fallan en ~4 s sin correr tests (p. ej. run 42213723937); causa sin investigar (¿facturación?), la puerta es la local |
| H.2 | Apple Developer Program — y desde 2026-09-18 también bloquea… |
| H.3 | Google Play Console |
| H.5 | Submisión a stores |
| H.14 | iOS no se puede generar ni compilar en este PC (Windows, sin… |
| H.6 | Cadena de sesiones |
| H.7 | Rutina remota — única forma de no depender de la app abierta |
| H.9 | Dispositivo físico o emulador con lector de pantalla real pa… |
| H.10 | Cohorte beta ≥ 30 usuarios reales (11.8) |
| H.17 | Ver H.13 |
| H.18 | La cadena solo corre con la app Claude abierta y el PC despi… |
| H.20 | DECIDIDO (ADR-70): aplazada hasta tener ingresos; textos publicados sin revisión ni marca de borrador (ADR-76) |
| H.23 | Abrir la Serie 26 (distribución ES) cuando 24.14 esté DONE |
| H.25 | DECIDIDO (ADR-70): se aplaza a la primera venta de un instructor (28.7) |
| H.27 | DECIDIDO (ADR-70): solo Open Badges, sin cNFT (29.10) |
| H.28 | Grant / bounty de la Solana Foundation o Superteam para trac… |
| H.29 | DECIDIDO 2026-10-01 (web = Paddle, tiendas = RevenueCat, sin Stripe). Web: `/checkout` hecho; Paddle con token, precios y webhook live (10-28), pero el checkout aún no: alta de Paddle sin terminar (`transaction_checkout_not_enabled`); la cuenta dice «Galtar LLC». Entidad sin constituir: Chipre o Estonia, si no Grecia; Términos con ley griega (ADR-76) → H.54. T1: persona física (ADR-70); falta nombre y dirección | Dueño |
| H.35 | **DECIDIDO** (ADR-70): anual Pro 149,99 $ y Pro Max 199,99 $ (apagado en piloto); LatAm −40 % en Paddle, España pleno; 80 % tras comisión; Pro 20/día; cert 39,99 $ |
| H.38 | Afiliación con Python Institute y CompTIA (38.3) |
| H.39 | 3 pilotos B2B gratuitos (38.2, ADR-22) |
| H.40 | Reclutar 5 instructores fundadores (28.9) |
| H.42 | **DECIDIDA 2026-09-26** (ADR-50j): analítica = PostHog; Mixpanel no se instrumenta |
| H.44 | Terminar o quitar Firecrawl, Amplitude, Mailchimp y Lusha (a medio conectar) |
| H.45 | Conectar redes (X, LinkedIn…) en Metricool/Typefully para que la distribución deje de ser solo borradores |
| H.46 | ¿Monitor de uptime de Sentry para `/health`? (puede consumir cuota de pago) |
| H.49 | **DECIDIDA 2026-09-28** — dueño: la voz a texto del tutor (40.6) usa el mismo proveedor que el tutor (Groq, `/audio/transcriptions`) |
| H.48 | CERRADA (ADR-70): no hace falta; ningún código llama a la API | Dueño |
| H.47 | ¿Mantener el correo personal del dueño como contacto en la página pública `/evidence` (`EvidenceScreen.tsx:340`)? Por defecto (ADR-47) se deja y se propone un alias tipo `support@whetzy.com` | Dueño |
| H.50 | **DECIDIDA** 2026-11-06 (ADR-99 #13): `scripts.corpus.fetch` de las fuentes `reusar` va al setup script del entorno; lo añade el dueño en ajustes. Hasta entonces, descarga por sesión | Dueño |
| H.51 | Firmar ADR-63 (evidencia por fuente) y los valores del prior. Recomendado: 0,10/0,20/0,30; k = 4; puerta de 7 solo con práctica | Dueño |
| H.52 | Duelos: opt-out de ligas ⇒ no retar ni ser retado; caducidad a 7 días; sin XP; desempate por tiempo de servidor. El copy ya dice «por turnos» | DECIDIDO por delegación (ADR-69 #6, 2026-10-22) |
| H.53 | `exam_pass_predictor` (sin importadores en `backend/app`): retirarlo a `ml/` (recomendado) o conectarlo tras una bandera | Dueño |
| H.54 | DECIDIDO (ADR-70): ADR-61 fiel, edad mínima 16; titular persona física; Chipre y el código al constituir la entidad | Dueño |
| H.55 | **DECIDIDA** 2026-11-06: ADR-92 firmada (lección larga como campo nuevo; la corta no se toca; fin de la pausa de ADR-70 #5). Piloto Sonnet NO superado (4–5 de 10, 11-06); el dueño ordenó repetirlo (§5.5) y el v2 tampoco pasa (3 de 10, 7 con grave; PR #448): decide el dueño sacar las largas del calendario; esquema y pantalla siguen en `[S1] NECESITO` #89 | Dueño |
| H.56 | «Panel de equipo» prometido en `docs/legal/b2b_pilot_offer_*.md` sin producto. Recomendado: retirar la promesa (S4) | Dueño |
| H.57 | **DECIDIDA** 2026-11-06 (ADR-99 #12): Sonnet = `claude-sonnet-5-5`, Haiku = `claude-haiku-5-5`; Fable y Opus vetados; tabla de `CLAUDE.md` al día | Dueño |
| H.58 | Las 119 preguntas del barrido de la Oleada 0 (`docs/archive/verificacion/claims-2026-10-16.md`, «Escalados»), con la opción recomendada primero | Dueño |
| H.66 | CI sin runner otra vez (`runner_id: 0`, 2 s; serie 49 y #345): revisar Actions (ADR-81 #4) | Dueño |

## 5. Bitácora de decisiones

> Decisiones archivadas en `docs/archive/LEDGER_HISTORY.md` §J.
> ADRs formales: `docs/DECISIONS.md`.

---

## 6. Cadena de sesiones

> → `docs/archive/LEDGER_HISTORY.md` §G

- 2026-10-16 · Oleada 0 (serie 41), rama `claude/ultracode-0-docs-sync`

- Adaptive engine replay: servicio puro `app.services.engine_transition_replay.replay_engine_transition` incorporado en rama #489. Reconstruye BKT/Elo/FSRS desde snapshot versionado y falla cerrado ante datos incompletos; pruebas escritas/no ejecutadas; aún no endpoint/job, ni ledger para todos los caminos no-Quiz.


- 2026-11-29 · #489: `apply_evidence()` ahora permite capturar el snapshot BKT/Elo/FSRS; el endpoint de duelos lo persiste junto al evento JSON y el test exige replay `verified`. Commits `6dab92a`, `db0bdd8`, `1dcead9`. Prueba escrita/no ejecutada. Pendiente inventario de todos los orígenes no-Quiz y contrato de replay histórico IRT para Placement.


- 2026-11-29 · #489: test-out aprobado persiste transiciones en la columna privada `MockExamAttempt.engine_transition_ledger`; duelos persisten `engine_transition_snapshot` por respuesta en Duel JSON. Export y purga cubiertos por pruebas: solo se exporta el lado propio y se elimina solo el lado del participante purgado. Placement ahora enlaza CAT+EAP con `replay_placement_sitting()`, validando selección, historial, módulos, frontera y habilidad EAP previa. Pool vivo exhaustivo no demostrable; suites escritas/no ejecutadas.


- Corrección de privacidad: los snapshots de test-out se almacenan en `MockExamAttempt.engine_transition_ledger` (columna privada nueva y migración protectora), nunca dentro del `report` expuesto al alumno. Prueba actualizada; migración/export/purge pendientes de ejecución.


- Corrección del contrato de replay: se incluye `bkt.p_guess_override` en snapshots; es entrada necesaria para reproducir la observación BKT de preguntas MCQ/test-out. CI HEAD `0ba79373`, run `46252802340`: 4 jobs, `runner_id=0`, `steps=[]`; suites no ejecutadas.


- 2026-11-29 · BKT: nueva migración `20261130_bkt_parameter_provenance` y campos de versión/provenance/muestra/usuarios/fecha. Los priors `bkt-content-prior-v1` registran los ítems fuente y la fórmula exacta. Las filas legacy `calibrated` quedan `legacy_unverified`; no hay pipeline de calibración/promotion, por lo que no se afirma calibración productiva. Tests escritos/no ejecutados.


- Último CI consultado: run `46253263996` en HEAD `c546afde`; 4/4 jobs `runner_id=0`, `steps=[]`. No ejecutó suites. Migraciones nuevas de test-out y provenance BKT sin ejecutar.


- 2026-11-29 · CAT: snapshot de entrega conserva pool candidato filtrado por banda, parámetros IRT, banda/módulo, política, scores Fisher y semilla SHA-256 reproducible para pasos estratificados. verify_cat_selection() verifica selección y RNG; no prueba exhaustividad de la consulta viva. Exportación mock_exam_attempts y purga de ledger test-out cubiertas por fixtures; suites aún no ejecutadas.


- CI más reciente sobre HEAD cadf459: run 46259305144, intento 2. Los cuatro jobs (backend/frontend/Android/E2E) terminaron con runner_id=0 y steps=[]; no hubo ejecución. No registrar PASS.



- BKT calibration code exists as dry-run-first, user-holdout fitting of p_l0/p_t. Production promotion is intentionally blocked for ordinary answer events because assistance telemetry is not yet supplied; no real skill has been promoted by this change. The CLI must not be used to bypass that gate.


- 2026-11-29 · #489: CAT selection and EAP now replay as one sitting via replay_placement_sitting(); it checks selected-vs-answered item, prior EAP ability, administered IDs, module usage and frontier outcomes. Frozen pool is band-filtered, with nearest-band fallback (including equidistant bands), Fisher scores and SHA-256 seeded stratified draw. Limitation: cannot prove live DB query exhaustiveness. Tests written/not executed.
- 2026-11-29 · #489: BKT dry-run calibration pipeline fits p_l0/p_t with user-level holdout and provenance digest. Promotion is fail-closed until server-owned assistance telemetry explicitly confirms no hints/tutor/solution exposure; current ordinary practice events are ineligible. Parameter version/source/provenance digest now travel in engine transition snapshots.
- 2026-11-29 · #489: non-Quiz coverage reconciled: duel JSON stores each participant's transition; test-out uses private MockExamAttempt.engine_transition_ledger. Export includes own duel answers/test-out ledger; purge redacts only the deleted participant's duel answers and preserves the opponent. Regression tests added, not executed.
- 2026-11-29 · #489: source-level Alembic audit covers 89 revision files and one head (20261130_bkt_parameter_provenance); AST graph and ScriptDirectory head tests added. Runtime and PostgreSQL validation not executed.


- 2026-11-29 · #489: se añadió `placement_audit.replay_placement_session()` y CLI read-only para reconstruir CAT+EAP directamente desde StudySession/Response persistidos, incluyendo validación de la selección pendiente en sesiones abiertas. Estados: verified, partial_verified, mismatch, unreplayable. No escribe ni repara registros.


- 2026-11-29 · #489: alcance de evidencia documentado sin sobreafirmar: replay es reproducible/consistente con snapshots, pero no es no-repudio ni tamper-proof; pool CAT no demuestra exhaustividad de la consulta viva. Firma/HMAC y clave externa quedan como control futuro.


- 2026-11-29 · #489: segunda regresión de asistencia: tutor entregado antes de crear la sesión de práctica (evento con `session_id=NULL`) debe excluir la respuesta posterior del collector BKT por usuario/pregunta. Test añadido en `backend/tests/integration/test_quiz.py`; pendiente de ejecución. Esto verifica el caso conservador cross-session sin atribuir retrospectivamente eventos posteriores.
- Revalidación GitHub: run `46261052449`, asociado al HEAD previo `1a3d6731e86dbab826b7584d04a7f31253c62bde`; backend/frontend/Android/E2E concluyeron `failure` con `steps=null`. No hay evidencia de checkout ni ejecución de suites; no clasificar como PASS ni como fallo funcional.
- Commits de continuidad de esta sesión: prueba de regresión de asistencia previa a sesión y actualización del diagnóstico CI. PR #489 sigue OPEN/DRAFT; master y producción sin cambios. No se ejecutaron migraciones, no se promovieron parámetros BKT y no se fusionó.

- 2026-11-29 · #489: endurecimiento temporal de la atribución de asistencia. `submit_answer()` captura `answer_received_at` al entrar al servicio, antes de consultas/lock/procesamiento, y usa ese límite para consultar eventos tutor/hint/solution. Una entrega concurrente que termina durante el procesamiento de la respuesta no puede contaminar retrospectivamente una respuesta ya recibida por el servidor. El `now` posterior se conserva para la transición de los motores; no se cambia la semántica temporal de BKT/Elo/FSRS.
- Tests añadidos en `backend/tests/integration/test_quiz.py`: tutor antes de crear sesión excluye respuesta posterior; tutor después de respuesta no reescribe el snapshot histórico. Se verificó estructuralmente que `learning_assistance_events` está clasificada en exportación RGPD, purga y registrada en `Base.metadata`; ejecución pendiente.
- CI HEAD `19981df31fc796e5499045a51800f58122c45f69`: run `46261435050`; backend/frontend/Android/E2E `failure`, `steps=null`, logs de job no disponibles. No hay evidencia de ejecución de tests. PR #489 permanece OPEN/DRAFT, no merge; migraciones y calibración productiva no ejecutadas.

- 2026-11-29 · #489: se extrajo `_assistance_context_at()` para que la atribución temporal sea un contrato puro de consulta y se añadió test de límite: un evento tutor anterior al `answer_received_at` cuenta; un hint posterior no cuenta. Junto con las dos regresiones de flujo (tutor pre-sesión y tutor post-respuesta), quedan tres pruebas nuevas para los límites de atribución. No ejecutadas.
- Último HEAD de código observado: `24dda10f54f28c14c06f6ff32333cb1dcb41531c`. PR #489 OPEN/DRAFT, mergeable=true en la lectura resumida más reciente, 359 archivos y 997 commits. La consulta de workflow runs para ese SHA aún no devuelve ejecución; el último run disponible sigue siendo `46261435050` en el HEAD anterior, cuatro jobs `failure` con `steps=null`. No se declara PASS.

- 2026-11-29 · #489 · **oleada de integridad del replay y privacidad RGPD**:
  - `engine_transition_replay.py` ahora valida tipos JSON originales antes de conversiones BKT/Elo/FSRS: contadores, probabilidades, K, ratings, estados FSRS, pesos, grados, retención, intervalos y timestamps. Rechaza booleanos usados como enteros y números serializados como strings. Errores BKT se encapsulan como `TransitionReplayError`.
  - Se añadieron ocho casos parametrizados adicionales (17 escenarios de tipos inválidos en total) a `test_quiz_engine_transition.py`; escritos, no ejecutados.
  - La prueba Alembic compara el grafo AST con el loader real `ScriptDirectory`, todas las revisiones descubiertas y el head canónico `20261130_bkt_parameter_provenance`; escrita, no ejecutada.
  - La purga de cuenta conserva la fila mínima de auditoría administrativa (acción/fecha), pero pone actor/target a NULL y limpia reason/data/IP cuando la cuenta aparece en cualquiera de los dos roles. Esto evita que el ID de la fila users seudonimizada mantenga una asociación indirecta.
  - La exportación RGPD incluye las acciones donde la persona fue actor o afectado y elimina IDs de ambas partes e IP; se añadieron pruebas de regresión para ambos caminos y para la minimización en purga. Escritas, no ejecutadas.
  - La matriz de retención se actualizó: el evento mínimo de auditoría sigue sujeto a decisión aprobada de plazo/acceso; no se declara anonimización legal ni se inventan plazos.
  - CI observado en el HEAD previo `d131439ab4df4184330de1e4e21595ca1c5faccd`: run `46262837629`; los cuatro jobs backend/frontend/Android/E2E concluyeron failure con `steps=null`, sin logs accesibles. No hubo evidencia de checkout ni ejecución de código. No registrar PASS.
  - PR #489 permanece OPEN/DRAFT, sin merge ni deploy; master y producción sin cambios. PostgreSQL, upgrade/downgrade/re-upgrade, suites, calibración real y release siguen pendientes.

### Continuidad no destructiva y timeout de cliente — 2026-11-29

- Se preservan PR #489, master, producción y las ramas históricas. No se fusiona ni borra ninguna rama por antigüedad o nombre.
- PR #489 incorpora límites de 30 s por defecto, 45 s para tutor y 60 s para exportación. El timeout cubre también la lectura del body JSON.
- Un timeout de una mutación se representa como resultado incierto: no se reintenta automáticamente ni se registra como respuesta guardada offline. Quiz pide actualizar/reconciliar antes de repetir.
- Fallos transitorios del refresh no invalidan la sesión. Solo una respuesta no transitoria que demuestra credencial inválida puede cerrar sesión.
- Tests añadidos para fetch colgado, body colgado y refresh que se agota; escritos, no ejecutados.
- Los nuevos documentos de gobierno/UX/invariantes/deuda son referencias de aceptación; el ledger y los ADR siguen siendo las fuentes de estado y decisión.
- No se cambia el recuento DONE de ninguna serie. La serie 55 sigue 0/17 DONE; un cambio implementado con pruebas pendientes sigue PARCIAL/abierto.

### Cola jobs: tipos legacy fail-closed — 2026-11-29

La auditoría de productores confirma que no hay código de la aplicación que cree filas `Job`. Se retiran `send_email`, `export_csv` y `dkt_retrain` del registry activo porque no existe productor/contrato aprobado para la cola. Email sigue por los servicios directos; CSV no tiene contrato aprobado; DKT permanece offline-only. La compatibilidad de nombres se mantiene, pero la ejecución falla explícitamente con `DisabledJobTypeError` / `job_type_disabled`; tipos no registrados fallan con `unknown_job_type`.

Tests añadidos en `backend/tests/test_background.py`: las tres filas legacy y un tipo desconocido deben terminar en `failed`, con `completed_at`, error explícito y sin `result`. Están escritos, no ejecutados.

Esto no cierra el gate de resiliencia: faltan lease/recuperación para filas que quedan `running` tras caída de proceso, timeout por job, política de idempotencia/reconciliación y dead-letter. No reintentar filas con efectos externos sin conocer su resultado.

### Worker — claim cancellation y carrera entre workers (2026-11-29)

En la rama, un claim cancelado antes del handler usa una liberación condicionada: solo devuelve a queued filas que siguen running y mantienen el started_at del claim original. Si otro worker las ha reclamado y actualizado el timestamp, no se modifica su estado. Durante ejecución, el worker hace rollback de cambios DB no confirmados y registra failed/outcome_unknown antes de propagar cancelación.

Esto es protección de carrera puntual, no lease recovery de crashes. El test de cancelación de claim simula un worker sucesor. Tests escritos, no ejecutados; el gate DEBT-OPS-01 sigue abierto.

### Snapshot de continuidad — HEAD `101f453bcd4bbc4d35bea583f1f92b17b06f2830` / run 46272384695 (2026-11-29)

PR #489 sigue OPEN / DRAFT / unmerged / mergeable. HEAD `101f453bcd4bbc4d35bea583f1f92b17b06f2830`; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; 1.185 commits ahead, 0 behind; 382 archivos (+31.094/−2.797). CI run 46272384695: los cuatro jobs terminan en failure con steps=null; ninguna prueba se acredita como ejecutada.

La oleada añade deadlines a rutas HTTP directas, estados de resultado incierto, baja Push segura y tests de regresión; también corrige fail-closed de jobs legacy y su ruta de cancelación/claim. Código en rama; tests escritos/no ejecutados. No inferir aceptación, seguridad completa, WCAG, SLO, migraciones PostgreSQL, staging ni producción.

### Snapshot de cierre de esta oleada — PR #489 / HEAD `294d33aa1f7b09dc9eec1709aac18c01e5466805` (2026-11-29)

PR #489 OPEN / DRAFT / unmerged / mergeable. Rama feat/whetzy-clean-transform-2026-11-28; base ea3e11b59f472bb0e8842dd56ab1f740af5a4855; 1.190 commits ahead, 0 behind; 382 archivos (+31.164/−2.797).

Run 46272537127: backend/frontend/Android/E2E failure con steps=null; ninguna suite se acredita ejecutada. Sin cambios en master ni producción, sin migraciones productivas.

La oleada añade protocolos de aceptación no destructivos, invariantes, gates UX, deuda priorizada, deadlines en rutas HTTP, estado incierto para POST, baja Push segura, y worker fail-closed con cancelación/claim release. Los tests están escritos, no ejecutados. Serie 55 sigue 0/17 DONE; no hay porcentaje global.


### Continuidad 2026-11-29 — worker UUID claim ownership / API deadlines

- #489: API deadline ahora compite explícitamente operación, timeout y cancelación del caller; cubre fetch + lectura JSON incluso si un transporte/test reader ignora AbortSignal. Cancelación del caller no se reclasifica como caída de red. Las mutaciones con timeout conservan `outcome=unknown` y no se reintentan.
- #489: `jobs.claim_token UUID NULL` se añade en `20261130_job_claim_token` después de `20261130_admin_action_log_context`. El worker asigna token aleatorio por claim y exige ID + status + UUID para release/terminal transition. El downgrade se protege contra descarte de tokens presentes.
- #489: excepciones del handler y COMMIT terminal ambiguo pasan a estado manual-reconciliation/outcome-unknown; si el COMMIT de done sí persistió, el UPDATE condicional no sobrescribe done. El tipo disabled/unknown sigue fallo determinista previo al handler.
- Tests frontend/backend/migración y grafo añadidos; **escritos, no ejecutados**. No subir DONE de la serie ni claim de release verificado.
- CI run `46273380932` para HEAD `608694ad12e2ad0d41d11e34bd5cffe5e49c9f87`: los cuatro jobs en failure con `steps=null`; no se acredita checkout ni ejecución de comandos. La causa raíz de asignación de runner no queda expuesta por esta lectura.
- Nueva revisión source head: `20261130_job_claim_token`; migración no aplicada en ninguna base desde esta oleada. Sin master/producción/WI modificados.
