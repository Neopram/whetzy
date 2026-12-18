# WHETZY — Inventario de sesiones, ramas y PR

> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (tras la fusión #406 y la subida de una imagen de diseño por el dueño). Los números salen de `git` y de la API de GitHub, no de memoria. Parte de la misión de documentación integral: ver [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md).

## 0. Cómo leer este documento y sus límites

- **Clasificación de afirmaciones** que usa todo este conjunto de documentos: **Verificado** (lo observé yo en esta misión: código, `git`, salida de un comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**.
- **No puedo leer las transcripciones de otras sesiones.** Con las herramientas de esta sesión solo accedo a su registro resumido (título, estado, rama, resumen de la última acción). Lo que una sesión dice haber hecho solo está **verificado** si lo he contrastado con el repositorio; si no, consta como *No verificado*.
- **«Integrada» es un indicio, no una prueba.** `git rev-list` mide ancestría; un PR fusionado por *squash* parece «no fusionado». Para refinarlo comparé, fichero a fichero, el contenido de la rama con el de `master` (columna *Igual en master*). Si `master` evolucionó después, el porcentaje baja aunque el trabajo sí entró.

## 1. Sesiones de Claude Code accesibles desde la cuenta

Obtenidas con `list_sessions` y `get_session` (10 sesiones en total). **Corrección a lo que dije antes en esta conversación:** `ListAgents` devolvía «ninguna sesión alcanzable» porque solo lista pares con los que se puede intercambiar mensajes; **sí existen otras sesiones de Whetzy en la cuenta**, tres de ellas actualizadas hoy.

| Sesión | Estado | Creada → última actividad (UTC) | Modelo | Rama | Relación con Whetzy |
|---|---|---|---|---|---|
| `session_01WruEMjvpLW7jAqJDoYm4G8` «Progreso del proyecto y oportunidades de mercado» | **en curso** (esta sesión, coordinadora) | 2026-09-26 → 2026-11-02 | Sonnet 5.5 (cambió a Haiku 5.5 y volvió) | `claude/youthful-allen-i8k7zb*` (≈109 ramas) | Directa |
| `session_01MaG41oNfLqmHjTvjyQUkm5` «Sobreescrituras de código en repo» | en reposo, completada, desconectada | 2026-11-02 21:16 → 21:24 | Sonnet 5.5 | `claude/fervent-dirac-bncy96` (**no existe en `origin`**) | Directa (auditoría de merges) |
| `session_01MaG41o6dBhq2f1f8ocTGyo` «Código visual de tarjeta» | en reposo, completada, desconectada | 2026-11-02 21:14 → 21:52 | Sonnet 5.5 | `claude/youthful-mayer-l9w6t9` (**no existe en `origin`**) | Directa (auditoría de merges) |
| `session_01MaG41ooET1QG3q2axjVdJT` «Contenido con Haiku 5.5 — Plan C» | en reposo, **bloqueada esperando decisión del dueño**, desconectada | 2026-10-31 → 2026-11-02 21:23 | Haiku 5.5 | `claude/haiku-piloto-2026-11-01` (existe, 3 commits sin integrar) | Directa (contenido) |
| `session_016GGjQci4kdixemKRHAeWkZ` «Reglas de hierro Whetzy 1» | archivada | 2026-10-02 → 2026-10-12 | Sonnet 5 | `s1-marketplace-public-catalog` (existe, 1 commit sin integrar) | Directa (sesión S1; PR #183 cerrado sin fusionar) |
| `session_01WNFZeE5g8JJDU13fzexN6C` «Estrategia de productos y venta» | archivada | 2026-09-04 → 2026-09-06 | — | — | **No verificada** (solo título) |
| `session_01CkJq3pB215rjKPEV2FYaan` «PSM ejecución 100 % Fable 5.1» | archivada | 2026-09-04 → 2026-09-07 | — | — | **No verificada** (solo título) |
| `session_01HcMtRUwNdHUwzRwuBpLYsd` «Vicks» | archivada | 2026-09-03 → 2026-09-07 | — | — | **No verificada**; por el título, probablemente ajena |
| `session_017xXrk7XF1CoaS6UTyzfiX8` «Carta a Stam: decisiones de traducción» | archivada | 2026-08-28 | — | — | **No verificada**; por el título, probablemente ajena |
| `session_01DLQQvj53ocdHjMkg85ec8D` «Reconstruir historial profesional desde 2017» | archivada | 2026-08-20 | — | — | **No verificada**; por el título, ajena a Whetzy. No se leyó ni se documenta su contenido |

Las cinco últimas son de origen `claude_code_cli` (entorno puente). **No he abierto ni resumido su contenido**: los tres títulos que parecen personales quedan fuera de esta documentación a propósito.

### 1.1 Qué afirma cada sesión y cuánto he podido contrastar

| Sesión | Afirmación registrada | Contraste con el repositorio | Clasificación |
|---|---|---|---|
| Esta (coordinadora) | PR #392…#406 fusionados por el dueño; PR #407–#410 abiertos en borrador; ramas de H2/H6/H7 | `git log origin/master`, `list_pull_requests`, pruebas ejecutadas (ver [`WHETZY_TESTING_AND_QUALITY.md`](WHETZY_TESTING_AND_QUALITY.md)) | **Verificado** (con las salvedades de cada PR) |
| «Sobreescrituras de código en repo» | Informe de solo lectura que corrige 4 afirmaciones previas (rewrites, revert, solape de PRs, CHANGELOG/STATUS) y propone 3 pasos para verificar merges con ambos padres y la suite completa | Su rama no está en `origin`; no hay artefactos que contrastar | **No verificado** |
| «Código visual de tarjeta» | «Sin pérdida de código confirmada tras los merges; el dueño debe confirmar 2 cambios de comportamiento; quedan 30 merges sin base por auditar» | Sin rama ni artefactos. **Tarea abierta**: los «2 cambios de comportamiento» y los «30 merges» no están identificados en ningún fichero | **No verificado** |
| «Contenido con Haiku 5.5 — Plan C» | Piloto de lecciones **no superado (6/10)**; plan de contenido de 20.170 líneas entregado como adjunto; espera elegir entre parar, Plan A o segunda ronda | La rama existe con 3 commits (`743566a6`, `1d9c2704`, `d2d818ec`): el último dice «piloto de lecciones (no superado: 6/10) y dossier §12». El plan de 20.170 líneas **no está en el repositorio** | **Parcialmente verificado** (resultado 6/10 en un commit; el plan, no) |
| «Reglas de hierro Whetzy 1» | Feature 28.8 (catálogo público del marketplace) lista para revisión; PR #183 esperaba el veredicto del nivel 2 | La rama existe (+1 commit, 6 ficheros). El PR #183 se **cerró sin fusionar** (ADR-97). La rama está 889 commits por detrás de `master` | **Obsoleto** (PR cerrado) y **sin integrar** |

## 2. Resumen de ramas

- **297 ramas remotas** (sin `master`). **250 sin commits fuera de `master`** (ancestría). **47 con commits que `master` no contiene.**
  - sin integrar (¿sustituida?): **14**
  - sin diferencias de contenido con master: **10**
  - parcial o evolucionada: **10**
  - trabajo nuevo, sin integrar: **8**
  - mayormente integrada: **5**
- Por autor del último commit: Claude (284), Neopram (10), railway-app[bot] (3).
- Prefijos habituales: `claude/youthful-allen-i8k7zb-*` (esta sesión coordinadora, una rama por unidad de trabajo), `claude/serie-NN-*` y `claude/ultracode-*` (series del ledger), `claude/<adjetivo>-<nombre>-<id>` (una por sesión de Claude Code), `s1-*`/`s2-*` (sesiones paralelas S1–S6, ver `docs/SESIONES.md`), `railway/*` (bot de Railway) y `ccr-*`.

## 3. Ramas con trabajo que `master` no contiene

Ordenadas por fecha. *Ficheros* = tocados desde la base común; *Igual en master* = cuántos de ellos están hoy idénticos en `master`.

| Rama | Fecha | Commits +/− | Ficheros | Igual en master | Categoría | PR | Último commit |
|---|---|---|---|---|---|---|---|
| `claude/youthful-allen-i8k7zb-a11y-copy` | 2026-11-02 | +1/−1 | 6 | 0 % | trabajo nuevo, sin integrar | #407 | fix(a11y,copy): campos de hueco con nombre, foco del buscador de términos y |
| `claude/youthful-allen-i8k7zb-admin-hmac` | 2026-11-02 | +1/−1 | 27 | 0 % | trabajo nuevo, sin integrar | — | fix(seguridad): las rutas de script exigen HMAC en todos los entornos; X-Ad |
| `claude/youthful-allen-i8k7zb-cifras-free` | 2026-11-02 | +1/−1 | 15 | 0 % | trabajo nuevo, sin integrar | #410 | fix(catalogo): las cifras del catálogo no se publican a Free ni a anónimos  |
| `claude/youthful-allen-i8k7zb-db-integridad` | 2026-11-02 | +2/−1 | 11 | 0 % | trabajo nuevo, sin integrar | #408 | docs: cabeza de Alembic y recuento de migraciones tras H4 y H5 |
| `claude/youthful-allen-i8k7zb-fix-fecha-precios` | 2026-11-02 | +1/−1 | 1 | 0 % | trabajo nuevo, sin integrar | — | fix(test): la «verificación futura» de test_llm_prices usaba una fecha que  |
| `claude/youthful-allen-i8k7zb-hoy-estado` | 2026-11-02 | +3/−1 | 16 | 0 % | trabajo nuevo, sin integrar | — | fix(test): la «verificación futura» de test_llm_prices usaba una fecha que  |
| `claude/youthful-allen-i8k7zb-reembolso-revocado` | 2026-11-02 | +3/−1 | 15 | 0 % | trabajo nuevo, sin integrar | #409 | fix(certificaciones): un reembolso revoca la compra en vez de borrarla (H6) |
| `claude/youthful-allen-i8k7zb-salida-tiendas` | 2026-11-02 | +2/−1 | 7 | 0 % | trabajo nuevo, sin integrar | — | fix(tiendas): fichas sin cifras del catálogo, iOS 1.0.0 y release_check est |
| `claude/haiku-piloto-2026-11-01` | 2026-11-01 | +3/−143 | 45 | 0 % | sin integrar (¿sustituida?) | — | qa(piloto): resultados del piloto de lecciones (no superado: 6/10) y dossie |
| `claude/youthful-allen-i8k7zb-auditoria` | 2026-11-01 | +3/−132 | 15 | 0 % | sin integrar (¿sustituida?) | — | Merge remote-tracking branch 'origin/claude/funny-clarke-ffig3a' into claud |
| `claude/youthful-allen-i8k7zb-estado-cuenta` | 2026-11-01 | +3/−143 | 15 | 0 % | sin integrar (¿sustituida?) | — | fix(54.1): §7 n.º 1 — bootstrap del dueño retira la suspensión; el relleno  |
| `claude/youthful-allen-i8k7zb-guarda-command` | 2026-11-01 | +1/−126 | 1 | 0 % | sin integrar (¿sustituida?) | — | fix(test): la guarda «sin receta en lo público» no cuenta el Command Center |
| `claude/youthful-allen-i8k7zb-neon-v3` | 2026-10-31 | +4/−159 | 5 | 60 % | mayormente integrada | — | docs(design): barra superior de escritorio descartada por el dueño |
| `claude/youthful-allen-i8k7zb-email-2` | 2026-10-29 | +1/−304 | 0 | 100 % | sin diferencias de contenido con master | — | Merge pull request #357 from Neopram/claude/youthful-allen-i8k7zb-email-3 |
| `claude/youthful-allen-i8k7zb-wip-51` | 2026-10-28 | +10/−322 | 28 | 36 % | parcial o evolucionada | — | feat(51.7): /evidence enseña el motor con alumnos simulados, dicho como tal |
| `claude/youthful-allen-i8k7zb-serie34` | 2026-10-25 | +4/−418 | 15 | 13 % | parcial o evolucionada | — | Merge pull request #332 from Neopram/claude/eager-turing-we9rna |
| `claude/youthful-allen-i8k7zb-h50` | 2026-10-23 | +1/−503 | 4 | 0 % | sin integrar (¿sustituida?) | — | Corpus en la nube: script de descarga para las fuentes-repo (H.50) |
| `claude/youthful-allen-i8k7zb-checkout` | 2026-10-21 | +2/−586 | 27 | 70 % | mayormente integrada | — | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-legal-prerender` | 2026-10-21 | +2/−586 | 13 | 77 % | mayormente integrada | — | Merge #321 (arreglos de base del CI) en la rama |
| `claude/intelligent-meitner-6dixro` | 2026-10-20 | +1/−658 | 2 | 0 % | sin integrar (¿sustituida?) | — | fix(frontend): páginas públicas sin sesión en el idioma del navegador |
| `claude/serie-40-2-widgets` | 2026-10-20 | +1/−658 | 4 | 0 % | sin integrar (¿sustituida?) | — | 40.2 (en curso): widget binarySearch y demos fuera de content/ |
| `claude/serie-44-1-usuarios-admin` | 2026-10-20 | +3/−656 | 6 | 17 % | parcial o evolucionada | — | Merge pull request #283 from Neopram/claude/serie-44-2-acciones-admin |
| `claude/serie-44-2-acciones-admin` | 2026-10-20 | +5/−656 | 23 | 30 % | parcial o evolucionada | — | Merge pull request #284 from Neopram/claude/serie-44-3-pestanas-admin |
| `claude/serie-44-3-pestanas-admin` | 2026-10-20 | +7/−656 | 27 | 26 % | parcial o evolucionada | — | Merge pull request #285 from Neopram/claude/serie-44-4-docs-soporte |
| `claude/serie-44-4-docs-soporte` | 2026-10-20 | +6/−656 | 27 | 26 % | parcial o evolucionada | — | Merge claude/serie-44-3-pestanas-admin (admin_action_log clasificada para e |
| `claude/43-5-estudiar-sin-ruta` | 2026-10-17 | +1/−1359 | 2 | 100 % | mayormente integrada | — | 43.5: useApi cancela la petición anterior también en reload() |
| `claude/43-6-sql-test-aislado` | 2026-10-17 | +2/−742 | 3 | 0 % | sin integrar (¿sustituida?) | — | 43.6: sin test ejecutable el paso SQL no se aprueba; un \x00 no da 500 |
| `claude/serie-45-1-idioma-alta` | 2026-10-17 | +2/−742 | 14 | 43 % | parcial o evolucionada | — | 45.1: el e2e de «atrás» espera /login?lang=es tras «Entrar» |
| `claude/serie-45-2-un-correo` | 2026-10-17 | +2/−742 | 5 | 20 % | parcial o evolucionada | — | 45.2: verificar es atómico; dos clics a la vez ya no mandan dos bienvenidas |
| `claude/serie-45-3-franja-verificar` | 2026-10-17 | +2/−742 | 13 | 8 % | sin integrar (¿sustituida?) | — | 45.3: el e2e del duelo responde por data-testid, no por «el primer botón» |
| `claude/serie-45-4-pagina-verificar` | 2026-10-17 | +16/−742 | 33 | 30 % | parcial o evolucionada | — | Merge remote-tracking branch 'origin/master' into claude/serie-45-4-pagina- |
| `claude/ultracode-43-3-onboarding` | 2026-10-17 | +1/−778 | 0 | 100 % | sin diferencias de contenido con master | — | Merge pull request #234 from Neopram/claude/ultracode-43-4-ruta-activa |
| `s1-marketplace-public-catalog` | 2026-10-12 | +1/−889 | 6 | 0 % | sin integrar (¿sustituida?) | — | feat(28.8): catálogo público del marketplace de instructores |
| `claude/fix-alembic-heads` | 2026-10-11 | +1/−917 | 2 | 0 % | sin integrar (¿sustituida?) | — | fix(migraciones): tutor_tokens cuelga de oauth_pkce; dos heads tumbaban pro |
| `s1-hotfix-alembic-double-head` | 2026-10-11 | +1/−921 | 3 | 33 % | parcial o evolucionada | — | hotfix: cabeza doble de Alembic en master, mismo patrón que el #165 |
| `claude/youthful-allen-i8k7zb-track45` | 2026-10-05 | +2/−996 | 3 | 67 % | mayormente integrada | — | content(sources): indexa azure-ai-docs (CC BY 4.0) para track45 |
| `claude/loving-galileo-60vp6g-moderation-fix` | 2026-10-02 | +1/−1190 | 2 | 0 % | sin integrar (¿sustituida?) | — | fix(moderation): no bloquear palabras reales que contienen una bloqueada (1 |
| `ccr-2125b4ad-pljoyy-adr54-docs-master` | 2026-10-01 | +2/−1306 | 13 | 8 % | sin integrar (¿sustituida?) | — | docs(RUNBOOK): HEAD de Alembic 20261001_paddle_subscription_id (47) |
| `ccr-2125b4ad-pljoyy-inventario-docs` | 2026-10-01 | +1/−1355 | 0 | 100 % | sin diferencias de contenido con master | — | Merge pull request #54 from Neopram/ccr-2125b4ad-pljoyy-archivado |
| `claude/nice-hypatia-fe96xz` | 2026-10-01 | +1/−1331 | 1 | 0 % | sin integrar (¿sustituida?) | — | Marca H.30 (correo) como RESUELTA en el ledger |
| `claude/gallant-hypatia-o4fdgv` | 2026-09-28 | +956/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | docs(plan): solo mensual y anual — vitalicio y familiar descartados (dueño) |
| `claude/trusting-franklin-2wwmmr` | 2026-09-26 | +866/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | docs+tools: content QA tools in scripts/content_qa, afternoon of 2026-09-26 |
| `claude/clever-edison-4bzr2v` | 2026-09-25 | +670/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | Merge origin/master into claude/clever-edison-4bzr2v — renumerar lo de este |
| `feature/frontend-overhaul-v2` | 2026-09-24 | +624/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | fix(types): add is_admin to UserProfile and UserRead |
| `railway/code-change-LLHV1v` | 2026-09-23 | +593/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | fix: correct HEALTHCHECK CMD instruction in Dockerfile |
| `railway/code-change-o0cXJk` | 2026-09-23 | +593/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | fix: correct HEALTHCHECK instruction in Dockerfile |
| `railway/fix-deploy-e4bdca` | 2026-09-23 | +590/−1361 | 0 | 100 % | sin diferencias de contenido con master | — | fix: use valid CMD instruction in Dockerfile HEALTHCHECK |

**Lectura prudente:** una rama de octubre con «sin integrar» **no significa trabajo perdido ni pendiente**: puede estar sustituida por otra implementación (por ejemplo, el Command Center #363 sustituye a la serie `serie-44-*`). Antes de reutilizar cualquiera, compárese con `master`.

### 3.1 Ramas con valor propio que no están en `master`

- **Ocho ramas de esta sesión del 2026-11-02** (trabajo de la auditoría y de producto): `a11y-copy` (#407), `db-integridad` (#408), `reembolso-revocado` (#409, apilada sobre #408), `cifras-free` (#410), `admin-hmac` (H2, sin PR), `hoy-estado` (sin PR), `salida-tiendas` (sin PR) y `fix-fecha-precios` (sin PR). Detalle y orden de integración: [`WHETZY_GITHUB_DEPLOYMENT_ORDER.md`](WHETZY_GITHUB_DEPLOYMENT_ORDER.md).
- `claude/haiku-piloto-2026-11-01`: resultados y scripts del piloto de lecciones largas (45 ficheros, +1.549 líneas, `docs/AUDITORIA_CONTENIDO_2026-10-31.md`, `scripts/content_qa/piloto_lecciones/`). Resultado **6/10, no superado**. Decisión pendiente del dueño.
- `s1-marketplace-public-catalog`: feature 28.8 (catálogo público del marketplace de instructores), 6 ficheros. PR #183 cerrado sin fusionar.
- `claude/youthful-allen-i8k7zb-auditoria`, `…-estado-cuenta`, `…-guarda-command`, `…-neon-v3`, `…-h50`, `…-serie34`, `…-wip-51`, `…-checkout`, `…-legal-prerender`: trabajo de la sesión coordinadora de la semana del 2026-10-20 al 2026-11-01. Parte llegó a `master` por otras ramas (p. ej. 54.1 por la serie 54); **no he verificado rama a rama qué quedó fuera**.
- `claude/serie-44-*` (panel de administración) y `claude/serie-45-*` (alta, verificación de correo): serie de octubre, probablemente sustituida (Command Center #363; verificación de correo ya en `master`). **No verificado**.
- `claude/fix-alembic-heads` y `s1-hotfix-alembic-double-head`: arreglos de doble cabeza de Alembic del 2026-10-11. Hoy `master` tiene **una sola cabeza** (verificado), así que son históricas.

## 4. Ramas por sesión (agrupadas por nombre)

| Grupo | Ramas | Con commits sin integrar | Última actividad |
|---|---|---|---|
| `youthful-allen` | 109 | 19 | 2026-11-02 |
| `serie-NN (ultracode, por tareas)` | 39 | 9 | 2026-10-20 |
| `otras` | 17 | 2 | 2026-11-01 |
| `loving-galileo` | 17 | 1 | 2026-10-10 |
| `sleepy-faraday` | 16 | 0 | 2026-10-04 |
| `ccr-* (sesión CCR)` | 16 | 2 | 2026-10-01 |
| `sN-* (sesiones S1–S6, docs/SESIONES.md)` | 14 | 2 | 2026-10-12 |
| `NN-… (por tareas del ledger)` | 12 | 2 | 2026-10-18 |
| `ultracode-NN` | 11 | 1 | 2026-10-17 |
| `loving-fermi` | 9 | 0 | 2026-10-04 |
| `pensive-ride` | 5 | 0 | 2026-10-03 |
| `ecstatic-meitner` | 3 | 0 | 2026-10-04 |
| `railway/* (bot de Railway)` | 3 | 3 | 2026-09-23 |
| `dreamy-faraday` | 1 | 0 | 2026-11-01 |
| `funny-clarke` | 1 | 0 | 2026-11-01 |
| `wonderful-pasteur` | 1 | 0 | 2026-11-01 |
| `magical-davinci` | 1 | 0 | 2026-10-31 |
| `dreamy-clarke` | 1 | 0 | 2026-10-29 |
| `blissful-volta` | 1 | 0 | 2026-10-27 |
| `eager-turing` | 1 | 0 | 2026-10-27 |
| `keen-maxwell` | 1 | 0 | 2026-10-27 |
| `lucid-gauss` | 1 | 0 | 2026-10-27 |
| `wizardly-mendel` | 1 | 0 | 2026-10-25 |
| `duelo-partida` | 1 | 0 | 2026-10-20 |
| `intelligent-meitner` | 1 | 1 | 2026-10-20 |
| `funny-mayer` | 1 | 0 | 2026-10-19 |
| `serene-lovelace` | 1 | 0 | 2026-10-19 |
| `gracious-hopper` | 1 | 0 | 2026-10-17 |
| `oauth-sin` | 1 | 0 | 2026-10-17 |
| `amazing-ritchie` | 1 | 0 | 2026-10-13 |
| `vibrant-carson` | 1 | 0 | 2026-10-04 |
| `eloquent-davinci` | 1 | 0 | 2026-10-02 |
| `funny-franklin` | 1 | 0 | 2026-10-02 |
| `nice-hypatia` | 1 | 1 | 2026-10-01 |
| `gallant-tesla` | 1 | 0 | 2026-09-30 |
| `gallant-hypatia` | 1 | 1 | 2026-09-28 |
| `trusting-franklin` | 1 | 1 | 2026-09-26 |
| `clever-edison` | 1 | 1 | 2026-09-25 |
| `feature/*` | 1 | 1 | 2026-09-24 |

Los grupos `claude/<adjetivo>-<nombre>` corresponden a sesiones de Claude Code anteriores que **ya no aparecen en la lista de sesiones accesibles**: de ellas solo queda la rama. Su contenido es **No verificado** salvo lo que `master` incorpora.

## 5. PR abiertos y su cierre

Al empezar la misión había **4 PR abiertos**, todos en borrador y todos de la sesión coordinadora:

| PR | Rama de origen → destino | Objetivo | Estado de las pruebas (observado) | Dependencias |
|---|---|---|---|---|
| [#407](https://github.com/Neopram/whetzy/pull/407) | `a11y-copy` → `master` | H8–H10: campos de hueco con nombre accesible, foco del buscador de términos, Free sin «sin límite» | vitest entero 2.131/2.131; `tsc` y `oxlint` limpios; nivel 1 verde. CI de GitHub rojo por `runner_id: 0` (sin runner, no del código) | Independiente. Toca `i18n/*/common.json` y `CHANGELOG.md` (conflicto probable con #410) |
| [#408](https://github.com/Neopram/whetzy/pull/408) | `db-integridad` → `master` | H4 (`price_usd` a `Numeric(10,2)`) y H5 (índice parcial en `credit_ledger.lot_id`) | Migraciones probadas con Alembic real en Postgres (subida, bajada, negativa si un importe cambiaría); 45 pruebas del área. CI de GitHub rojo por falta de runner | Cadena de migraciones: `20261101_llm_calls` → `20261102_cert_price_numeric` → `20261102_credit_ledger_lot_idx` |
| [#409](https://github.com/Neopram/whetzy/pull/409) | `reembolso-revocado` → `db-integridad` | H6: el reembolso revoca la compra de certificación (`revoked_at`) en lugar de borrarla | 99 pruebas del área; 3 mutaciones en rojo; migración probada. CI de GitHub rojo por falta de runner | **Apilado sobre #408** (su migración encadena con la de #408) |
| [#410](https://github.com/Neopram/whetzy/pull/410) | `cifras-free` → `master` | H7: `/content/tracks` devuelve `total_questions: null` a Free; Marketplace, Rutas y Evidencia sin cifras del catálogo | vitest entero 2.135/2.135; 19 pruebas de backend del área; mutaciones en rojo. CI de GitHub rojo por falta de runner | Cambia contrato de la API (campo nullable). Obliga a regenerar capturas visuales |

Los **registros de cierre** (fecha, comentario y resultado) están al final de este documento, en el apartado «Registro de cierre».

## 6. Cómo recuperar una rama o reabrir un PR

Ninguna rama se elimina y ningún commit se borra. Para volver a trabajar con una rama:

```bash
git fetch origin <rama>
git switch -c <rama> origin/<rama>        # o: git worktree add ../w-<rama> origin/<rama>
```

Para **reabrir** un PR cerrado sin fusionar: en la página del PR, botón *Reopen pull request* (solo funciona si la rama de origen sigue existiendo, y existe). Si la base ha cambiado mucho, abre uno nuevo con la misma rama (`create_pull_request`, `head=<rama>`, `base=master`) y enlaza el cierre anterior. Los números y URLs de los PR cerrados se conservan en el apartado de registro.

## Apéndice A. Todas las ramas remotas

`estado` = sin commits fuera de `master` (**fusionada**) o con ellos (**pendiente**), por ancestría.

| Rama | Fecha | Autor | +/− | Estado | Último commit |
|---|---|---|---|---|---|
| `claude/youthful-allen-i8k7zb-a11y-copy` | 2026-11-02 | Claude | +1/−1 | pendiente | fix(a11y,copy): campos de hueco con nombre, foco del buscador de térmi |
| `claude/youthful-allen-i8k7zb-admin-hmac` | 2026-11-02 | Claude | +1/−1 | pendiente | fix(seguridad): las rutas de script exigen HMAC en todos los entornos; |
| `claude/youthful-allen-i8k7zb-cifras-free` | 2026-11-02 | Claude | +1/−1 | pendiente | fix(catalogo): las cifras del catálogo no se publican a Free ni a anón |
| `claude/youthful-allen-i8k7zb-db-integridad` | 2026-11-02 | Claude | +2/−1 | pendiente | docs: cabeza de Alembic y recuento de migraciones tras H4 y H5 |
| `claude/youthful-allen-i8k7zb-fix-fecha-precios` | 2026-11-02 | Claude | +1/−1 | pendiente | fix(test): la «verificación futura» de test_llm_prices usaba una fecha |
| `claude/youthful-allen-i8k7zb-hoy-estado` | 2026-11-02 | Claude | +3/−1 | pendiente | fix(test): la «verificación futura» de test_llm_prices usaba una fecha |
| `claude/youthful-allen-i8k7zb-reembolso-revocado` | 2026-11-02 | Claude | +3/−1 | pendiente | fix(certificaciones): un reembolso revoca la compra en vez de borrarla |
| `claude/youthful-allen-i8k7zb-salida-tiendas` | 2026-11-02 | Claude | +2/−1 | pendiente | fix(tiendas): fichas sin cifras del catálogo, iOS 1.0.0 y release_chec |
| `claude/dreamy-faraday-ujauvq` | 2026-11-01 | Claude | +0/−118 | fusionada | Merge master en 53.22b (publicCopy.sinReceta ya viene de #395) |
| `claude/funny-clarke-ffig3a` | 2026-11-01 | Claude | +0/−108 | fusionada | Merge origin/master (PR #395) en claude/funny-clarke-ffig3a |
| `claude/haiku-piloto-2026-11-01` | 2026-11-01 | Claude | +3/−143 | pendiente | qa(piloto): resultados del piloto de lecciones (no superado: 6/10) y d |
| `claude/wonderful-pasteur-1uqk85` | 2026-11-01 | Claude | +0/−31 | fusionada | docs(54.1): la fila pasa a DONE tras la fusión de #398 |
| `claude/youthful-allen-i8k7zb-actividad` | 2026-11-01 | Claude | +0/−14 | fusionada | Nuevo GET /progress/activity: actividad propia de hoy, 7 y 30 días |
| `claude/youthful-allen-i8k7zb-ajustes-f1` | 2026-11-01 | Claude | +0/−12 | fusionada | docs(changelog): entrada en posición propia para no chocar con otros P |
| `claude/youthful-allen-i8k7zb-api-md` | 2026-11-01 | Claude | +0/−122 | fusionada | docs(api): X-Admin-Key solo protege content, 4 rutas de analytics y st |
| `claude/youthful-allen-i8k7zb-auditoria` | 2026-11-01 | Claude | +3/−132 | pendiente | Merge remote-tracking branch 'origin/claude/funny-clarke-ffig3a' into  |
| `claude/youthful-allen-i8k7zb-auditoria-master` | 2026-11-01 | Claude | +0/−82 | fusionada | docs: recuento de INVENTARIO_DOCS (27 normativo-vivo, 231) tras fusion |
| `claude/youthful-allen-i8k7zb-decisiones` | 2026-11-01 | Claude | +0/−13 | fusionada | docs(decisiones): ADR-98, cuatro decisiones del dueño (Pro Max, regalo |
| `claude/youthful-allen-i8k7zb-docs53` | 2026-11-01 | Claude | +0/−16 | fusionada | Merge master (#385, #402) en docs53: CHANGELOG conserva las tres entra |
| `claude/youthful-allen-i8k7zb-estado-cuenta` | 2026-11-01 | Claude | +3/−143 | pendiente | fix(54.1): §7 n.º 1 — bootstrap del dueño retira la suspensión; el rel |
| `claude/youthful-allen-i8k7zb-guarda-command` | 2026-11-01 | Claude | +1/−126 | pendiente | fix(test): la guarda «sin receta en lo público» no cuenta el Command C |
| `claude/youthful-allen-i8k7zb-landing-pulido` | 2026-11-01 | Claude | +0/−31 | fusionada | feat(landing): titular nuevo, un solo arte en el hero y banderas de id |
| `claude/youthful-allen-i8k7zb-ledger55` | 2026-11-01 | Claude | +0/−31 | fusionada | docs(55): 55.9 — la 54.1 ya está fusionada (#398) |
| `claude/youthful-allen-i8k7zb-payout-id` | 2026-11-01 | Claude | +0/−118 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-serie54` | 2026-11-01 | Claude | +0/−115 | fusionada | docs(55): órdenes de cierre por sesión y orden de fusión medido (2026- |
| `claude/youthful-allen-i8k7zb-sin-cifras` | 2026-11-01 | Claude | +0/−13 | fusionada | docs(changelog): entrada en posición propia para no chocar con otros P |
| `claude/youthful-allen-i8k7zb-track09` | 2026-11-01 | Claude | +0/−73 | fusionada | Merge master (#366, #392, #394, #390) en PCEP: Alembic HEAD de master, |
| `claude/youthful-allen-i8k7zb-track44` | 2026-11-01 | Claude | +0/−44 | fusionada | Merge master (#375, #399, #366, #392, #394, #390) en AZ-900: ledger, C |
| `claude/youthful-allen-i8k7zb-ui-audit` | 2026-11-01 | Claude | +0/−24 | fusionada | Merge master (#402 portada) en ui-audit: CHANGELOG conserva ambas entr |
| `claude/g1-run-1` | 2026-10-31 | Claude | +0/−154 | fusionada | docs: auditoría de contenido 2026-10-31 (mandato Haiku-only, conflicto |
| `claude/magical-davinci-xh1h5i` | 2026-10-31 | Claude | +0/−164 | fusionada | qa(G1): controles de certificación, lote lo 15, ADR renumerados a 90.. |
| `claude/youthful-allen-i8k7zb-known-defects` | 2026-10-31 | Claude | +0/−178 | fusionada | docs: fila de INVENTARIO_DOCS para el README del banco de defectos |
| `claude/youthful-allen-i8k7zb-neon-v3` | 2026-10-31 | Claude | +4/−159 | pendiente | docs(design): barra superior de escritorio descartada por el dueño |
| `claude/youthful-allen-i8k7zb-done-1030` | 2026-10-30 | Claude | +0/−230 | fusionada | docs(ledger): DONE 51.5–51.7, 52.0, 52.1 y 52.3 tras su fusión y check |
| `claude/youthful-allen-i8k7zb-ledger-w` | 2026-10-30 | Claude | +0/−208 | fusionada | docs(ledger): compactar 14 filas DONE en §2 y archivarlas en LEDGER_HI |
| `claude/youthful-allen-i8k7zb-track11` | 2026-10-30 | Claude | +0/−211 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-wip-51-5` | 2026-10-30 | Claude | +0/−257 | fusionada | Merge remote-tracking branch 'origin/master' into wip-51-5 |
| `claude/dreamy-clarke-oge2qq` | 2026-10-29 | Claude | +0/−285 | fusionada | fix(duelos): la lista se reintenta sola ante un 5xx o un corte de red |
| `claude/youthful-allen-i8k7zb` | 2026-10-29 | Claude | +0/−297 | fusionada | docs(50.7): nivel 2 verde y §7 confirmada en 219a4868; falta la fusión |
| `claude/youthful-allen-i8k7zb-archivo` | 2026-10-29 | Claude | +0/−289 | fusionada | docs(ledger): 41 filas DONE de series abiertas pasan a LEDGER_HISTORY  |
| `claude/youthful-allen-i8k7zb-email-2` | 2026-10-29 | Neopram | +1/−304 | pendiente | Merge pull request #357 from Neopram/claude/youthful-allen-i8k7zb-emai |
| `claude/youthful-allen-i8k7zb-s52-base` | 2026-10-29 | Claude | +0/−277 | fusionada | Merge master (#364: filas DONE archivadas) en la base de la serie 52 |
| `claude/youthful-allen-i8k7zb-s52-pantallas` | 2026-10-29 | Claude | +0/−253 | fusionada | test(52.2): la guarda del anillo es un aviso con su alcance escrito |
| `claude/youthful-allen-i8k7zb-titular` | 2026-10-29 | Claude | +0/−285 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-wip-52` | 2026-10-29 | Claude | +0/−253 | fusionada | test(52.2): la guarda del anillo es un aviso con su alcance escrito |
| `claude/youthful-allen-i8k7zb-email` | 2026-10-28 | Claude | +0/−306 | fusionada | fix(correo): las respuestas y las bajas ya no se pierden en noreply@ |
| `claude/youthful-allen-i8k7zb-email-3` | 2026-10-28 | Claude | +0/−304 | fusionada | feat(correo): avisos de seguridad — verificación en dos pasos, contras |
| `claude/youthful-allen-i8k7zb-legal` | 2026-10-28 | Claude | +0/−306 | fusionada | fix(legal): la privacidad habla del equipo de Whetzy, no del titular |
| `claude/youthful-allen-i8k7zb-wip-51` | 2026-10-28 | Claude | +10/−322 | pendiente | feat(51.7): /evidence enseña el motor con alumnos simulados, dicho com |
| `claude/blissful-volta-lpopv4` | 2026-10-27 | Claude | +0/−347 | fusionada | Merge origin/master en la rama del fix de la Liga |
| `claude/eager-turing-we9rna` | 2026-10-27 | Claude | +0/−358 | fusionada | Merge origin/master (#343, 49.2) en la rama de 49.3 |
| `claude/keen-maxwell-i27mc6` | 2026-10-27 | Claude | +0/−363 | fusionada | fix(contenido): la lección l030104 ya no depende de la versión de Pyth |
| `claude/lucid-gauss-r7znda` | 2026-10-27 | Claude | +0/−342 | fusionada | FSRS-6 de verdad en engine/fsrs.py, portado de py-fsrs (32.5) |
| `claude/wizardly-mendel-bk7f4k` | 2026-10-25 | Claude | +0/−495 | fusionada | Fija el idioma del test de banco vacío en needs_lesson |
| `claude/youthful-allen-i8k7zb-serie34` | 2026-10-25 | Neopram | +4/−418 | pendiente | Merge pull request #332 from Neopram/claude/eager-turing-we9rna |
| `claude/youthful-allen-i8k7zb-ui34-46` | 2026-10-24 | Claude | +0/−485 | fusionada | e2e de #329: insignia SQL de Proyectos con contraste AA y admin.spec c |
| `claude/unificar-deps-2026-10-23` | 2026-10-23 | Claude | +0/−499 | fusionada | Fija dompurify 3.4.17 con override: el audit de CI falla por crítico |
| `claude/youthful-allen-i8k7zb-docs-ui` | 2026-10-23 | Claude | +0/−497 | fusionada | Docs al día con el código (revisión completa de la UI del 2026-10-23) |
| `claude/youthful-allen-i8k7zb-h50` | 2026-10-23 | Claude | +1/−503 | pendiente | Corpus en la nube: script de descarga para las fuentes-repo (H.50) |
| `claude/youthful-allen-i8k7zb-auditoria-tracks` | 2026-10-22 | Claude | +0/−504 | fusionada | Merge master (PR #322 fusionado) en la rama de la auditoría de tracks |
| `claude/youthful-allen-i8k7zb-unificado` | 2026-10-22 | Claude | +0/−514 | fusionada | ADR-70 §4: edad 16 también en las fichas de Android e iOS |
| `claude/youthful-allen-i8k7zb-auth-ola2` | 2026-10-21 | Claude | +0/−582 | fusionada | e2e: «¿Olvidaste tu contraseña?» en entrada.spec y enlaces legales en  |
| `claude/youthful-allen-i8k7zb-catalogo-campos` | 2026-10-21 | Claude | +0/−584 | fusionada | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-checkout` | 2026-10-21 | Claude | +2/−586 | pendiente | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-ci-base` | 2026-10-21 | Claude | +0/−1360 | fusionada | touchTargets: espera exacta a que ningún ancestro tenga escala distint |
| `claude/youthful-allen-i8k7zb-cierre-movimiento` | 2026-10-21 | Claude | +0/−1358 | fusionada | Merge #321 (touchTargets: espera exacta al transform) |
| `claude/youthful-allen-i8k7zb-docs-1021` | 2026-10-21 | Claude | +0/−596 | fusionada | docs: coherencia docs ↔ código ↔ ledger tras #305–#307 y Google en pro |
| `claude/youthful-allen-i8k7zb-landing-ola2` | 2026-10-21 | Claude | +0/−582 | fusionada | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-legal-prerender` | 2026-10-21 | Claude | +2/−586 | pendiente | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-ligas` | 2026-10-21 | Claude | +0/−1360 | fusionada | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-medicion` | 2026-10-21 | Claude | +0/−582 | fusionada | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-reactivacion-reloj` | 2026-10-21 | Claude | +0/−594 | fusionada | Reactivación: el código lleva la fecha del `now` del job, no la del re |
| `claude/youthful-allen-i8k7zb-sistema-visual` | 2026-10-21 | Claude | +0/−582 | fusionada | e2e: el config principal ignora visual.spec.ts (tiene su propio config |
| `claude/youthful-allen-i8k7zb-tutor-modos` | 2026-10-21 | Claude | +0/−584 | fusionada | Merge #321 (arreglos de base del CI) en la rama |
| `claude/youthful-allen-i8k7zb-widgets-piloto` | 2026-10-21 | Claude | +0/−583 | fusionada | Merge #321 (arreglos de base del CI) en la rama |
| `claude/certificado-idioma` | 2026-10-20 | Claude | +0/−657 | fusionada | Certificado público (e informe y legales) en el idioma del visitante |
| `claude/corpus-cc0-regla` | 2026-10-20 | Claude | +0/−657 | fusionada | fix(corpus): CC BY 4.0 ya no se clasifica como CC0 |
| `claude/duelo-partida-grabada` | 2026-10-20 | Claude | +0/−657 | fusionada | Duelo: partida grabada, quien juega segundo ve cómo le fue al rival en |
| `claude/editor-contraste` | 2026-10-20 | Claude | +0/−657 | fusionada | Editor de código: tema propio con todos los tokens a ≥ 4,5:1 (WCAG AA) |
| `claude/integracion-2026-10-20` | 2026-10-20 | Claude | +0/−609 | fusionada | integración: el AudioContext falso del recuento (#273) con el búfer mu |
| `claude/intelligent-meitner-6dixro` | 2026-10-20 | Claude | +1/−658 | pendiente | fix(frontend): páginas públicas sin sesión en el idioma del navegador |
| `claude/movil-android-debug` | 2026-10-20 | Claude | +0/−601 | fusionada | Merge remote-tracking branch 'origin/master' into claude/movil-android |
| `claude/movil-ios` | 2026-10-20 | Claude | +0/−601 | fusionada | Merge remote-tracking branch 'origin/master' into claude/movil-ios |
| `claude/serie-40-2-widgets` | 2026-10-20 | Claude | +1/−658 | pendiente | 40.2 (en curso): widget binarySearch y demos fuera de content/ |
| `claude/serie-44-1-usuarios-admin` | 2026-10-20 | Neopram | +3/−656 | pendiente | Merge pull request #283 from Neopram/claude/serie-44-2-acciones-admin |
| `claude/serie-44-2-acciones-admin` | 2026-10-20 | Neopram | +5/−656 | pendiente | Merge pull request #284 from Neopram/claude/serie-44-3-pestanas-admin |
| `claude/serie-44-3-pestanas-admin` | 2026-10-20 | Neopram | +7/−656 | pendiente | Merge pull request #285 from Neopram/claude/serie-44-4-docs-soporte |
| `claude/serie-44-4-docs-soporte` | 2026-10-20 | Claude | +6/−656 | pendiente | Merge claude/serie-44-3-pestanas-admin (admin_action_log clasificada p |
| `claude/serie-46-10-opcion-xp` | 2026-10-20 | Claude | +0/−657 | fusionada | 46.10: la opción late o tiembla y el «+XP» vuela de la tarjeta al marc |
| `claude/serie-46-11-llama-racha` | 2026-10-20 | Claude | +0/−657 | fusionada | 46.11: la llama de la racha crece en tres tramos y el comodín pone un  |
| `claude/serie-46-12-contadores-hoy` | 2026-10-20 | Claude | +0/−655 | fusionada | 46.12: Hoy cuenta misiones y rutas desde la última visita |
| `claude/serie-46-13-liga-preparacion` | 2026-10-20 | Claude | +0/−657 | fusionada | 46.13: Liga y Preparación entran escalonadas; la ▲ de ascenso late una |
| `claude/serie-46-14-esqueletos` | 2026-10-20 | Claude | +0/−657 | fusionada | 46.14: esqueletos de carga en vez de «Cargando…» suelto, sin empeorar  |
| `claude/serie-46-15a-entrada` | 2026-10-20 | Claude | +0/−655 | fusionada | 46.15 A: la prueba de nivel marca un punto por respuesta y el nivel ap |
| `claude/serie-46-15b-aprender` | 2026-10-20 | Claude | +0/−656 | fusionada | 46.15 B: movimiento en las pantallas de aprender |
| `claude/serie-46-15c-competir` | 2026-10-20 | Claude | +0/−656 | fusionada | 46.15 C: movimiento en las pantallas de competir |
| `claude/serie-46-15d-progreso` | 2026-10-20 | Claude | +0/−653 | fusionada | 46.15 D: el escalonado de una lista larga cabe en DUR.response |
| `claude/serie-46-15e-comprar` | 2026-10-20 | Claude | +0/−652 | fusionada | 46.15 E: movimiento en las pantallas de comprar |
| `claude/serie-46-16-guarda-movimiento` | 2026-10-20 | Claude | +0/−657 | fusionada | 46.16: tokens de duración y guarda del movimiento |
| `claude/serie-46-2c-sonido-primer-toque` | 2026-10-20 | Claude | +0/−657 | fusionada | 46.2c: el audio se enciende en el primer toque y los interruptores dan |
| `claude/serie-46-3c-primer-minuto` | 2026-10-20 | Claude | +0/−656 | fusionada | Merge remote-tracking branch 'origin/master' into claude/serie-46-3c-p |
| `claude/serie-46-6a-analitica-fx` | 2026-10-20 | Claude | +0/−654 | fusionada | 46.6a: analítica de efectos anónima (fx_emitted, fx_skipped, interrupt |
| `claude/serie-46-7b-recuento` | 2026-10-20 | Claude | +0/−656 | fusionada | Merge remote-tracking branch 'origin/master' into claude/serie-46-7b-r |
| `claude/serie-46-adr68-movimiento` | 2026-10-20 | Claude | +0/−654 | fusionada | PLAN §7.6: la guarda vigila el bloque global de movimiento reducido, n |
| `claude/serie-46-ledger-ola2` | 2026-10-20 | Claude | +0/−657 | fusionada | ledger: 40.1, 46.2b, 46.8 y 46.9 DONE; 40.2 según ADR-67 D1 |
| `claude/fix-profiletab-flaky` | 2026-10-19 | Claude | +0/−671 | fusionada | test(profileTab): esperar al perfil cargado antes de escribir |
| `claude/funny-mayer-n1wuu0` | 2026-10-19 | Claude | +0/−680 | fusionada | Merge remote-tracking branch 'origin/master' into w268 |
| `claude/serene-lovelace-yji3mg` | 2026-10-19 | Claude | +0/−678 | fusionada | Merge remote-tracking branch 'origin/master' into w245 |
| `claude/serie-40-1-interactive` | 2026-10-19 | Claude | +0/−671 | fusionada | 40.1: tipo `interactive` con checkers en cliente y servidor [MIGRACIÓN |
| `claude/serie-46-2b-haptics` | 2026-10-19 | Claude | +0/−671 | fusionada | 46.2b: vibración nativa con @capacitor/haptics (ADR-67 D4) |
| `claude/serie-46-8-mascota-brief` | 2026-10-19 | Claude | +0/−669 | fusionada | 46.8: brief de la mascota para un ilustrador, con tres direcciones boc |
| `claude/serie-46-9-sonido-por-defecto` | 2026-10-19 | Claude | +0/−671 | fusionada | 46.9: el sonido viene encendido por defecto (ADR-67 D3) |
| `claude/serie-46-decisiones-d1-d4` | 2026-10-19 | Claude | +0/−669 | fusionada | test(profileTab): esperar al perfil cargado antes de escribir |
| `claude/serie-46-ledger-ola1` | 2026-10-19 | Claude | +0/−681 | fusionada | ledger: 46.0, 46.1b y 46.2 DONE con verificador §7; 46.1, 46.3 y 46.7  |
| `claude/43-5-placement-solo-prueba` | 2026-10-18 | Claude | +0/−717 | fusionada | 43.5: /quiz/start ya no acepta mode=placement (la prueba de nivel va p |
| `claude/43-6-proceso-sandbox` | 2026-10-18 | Claude | +0/−717 | fusionada | 43.6: el sandbox SQL corre en un proceso hijo que se mata al vencer el |
| `claude/43-6-reloj-sin-proceso` | 2026-10-18 | Claude | +0/−690 | fusionada | 43.6: el test del reloj del sandbox mide la comprobación, no el arranq |
| `claude/iconos-propios` | 2026-10-18 | Claude | +0/−716 | fusionada | inventario de docs: fila de design/iconos/PROCEDENCIA.md |
| `claude/quiz-event-id-por-usuario` | 2026-10-18 | Claude | +0/−710 | fusionada | Merge origin/master into claude/quiz-event-id-por-usuario |
| `claude/railway-healthcheck-300` | 2026-10-18 | Claude | +0/−717 | fusionada | railway: healthcheckTimeout a 300 s, para que quepa la carga de conten |
| `claude/serie-46-0-dieta-ledger` | 2026-10-18 | Claude | +0/−713 | fusionada | ledger: 46.0 dieta (61.371 → 59.384 B) y alta de la serie 46 |
| `claude/serie-46-1-feedback-quiz` | 2026-10-18 | Claude | +0/−696 | fusionada | 46.1: la respuesta del quiz no tapa el código, con anillo de combo y f |
| `claude/serie-46-1b-eventos` | 2026-10-18 | Claude | +0/−699 | fusionada | 46.1b: /quiz/answer devuelve events[] con los hitos que cruzó la respu |
| `claude/serie-46-2-feedbackfx` | 2026-10-18 | Claude | +0/−704 | fusionada | Merge origin/master into claude/serie-46-2-feedbackfx |
| `claude/serie-46-3-estados` | 2026-10-18 | Claude | +0/−701 | fusionada | Merge origin/master into claude/serie-46-3-estados |
| `claude/serie-46-3b-inicio` | 2026-10-18 | Claude | +0/−696 | fusionada | 46.3b: Hoy celebra una vez la misión completada y la skill que sube de |
| `claude/serie-46-7-ceremonias` | 2026-10-18 | Claude | +0/−685 | fusionada | INVENTARIO_DOCS: el resumen cuenta la fila que trajo master (histórico |
| `claude/43-4-repasos-ruta-activa` | 2026-10-17 | Claude | +0/−1360 | fusionada | 43.4: los repasos de Hoy son de la ruta activa |
| `claude/43-5-estudiar-sin-ruta` | 2026-10-17 | Claude | +1/−1359 | pendiente | 43.5: useApi cancela la petición anterior también en reload() |
| `claude/43-5-puerta-leccion` | 2026-10-17 | Claude | +0/−725 | fusionada | 43.5: el simulacro (modo exam) y el repaso vencido también exigen la l |
| `claude/43-5-reload-cancela` | 2026-10-17 | Claude | +0/−1354 | fusionada | 43.5: useApi cancela la petición anterior también en reload() |
| `claude/43-5-siguiente-pregunta` | 2026-10-17 | Claude | +0/−721 | fusionada | 43.5: con la puerta de lección cerrada, /quiz/answer no sirve siguient |
| `claude/43-6-memoria-sandbox` | 2026-10-17 | Claude | +0/−1357 | fusionada | 43.6: el sandbox SQL acota su memoria; un MemoryError no da 500 |
| `claude/43-6-reloj-sandbox` | 2026-10-17 | Claude | +0/−721 | fusionada | 43.6: el sandbox SQL mira el reloj cada 100 instrucciones, no cada 100 |
| `claude/43-6-sql-test-aislado` | 2026-10-17 | Claude | +2/−742 | pendiente | 43.6: sin test ejecutable el paso SQL no se aprueba; un \x00 no da 500 |
| `claude/43-6-tiempo-sandbox` | 2026-10-17 | Claude | +0/−725 | fusionada | 43.6: el sandbox SQL acota el coste de una sola llamada (valores de 16 |
| `claude/gracious-hopper-49un93` | 2026-10-17 | Claude | +0/−771 | fusionada | docs: plan del alta con correo (serie 45): idioma de la cuenta, un sol |
| `claude/ledger-serie-43-44` | 2026-10-17 | Claude | +0/−756 | fusionada | ledger: serie 45 (alta con correo) antes de la 44; ADR-66 con E1-E6 |
| `claude/ledger-serie-45` | 2026-10-17 | Claude | +0/−739 | fusionada | ledger: 43.3, 43.7 y 43.8 DONE; 43.4, 43.5 y 43.6 vuelven a TODO (§7 r |
| `claude/oauth-sin-configurar-404` | 2026-10-17 | Claude | +0/−769 | fusionada | OAuth: proveedor sin configurar → 404 en vez de 503 (alerta de Sentry) |
| `claude/serie-45-1-idioma-alta` | 2026-10-17 | Claude | +2/−742 | pendiente | 45.1: el e2e de «atrás» espera /login?lang=es tras «Entrar» |
| `claude/serie-45-2-un-correo` | 2026-10-17 | Claude | +2/−742 | pendiente | 45.2: verificar es atómico; dos clics a la vez ya no mandan dos bienve |
| `claude/serie-45-3-franja-verificar` | 2026-10-17 | Claude | +2/−742 | pendiente | 45.3: el e2e del duelo responde por data-testid, no por «el primer bot |
| `claude/serie-45-4-pagina-verificar` | 2026-10-17 | Claude | +16/−742 | pendiente | Merge remote-tracking branch 'origin/master' into claude/serie-45-4-pa |
| `claude/ultracode-0-docs-sync` | 2026-10-17 | Claude | +0/−797 | fusionada | docs: la API vigente es api.whetzy.com (#228) y H.61 para COOKIE_DOMAI |
| `claude/ultracode-43-1-sesion-iphone` | 2026-10-17 | Claude | +0/−797 | fusionada | 43.1: la API ya está en api.whetzy.com (#228); el puente sigue hasta H |
| `claude/ultracode-43-1b-entre-sitios` | 2026-10-17 | Claude | +0/−783 | fusionada | 43.1b: e2e con la API en otro sitio y cookies de terceros bloqueadas |
| `claude/ultracode-43-2-registro` | 2026-10-17 | Claude | +0/−801 | fusionada | 43.2: registro sin fricción y errores traducidos por campo |
| `claude/ultracode-43-2b-registro` | 2026-10-17 | Claude | +0/−783 | fusionada | 43.2b: hallazgos del verificador §7 de 43.2 |
| `claude/ultracode-43-3-onboarding` | 2026-10-17 | Neopram | +1/−778 | pendiente | Merge pull request #234 from Neopram/claude/ultracode-43-4-ruta-activa |
| `claude/ultracode-43-4-ruta-activa` | 2026-10-17 | Claude | +0/−778 | fusionada | 43.4: ruta activa (D5), Hoy filtrado por ella (D6) y readiness sobre t |
| `claude/ultracode-43-5-leccion-primero` | 2026-10-17 | Claude | +0/−776 | fusionada | 43.5: dos tests cuya premisa cambió con la lección primero (nivel 2 en |
| `claude/ultracode-43-6-proyectos` | 2026-10-17 | Claude | +0/−773 | fusionada | Merge branch 'claude/ultracode-43-5-leccion-primero' into claude/ultra |
| `claude/ultracode-43-7-playground` | 2026-10-17 | Claude | +0/−771 | fusionada | Merge branch 'claude/ultracode-43-6-proyectos' into claude/ultracode-4 |
| `claude/ultracode-43-8-puerta` | 2026-10-17 | Claude | +0/−754 | fusionada | Merge remote-tracking branch 'origin/master' into claude/ultracode-43- |
| `claude/youthful-allen-i8k7zb-atras` | 2026-10-16 | Claude | +0/−825 | fusionada | «Atrás» y la entrada a la app: el acceso no queda en el historial, /au |
| `claude/youthful-allen-i8k7zb-button` | 2026-10-16 | Claude | +0/−825 | fusionada | Acciones principales de Auth, contraseña, verificación y Duelo con el  |
| `claude/youthful-allen-i8k7zb-button2` | 2026-10-16 | Claude | +0/−825 | fusionada | Perfil y Quiz con el Button común; el resumen del quiz cabe en 390 px |
| `claude/youthful-allen-i8k7zb-cssmod` | 2026-10-16 | Claude | +0/−807 | fusionada | Catalogo y perfil publico con CSS en modulos, no en hojas globales |
| `claude/youthful-allen-i8k7zb-e2e2` | 2026-10-16 | Claude | +0/−813 | fusionada | E2E en verde de punta a punta (54/56) y una URL de fuente que ensancha |
| `claude/youthful-allen-i8k7zb-e2esel` | 2026-10-16 | Claude | +0/−819 | fusionada | E2E: los botones de Quiz se buscan por su nombre, no por la clase borr |
| `claude/youthful-allen-i8k7zb-otel` | 2026-10-16 | Claude | +0/−813 | fusionada | Dependencias del backend: #210, #211 y #212 juntas (OpenTelemetry van  |
| `claude/youthful-allen-i8k7zb-perfil` | 2026-10-16 | Claude | +0/−833 | fusionada | Perfil: «Instructor» solo para creadores y «Admin» solo para el dueño; |
| `claude/youthful-allen-i8k7zb-plural` | 2026-10-16 | Claude | +0/−829 | fusionada | bands.evidence con plural: «1 respuesta · 1 acierto», no «1 respuestas |
| `claude/youthful-allen-i8k7zb-rgba` | 2026-10-16 | Claude | +0/−807 | fusionada | Colores a tokens: sin rgba() en los .module.css, con guarda (serie 34) |
| `claude/youthful-allen-i8k7zb-rutas` | 2026-10-16 | Claude | +0/−819 | fusionada | «Atrás» dentro de la app: cada pantalla principal con su URL (PR B) |
| `claude/youthful-allen-i8k7zb-theta` | 2026-10-16 | Claude | +0/−819 | fusionada | Prueba de nivel: theta por EAP con prior, no Newton sin proteccion |
| `claude/youthful-allen-i8k7zb-tokens` | 2026-10-16 | Claude | +0/−829 | fusionada | Borrar cuenta con tokens, el Button común y campos con su etiqueta (se |
| `claude/youthful-allen-i8k7zb-bandas2` | 2026-10-15 | Claude | +0/−837 | fusionada | bandas de ADR-60 en el resto de pantallas: ni el informe ni las rutas  |
| `claude/youthful-allen-i8k7zb-evidencia` | 2026-10-15 | Claude | +0/−833 | fusionada | Evidencia sin notas propias a competidores; la certificación no se cob |
| `claude/youthful-allen-i8k7zb-hoy` | 2026-10-15 | Claude | +0/−835 | fusionada | Hoy: arreglos de la pasada del 2026-10-15 (PR 1b del plan de pantallas |
| `claude/youthful-allen-i8k7zb-landing2` | 2026-10-15 | Claude | +0/−844 | fusionada | FAQ: la pregunta del certificado sin «certificación oficial» (ADR-49,  |
| `claude/youthful-allen-i8k7zb-owner` | 2026-10-15 | Neopram | +0/−840 | fusionada | Merge pull request #202 from Neopram/claude/youthful-allen-i8k7zb-owne |
| `claude/youthful-allen-i8k7zb-owner-fix` | 2026-10-15 | Claude | +0/−839 | fusionada | test de la cola de reportes con el dueño: admin ya no abre el panel (# |
| `claude/amazing-ritchie-gbb95e` | 2026-10-13 | Claude | +0/−847 | fusionada | landing: capturas del hero rehechas con la app real y la marca nueva |
| `claude/youthful-allen-i8k7zb-alta` | 2026-10-13 | Claude | +0/−865 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-motor` | 2026-10-13 | Claude | +0/−870 | fusionada | motor conectado: DKT sin prueba de nivel, P(G) por formato, duelo sin  |
| `claude/youthful-allen-i8k7zb-muerto` | 2026-10-13 | Claude | +0/−869 | fusionada | fuera services/db.ts: la caché offline de preguntas que nadie importa |
| `claude/youthful-allen-i8k7zb-reservadas2` | 2026-10-13 | Claude | +0/−859 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-bandas` | 2026-10-12 | Claude | +0/−887 | fusionada | bandas: fuera una comprobación de longitud que oxlint marca como inúti |
| `claude/youthful-allen-i8k7zb-elo` | 2026-10-12 | Claude | +0/−887 | fusionada | Elo: el aprendizaje del ítem es inmutable para el contenido (migración |
| `claude/youthful-allen-i8k7zb-landing` | 2026-10-12 | Claude | +0/−888 | fusionada | landing y evidencia sin promesas falsas (D-6, D-7, D-8, D-13) |
| `claude/youthful-allen-i8k7zb-limpieza` | 2026-10-12 | Claude | +0/−888 | fusionada | raíz sin basura y PLAN_MAESTRO al día (D-27, D-29) |
| `claude/youthful-allen-i8k7zb-metricas` | 2026-10-12 | Claude | +0/−887 | fusionada | H4: instrumento de acierto al primer intento en preguntas no vistas |
| `claude/youthful-allen-i8k7zb-placement` | 2026-10-12 | Claude | +0/−888 | fusionada | placement no rebaja el dominio ganado (D-18) |
| `claude/youthful-allen-i8k7zb-predeploy` | 2026-10-12 | Claude | +0/−888 | fusionada | arranque: tareas a boot_tasks.sh, listo para el pre-deploy de Railway  |
| `claude/youthful-allen-i8k7zb-webhooks` | 2026-10-12 | Claude | +0/−888 | fusionada | webhooks de Paddle: deduplicación, orden y reembolso de suscripción (D |
| `s1-marketplace-public-catalog` | 2026-10-12 | Claude | +1/−889 | pendiente | feat(28.8): catálogo público del marketplace de instructores |
| `claude/fix-alembic-heads` | 2026-10-11 | Claude | +1/−917 | pendiente | fix(migraciones): tutor_tokens cuelga de oauth_pkce; dos heads tumbaba |
| `claude/youthful-allen-i8k7zb-cadenas` | 2026-10-11 | Claude | +0/−912 | fusionada | test de /evidence: lee las cifras de lib/catalog.ts |
| `claude/youthful-allen-i8k7zb-certificados` | 2026-10-11 | Claude | +0/−912 | fusionada | test de /evidence: lee las cifras de lib/catalog.ts |
| `claude/youthful-allen-i8k7zb-contenido-43-45` | 2026-10-11 | Claude | +0/−932 | fusionada | Merge origin/master tras fusión de #160/#161; resuelve conflicto CATAL |
| `claude/youthful-allen-i8k7zb-docs-catalogo` | 2026-10-11 | Claude | +0/−939 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-docs-competencia` | 2026-10-11 | Claude | +0/−940 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/youthful-allen-i8k7zb-ejecutables` | 2026-10-11 | Claude | +0/−913 | fusionada | master en verde: dos tests desfasados y dos errores de mypy |
| `claude/youthful-allen-i8k7zb-guardas` | 2026-10-11 | Claude | +0/−912 | fusionada | test de /evidence: lee las cifras de lib/catalog.ts |
| `claude/youthful-allen-i8k7zb-hotfix-alembic` | 2026-10-11 | Claude | +0/−916 | fusionada | hotfix(alembic): una sola head — tutor_tokens cuelga de oauth_pkce |
| `claude/youthful-allen-i8k7zb-privacidad` | 2026-10-11 | Claude | +0/−912 | fusionada | master en verde: dos tests desfasados y dos errores de mypy |
| `claude/youthful-allen-i8k7zb-reservadas` | 2026-10-11 | Claude | +0/−936 | fusionada | Merge branch contenido-43-45 into reservadas; cifras → 11.964 Q |
| `s1-hotfix-alembic-double-head` | 2026-10-11 | Claude | +1/−921 | pendiente | hotfix: cabeza doble de Alembic en master, mismo patrón que el #165 |
| `s1-tutor-token-quota` | 2026-10-11 | Claude | +0/−922 | fusionada | Merge origin/master en s1-tutor-token-quota; cifras → 11.964 Q |
| `claude/loving-galileo-60vp6g-public-profile` | 2026-10-10 | Claude | +0/−973 | fusionada | docs(mapa): mapear VerifyEmailPage / /verify-email (guarda [14] check_ |
| `hotfix/migration-rev-id-too-long` | 2026-10-10 | Claude | +0/−969 | fusionada | hotfix: rename migration rev ID to fit varchar(32) — prod CRASHED |
| `s1-course-enroll-payment` | 2026-10-10 | Claude | +0/−969 | fusionada | fix(41.6): bloquear con 402 la inscripción a un curso de pago sin cobr |
| `s1-logout-revoke` | 2026-10-10 | Claude | +0/−969 | fusionada | fix(41.18): logout invalida de verdad el refresh, no solo borra cookie |
| `s1-oauth-pkce` | 2026-10-10 | Claude | +0/−960 | fusionada | fix(41.14): OAuth state atado a cookie + PKCE; migración con ID corto |
| `s1-tutor-guard` | 2026-10-10 | Claude | +0/−969 | fusionada | fix(41.5): el tutor rechaza examen en curso y banco reservado; no cobr |
| `claude/loving-galileo-60vp6g-served-question` | 2026-10-05 | Claude | +0/−982 | fusionada | docs: corregir el estado de A.1 en PLAN_MAESTRO.md (#127) |
| `claude/youthful-allen-i8k7zb-track45` | 2026-10-05 | Claude | +2/−996 | pendiente | content(sources): indexa azure-ai-docs (CC BY 4.0) para track45 |
| `s1-session-expiry` | 2026-10-05 | Claude | +0/−1010 | fusionada | fix(api): logout() podía entrar en bucle infinito al cerrar una sesión |
| `s1-status-health` | 2026-10-05 | Claude | +0/−1005 | fusionada | fix(status): la página /status nunca podía distinguir "caída" de "solo |
| `claude/ecstatic-meitner-2x08pf-marketing-pages` | 2026-10-04 | Claude | +0/−1063 | fusionada | feat(marketing): /blog con contenido real; /carrera y /empresas honest |
| `claude/loving-fermi-oow6if-candidate-n1` | 2026-10-04 | Claude | +0/−1063 | fusionada | I.4: N+1 de _candidate_skill_ids en /quiz/start y /quiz/answer |
| `claude/loving-fermi-oow6if-domain-mastery` | 2026-10-04 | Claude | +0/−1063 | fusionada | C.2: una sola función de dominio de ruta, "sin datos" en vez de 0.1 |
| `claude/loving-fermi-oow6if-domain-thresholds` | 2026-10-04 | Claude | +0/−1062 | fusionada | C.1 fix: content_loader.py no puede importar de app.services.engine |
| `claude/loving-fermi-oow6if-ml-admin` | 2026-10-04 | Claude | +0/−1063 | fusionada | S.2: /ml/rollback y /ml/ab-stats pasan a solo admin |
| `claude/loving-fermi-oow6if-simulacro-ready` | 2026-10-04 | Claude | +0/−1062 | fusionada | B.11: readiness con umbral explícito de "listo para el simulacro" |
| `claude/loving-fermi-oow6if-testout-floor` | 2026-10-04 | Claude | +0/−1063 | fusionada | S.9: el corte del test-out nunca es 0, y un test-out aprobado no baja  |
| `claude/loving-galileo-60vp6g-annual-plan` | 2026-10-04 | Claude | +0/−1077 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-galile |
| `claude/loving-galileo-60vp6g-answer-leak` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(S.3): QuestionPublic leaba la respuesta de fill_blank antes de res |
| `claude/loving-galileo-60vp6g-email-escape` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(S.8): email.py metía display_name sin escapar en el cuerpo HTML |
| `claude/loving-galileo-60vp6g-oauth-unverified-email` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(S.14): OAuth enlazaba a una cuenta existente sin comprobar que su  |
| `claude/loving-galileo-60vp6g-paddle-webhooks` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(S.7): webhooks de Paddle -- cancelar por id, reembolsos, carrera e |
| `claude/loving-galileo-60vp6g-push-hardening` | 2026-10-04 | Claude | +0/−1048 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-galile |
| `claude/loving-galileo-60vp6g-refresh-jvs` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(S.1): /auth/refresh no comprobaba jvs contra jwt_version |
| `claude/loving-galileo-60vp6g-self-enroll` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(S.6): un instructor podía inscribirse en su propio curso y generar |
| `claude/loving-galileo-60vp6g-tutor-hardening` | 2026-10-04 | Claude | +0/−1033 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-galile |
| `claude/loving-galileo-60vp6g-verify-email` | 2026-10-04 | Claude | +0/−1014 | fusionada | fix(0.2): /verify-email sin página en el frontend, y el endpoint recha |
| `claude/sleepy-faraday-fhfmd3-authz-matrix` | 2026-10-04 | Claude | +0/−1028 | fusionada | chore(authz): matriz regenerada tras el #128 (GET /progress/thresholds |
| `claude/sleepy-faraday-fhfmd3-g-skip-locked` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(jobs): la cola de trabajos se reclama por lotes con FOR UPDATE SKI |
| `claude/sleepy-faraday-fhfmd3-ledger-noche` | 2026-10-04 | Claude | +0/−1075 | fusionada | Merge remote-tracking branch 'origin/master' into claude/sleepy-farada |
| `claude/sleepy-faraday-fhfmd3-lesson-act` | 2026-10-04 | Claude | +0/−1063 | fusionada | test(lesson): render dentro de act en lessonScreen.icons (fallaba al a |
| `claude/sleepy-faraday-fhfmd3-quiz-act` | 2026-10-04 | Claude | +0/−1085 | fusionada | test(quiz): render dentro de act en quizScreen.evidence (fallaba al az |
| `claude/sleepy-faraday-fhfmd3-s12-tracks` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(content): retirar un track con is_active=false, nunca borrarlo (S. |
| `claude/sleepy-faraday-fhfmd3-s13-csrf` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(security): con cookie de sesión, solo un origen de la lista cambia |
| `claude/sleepy-faraday-fhfmd3-s16-secret` | 2026-10-04 | Claude | +0/−1063 | fusionada | fix(config): en producción, el arranque falla con una SECRET_KEY de ej |
| `claude/vibrant-carson-iult4i` | 2026-10-04 | Claude | +0/−1063 | fusionada | docs(legal): 7 propuestas verificadas sobre Términos/Privacidad/Reembo |
| `claude/youthful-allen-i8k7zb-docs-sync` | 2026-10-04 | Claude | +0/−1011 | fusionada | docs(PLAN_CONTENIDO): pendiente medido el 2026-10-04 (4.118) y leccion |
| `claude/youthful-allen-i8k7zb-plan-fixes` | 2026-10-04 | Claude | +0/−1007 | fusionada | docs: enmienda del PLAN_MAESTRO — 16 incoherencias corregidas tras ver |
| `claude/youthful-allen-i8k7zb-plan-maestro` | 2026-10-04 | Claude | +0/−1009 | fusionada | docs: PLAN_MAESTRO.md — norte del producto aprobado por el dueño (2026 |
| `claude/youthful-allen-i8k7zb-track46` | 2026-10-04 | Claude | +0/−1016 | fusionada | Merge origin/master into claude/youthful-allen-i8k7zb-track46 |
| `s1-exit-confirmation` | 2026-10-04 | Claude | +0/−1011 | fusionada | fix(nav): el swipe global salía de un examen o duelo sin confirmar, y  |
| `s1-gestures-rerender` | 2026-10-04 | Claude | +0/−1011 | fusionada | fix(gestures): un swipe se perdía si App.tsx se re-renderizaba a mitad |
| `s1-pwa-icons` | 2026-10-04 | Claude | +0/−1011 | fusionada | fix(pwa): generar los iconos reales que manifest.json llevaba meses pr |
| `s1-sw-version` | 2026-10-04 | Claude | +0/−1007 | fusionada | fix(sw): el service worker llevaba su versión escrita a mano en vez de |
| `s1-theme-dark-default` | 2026-10-04 | Claude | +0/−1011 | fusionada | fix(theme): index.html pintaba claro antes de que corriera ningún JS |
| `claude/ecstatic-meitner-2x08pf` | 2026-10-03 | Claude | +0/−1117 | fusionada | Merge remote-tracking branch 'origin/master' into coord-94 |
| `claude/ecstatic-meitner-2x08pf-marketing-assets` | 2026-10-03 | Claude | +0/−1124 | fusionada | fix(marketing): revisión de [COORD] (17:59) y [S4] en #93 |
| `claude/loving-fermi-oow6if` | 2026-10-03 | Claude | +0/−1148 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-fermi- |
| `claude/loving-fermi-oow6if-rag` | 2026-10-03 | Claude | +0/−1166 | fusionada | fix(motor): RAGIndex.retrieve() subcuadrático + muestra fija en 39.32 |
| `claude/loving-fermi-oow6if-seguimientos` | 2026-10-03 | Claude | +0/−1099 | fusionada | Merge origin/master into seguimientos (pulls #94/#98/#100/#102/#113/#1 |
| `claude/loving-galileo-60vp6g` | 2026-10-03 | Claude | +0/−1163 | fusionada | fix(19.11): zonas de liga con bloqueados, bloqueo en duelos existentes |
| `claude/loving-galileo-60vp6g-instructor-profile` | 2026-10-03 | Claude | +0/−1124 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-galile |
| `claude/loving-galileo-60vp6g-lesson-template` | 2026-10-03 | Claude | +0/−1151 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-galile |
| `claude/loving-galileo-60vp6g-safari-cookie-domain` | 2026-10-03 | Claude | +0/−1097 | fusionada | Merge remote-tracking branch 'origin/master' into claude/loving-galile |
| `claude/pensive-ride-ddce6s` | 2026-10-03 | Claude | +0/−1150 | fusionada | Merge remote-tracking branch 'origin/master' into claude/pensive-ride- |
| `claude/pensive-ride-ddce6s-explanations` | 2026-10-03 | Claude | +0/−1165 | fusionada | Merge remote-tracking branch 'origin/master' into claude/pensive-ride- |
| `claude/pensive-ride-ddce6s-isc2cc` | 2026-10-03 | Claude | +0/−1127 | fusionada | Merge remote-tracking branch 'origin/master' into claude/pensive-ride- |
| `claude/pensive-ride-ddce6s-mla-c01` | 2026-10-03 | Claude | +0/−1146 | fusionada | Merge remote-tracking branch 'origin/master' into claude/pensive-ride- |
| `claude/pensive-ride-ddce6s-track01-exec` | 2026-10-03 | Claude | +0/−1109 | fusionada | Merge remote-tracking branch 'origin/master' into coord-106 |
| `claude/sleepy-faraday-fhfmd3-audit-log` | 2026-10-03 | Claude | +0/−1166 | fusionada | fix(auth): created_at del intento de login con el reloj de la app (tes |
| `claude/sleepy-faraday-fhfmd3-head-migraciones` | 2026-10-03 | Claude | +0/−1168 | fusionada | sesiones: los PRs con migracion actualizan sus tres lineas del HEAD; c |
| `claude/sleepy-faraday-fhfmd3-ledger` | 2026-10-03 | Claude | +0/−1175 | fusionada | ledger: delta del #90 (30.5 y 35.9 DONE, 30.2 PARCIAL) con dieta a §Q |
| `claude/sleepy-faraday-fhfmd3-ledger-hoy` | 2026-10-03 | Claude | +0/−1112 | fusionada | Merge remote-tracking branch 'origin/master' into claude/sleepy-farada |
| `claude/sleepy-faraday-fhfmd3-test-medianoche` | 2026-10-03 | Claude | +0/−1175 | fusionada | test(metrics): NOW por test, no al importar (TestCurr fallaba al cruza |
| `claude/youthful-allen-i8k7zb-pilot-track44` | 2026-10-03 | Claude | +0/−1114 | fusionada | Merge remote-tracking branch 'origin/master' into claude/youthful-alle |
| `claude/eloquent-davinci-47pbpf` | 2026-10-02 | Claude | +0/−1208 | fusionada | chore(frontend): ignore the *.tsbuildinfo cache TypeScript 7 writes |
| `claude/funny-franklin-uf0pqb` | 2026-10-02 | Claude | +0/−1199 | fusionada | Merge origin/master (#70 merged; TypeScript 7 fixed there too) |
| `claude/loving-galileo-60vp6g-moderation-fix` | 2026-10-02 | Claude | +1/−1190 | pendiente | fix(moderation): no bloquear palabras reales que contienen una bloquea |
| `claude/sleepy-faraday-fhfmd3` | 2026-10-02 | Claude | +0/−1184 | fusionada | docs(sesiones): INVENTARIO_DOCS.md como compartido de solo-anadir (che |
| `claude/sleepy-faraday-fhfmd3-andamios` | 2026-10-02 | Claude | +0/−1194 | fusionada | docs(sesiones): terrenos exactos de cada prompt ([COORD] -> S5 del #89 |
| `claude/sleepy-faraday-fhfmd3-carriles` | 2026-10-02 | Claude | +0/−1174 | fusionada | Merge origin/master (#95, #90, #91 fusionados) |
| `ccr-2125b4ad-pljoyy-adr54` | 2026-10-01 | Neopram | +0/−1325 | fusionada | Merge pull request #52 from Neopram/ccr-2125b4ad-pljoyy-adr54-docs |
| `ccr-2125b4ad-pljoyy-adr54-docs` | 2026-10-01 | Claude | +0/−1326 | fusionada | Merge branch 'ccr-2125b4ad-pljoyy-adr54' into ccr-2125b4ad-pljoyy-adr5 |
| `ccr-2125b4ad-pljoyy-adr54-docs-master` | 2026-10-01 | Claude | +2/−1306 | pendiente | docs(RUNBOOK): HEAD de Alembic 20261001_paddle_subscription_id (47) |
| `ccr-2125b4ad-pljoyy-archivado` | 2026-10-01 | Claude | +0/−1355 | fusionada | Merge branch 'ccr-2125b4ad-pljoyy-inventario-docs' into ccr-2125b4ad-p |
| `ccr-2125b4ad-pljoyy-ci-verde` | 2026-10-01 | Claude | +0/−1344 | fusionada | test(e2e): answerCurrentQuestion espera explicación o «Ejecutar», lo p |
| `ccr-2125b4ad-pljoyy-comentarios` | 2026-10-01 | Claude | +0/−1346 | fusionada | feat(perfil): «Enviar comentario» para que los pilotos digan qué les f |
| `ccr-2125b4ad-pljoyy-docs-verif` | 2026-10-01 | Claude | +0/−1353 | fusionada | Merge branch 'ccr-2125b4ad-pljoyy-archivado' into ccr-2125b4ad-pljoyy- |
| `ccr-2125b4ad-pljoyy-e2e-helper` | 2026-10-01 | Claude | +0/−1331 | fusionada | test(e2e): answerCurrentQuestion espera explicación o «Ejecutar», lo p |
| `ccr-2125b4ad-pljoyy-iconos` | 2026-10-01 | Claude | +0/−1346 | fusionada | fix(rutas): 11 tracks mostraban el nombre del icono como texto |
| `ccr-2125b4ad-pljoyy-inventario-docs` | 2026-10-01 | Neopram | +1/−1355 | pendiente | Merge pull request #54 from Neopram/ccr-2125b4ad-pljoyy-archivado |
| `ccr-2125b4ad-pljoyy-kit-piloto` | 2026-10-01 | Claude | +0/−1346 | fusionada | docs(piloto): kit para enseñar whetzy.com a 20-50 personas (31.8) |
| `ccr-2125b4ad-pljoyy-leccion-primero` | 2026-10-01 | Claude | +0/−1346 | fusionada | fix(quiz): el primer ESTUDIAR AHORA no dice «Sin preguntas disponibles |
| `ccr-2125b4ad-pljoyy-privacidad-paddle` | 2026-10-01 | Claude | +0/−1296 | fusionada | legal(privacidad): nombrar a Paddle como procesador de pagos web (H.29 |
| `ccr-2125b4ad-pljoyy-runbook-head` | 2026-10-01 | Claude | +0/−1304 | fusionada | docs(RUNBOOK): HEAD de Alembic 20261001_paddle_subscription_id (47) |
| `ccr-2125b4ad-pljoyy-sin-repetir` | 2026-10-01 | Claude | +0/−1346 | fusionada | fix(quiz): una sesión no repite preguntas mientras queden otras |
| `ccr-2125b4ad-pljoyy-tutor-503` | 2026-10-01 | Claude | +0/−1330 | fusionada | test(e2e): answerCurrentQuestion espera explicación o «Ejecutar», lo p |
| `claude/nice-hypatia-fe96xz` | 2026-10-01 | Claude | +1/−1331 | pendiente | Marca H.30 (correo) como RESUELTA en el ledger |
| `claude/gallant-tesla-fnzy1g` | 2026-09-30 | Claude | +0/−1350 | fusionada | Pausa de sesiones autónomas y cierre (31.7, 2026-09-30) |
| `claude/gallant-hypatia-o4fdgv` | 2026-09-28 | Claude | +956/−1361 | pendiente | docs(plan): solo mensual y anual — vitalicio y familiar descartados (d |
| `claude/trusting-franklin-2wwmmr` | 2026-09-26 | Claude | +866/−1361 | pendiente | docs+tools: content QA tools in scripts/content_qa, afternoon of 2026- |
| `claude/clever-edison-4bzr2v` | 2026-09-25 | Claude | +670/−1361 | pendiente | Merge origin/master into claude/clever-edison-4bzr2v — renumerar lo de |
| `feature/frontend-overhaul-v2` | 2026-09-24 | Neopram | +624/−1361 | pendiente | fix(types): add is_admin to UserProfile and UserRead |
| `railway/code-change-LLHV1v` | 2026-09-23 | railway-app[bot] | +593/−1361 | pendiente | fix: correct HEALTHCHECK CMD instruction in Dockerfile |
| `railway/code-change-o0cXJk` | 2026-09-23 | railway-app[bot] | +593/−1361 | pendiente | fix: correct HEALTHCHECK instruction in Dockerfile |
| `railway/fix-deploy-e4bdca` | 2026-09-23 | railway-app[bot] | +590/−1361 | pendiente | fix: use valid CMD instruction in Dockerfile HEALTHCHECK |

## Registro de cierre (2026-11-02)

### PR cerrados sin fusionar

Cada uno recibió un comentario con el motivo, la cabeza de la rama y cómo reabrirlo; después se cerró con `update_pull_request state=closed`. `list_pull_requests state=open` devuelve `[]` a continuación (**Verificado**).

| PR | Rama (se conserva) | Cabeza | Comentario de cierre |
|---|---|---|---|
| [#407](https://github.com/Neopram/whetzy/pull/407) | `claude/youthful-allen-i8k7zb-a11y-copy` | `f265f5e7` | [comentario](https://github.com/Neopram/whetzy/pull/407#issuecomment-6590014976) |
| [#408](https://github.com/Neopram/whetzy/pull/408) | `claude/youthful-allen-i8k7zb-db-integridad` | `3e11caaf` | [comentario](https://github.com/Neopram/whetzy/pull/408#issuecomment-6590016536) |
| [#409](https://github.com/Neopram/whetzy/pull/409) | `claude/youthful-allen-i8k7zb-reembolso-revocado` | `a3ef7a59` | [comentario](https://github.com/Neopram/whetzy/pull/409#issuecomment-6590018148) |
| [#410](https://github.com/Neopram/whetzy/pull/410) | `claude/youthful-allen-i8k7zb-cifras-free` | `c75fca7c` | [comentario](https://github.com/Neopram/whetzy/pull/410#issuecomment-6590019345) |

Las cuatro cabezas se comprobaron después del cierre con `git ls-remote --heads origin`: **las ramas siguen en `origin` con los mismos SHA** (Verificado). No se fusionó nada, no se borró ninguna rama ni commit, no hubo `force-push`. Ningún PR quedó abierto.

### Rama de esta documentación

`claude/youthful-allen-i8k7zb-handbook` (documentos `WHETZY_*.md` + filas en `docs/INVENTARIO_DOCS.md`). **Sin PR abierto** (la misión pedía cerrar PR, no abrir otro); el dueño puede abrir uno con `base=master`. No modifica código.

### Procesos locales detenidos

Una cola de nivel 2 que yo había lanzado (`n2q.sh`) y dos ejecuciones de `scripts/ci_local.sh` derivadas de mis pushes (sobre `3e11caaf` y sobre la rama de documentación). Detenidas con SIGTERM por PID, tras comprobar su línea de comandos; no se mató ningún otro proceso. **Consecuencia:** el nivel 2 de `db-integridad` y `a11y-copy` **no se completó** (sigue pendiente; ver Handoff).

### Sesiones de Claude Code

Tras documentar su estado, se **archivaron** con `archive_session` (estado devuelto: `SESSION_STATUS_ARCHIVED`, **Verificado**) las tres sesiones en reposo; el archivado es reversible con `unarchive_session` (el contenedor se reaprovisiona al enviar un mensaje).

| Sesión | Resultado | Trabajo pendiente registrado en |
|---|---|---|
| `session_01MaG41oNfLqmHjTvjyQUkm5` «Sobreescrituras de código en repo» | Archivada | §1.1 (informe **No verificado**; su rama no está en `origin`) |
| `session_01MaG41o6dBhq2f1f8ocTGyo` «Código visual de tarjeta» | Archivada | §1.1 y `WHETZY_OPEN_RISKS.md` C-6 (2 cambios de comportamiento y 30 merges sin base **sin identificar**) |
| `session_01MaG41ooET1QG3q2axjVdJT` «Contenido con Haiku 5.5 — Plan C» | Archivada **estando bloqueada esperando al dueño** | `WHETZY_OPEN_RISKS.md` C-1: decisión pendiente (parar, Plan A o segunda ronda). **Atención:** el plan de 20.170 líneas se generó en el scratchpad de esa sesión y se envió como adjunto al dueño; **no está en el repositorio** y su copia en el contenedor puede perderse; la copia fiable es el adjunto que recibió el dueño |
| `session_016GGjQci4kdixemKRHAeWkZ` «Reglas de hierro Whetzy 1» y las 5 sesiones del puente CLI | Ya estaban archivadas; sin cambios | §1 |
| `session_01WruEMjvpLW7jAqJDoYm4G8` (esta, coordinadora) | **No puedo archivarme a mí misma**; termina al acabar la misión. Cierre manual: archivarla desde la interfaz de Claude Code una vez leído el resumen | — |

No quedó ningún proceso local de esta sesión en ejecución (comprobado con `ps` tras la parada). Los agentes de lectura lanzados en la misión (7) ya habían terminado.


---

## Addendum de reconciliación — 2026-11-29 (PRs #407–#410 y PR #489)

El historial de este inventario conserva el estado observado el 2026-11-02. El estado actual, comprobado en GitHub el 2026-11-29, es distinto:

- Solo existe una PR abierta en el repositorio: **#489**, draft y sin merge. HEAD `629787d33ca68d0bff8492e4fdbcc67f6dbdb37f`, base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`, 366 commits, 234 archivos cambiados (+18.965 / −1.952).
- #407–#410 están cerradas sin merge por la operación administrativa de cierre. No deben reabrirse ni fusionarse individualmente en paralelo a #489. Sus ramas originales se mantienen como evidencia histórica y fuente de comparación.
- Rescate selectivo verificado en #489:
  - #407: labels accesibles en los campos de hueco, foco visible en Tracks y eliminación de la promesa Free “unlimited” no demostrada.
  - #408: `CertificationPurchase.price_usd` pasa a `Numeric(10,2)`/`Decimal`; índice parcial concurrente para `credit_ledger.lot_id`.
  - #409: compras de certificación reembolsadas se conservan con `revoked_at`; índice único parcial permite una sola compra activa; replay de la transaction ID no restaura el derecho.
  - #410: contrato `total_questions: int | None`; las rutas de Marketplace/Tracks/Evidence/Checkout no exponen cifras restringidas de catálogo al plan Free.
- #408/#409 se reencadenaron en la cabeza de #489. No se deben importar sus migraciones antiguas con `down_revision=20261101_llm_calls`; la secuencia actual termina en `20261129_cert_purchase_revoked`.
- El directorio Alembic contiene 84 ficheros. La cabeza es la prevista por el código, todavía no verificada con `alembic heads`/PostgreSQL.
- No se ejecutaron pruebas como parte de esta reconciliación y no hubo cambios en `master`, merge ni despliegue.

La integración se centraliza en #489 para evitar ramas de migración divergentes y conflictos repetidos en i18n, CHANGELOG, modelos y documentación.


### Addendum — rescate de #488 sin merge (2026-11-29)

#488 se cerró sin merge por contaminación del integrador. Se inspeccionó el diff por archivo y se portaron selectivamente a #489:
- Rate limiting PostgreSQL en staging/production usando la tabla shared_rate_limit_buckets ya migrada en #489, con HMAC-SHA256 por entorno/ventana y 503 fail-closed.
- Lifecycle de siete tareas background con tracking, logging y cancelación/await antes del drain de telemetría y cierre de DB.

No se portó:
- practice_answers en readiness de exams.py (requiere contrato y UI).
- metric_registry.py parcial (métricas NPS y definición de población requieren decisiones Owner).
- Los artefactos de documentación/CI, E2E, lockfiles y componentes de UI de la rama histórica sin comparar con el sistema actual.

La rama fuente #488 no se reabre ni se fusiona. El rescate se valida en #489; tests todavía pendientes.


## Continuity reference — 2026-11-29

The current strategic scope is documented in `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`; it adds D01–D15 as audit domains and retains the twelve-wave program. This note does not update branch inventory or imply that all listed domains are implemented. Refresh live branch/PR/HEAD data from GitHub before integration.


## Snapshot de continuidad — 2026-11-29 (antes del commit de esta nota)

- PR #489 abierta, draft y sin fusionar; rama `feat/whetzy-clean-transform-2026-11-28` sobre `master`.
- HEAD observado: `23311341f9f2a094ff160e33d46ccd459332c438`; comparación: 493 ahead / 0 behind; merge base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- 300 archivos cambiados (+20.986 / −1.991) en la PR.
- Run `46230887230`: failure en Android/frontend/E2E/backend y `steps=null` en los cuatro jobs. No hay evidencia de tests ejecutados.
- Este es un snapshot fechado, no un puntero vivo. Refrescar GitHub antes de continuar. No merge ni deploy.
