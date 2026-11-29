# Whetzy — auditoría integral de producto, competencia y brechas

**Corte:** 2026-11-29  
**Rama auditada:** `feat/whetzy-clean-transform-2026-11-28`  
**HEAD auditado:** `a0c14e8ca5b9068112fab50507bc533b274ebfe0`  
**Vehículo:** PR #489, abierta, draft, base `master`  
**Tipo:** auditoría estática de repositorio, documentos, planes y fuentes públicas. No es aceptación funcional, auditoría legal profesional ni prueba de seguridad dinámica.

## 1. Dictamen ejecutivo

Whetzy **tiene una base técnica real y bastante más amplia que un prototipo**, pero no está terminado como producto competitivo y coherente. La sensación de desigualdad tiene correlato en el backlog: la aplicación ya tiene 38 páginas, 103 componentes React, un sistema de tokens visuales, 3 widgets interactivos y pantallas de playground, proyectos, liga, duelo, cartera, tutor y administración; sin embargo, siguen abiertas tareas de fidelidad visual por pantalla, expansión de widgets, proyectos multi-paso, comunidad, grupos de estudio, voz del tutor, rutas técnicas adicionales y cierre de calidad de contenido.

No se debe confundir:
- que exista una página con que el flujo esté completo;
- que exista un motor de ejecución con que haya un IDE educativo competitivo;
- que haya preguntas y lecciones con que exista un curso profundo y pedagógicamente completo;
- que haya políticas legales publicadas con que el producto esté legalmente blindado;
- que haya tests escritos con que el código haya sido probado.

**No certifico aquí un nuevo porcentaje global.** El 68 % comunicado anteriormente era una estimación de orientación, no una métrica reproducible. El ledger, los planes históricos y los documentos de auditoría no están completamente reconciliados en el HEAD actual. Un porcentaje serio requiere una matriz ponderada por capacidad, con cada requisito vinculado a código, criterio de aceptación y evidencia.

## 2. Estado Git y tamaño del producto inspeccionado

GitHub confirma:
- PR #489: abierta, draft, no fusionada.
- HEAD: `a0c14e8ca5b9068112fab50507bc533b274ebfe0`.
- Base: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- 224 commits delante, 0 detrás.
- Diff de PR: 181 archivos, +14.160 / −1.474.
- Árbol recursivo: 5.432 entradas, sin truncamiento.

Inventario del árbol de la rama:
| Área | Archivos/entradas observadas |
|---|---:|
| `frontend/` | 1.483 |
| `backend/` | 588 |
| `content/` | 1.573 |
| `docs/` | 1.007 |
| `scripts/` | 519 |
| Páginas React TSX | 38 |
| Componentes React TSX | 103 |
| Widgets interactivos | 3 |
| Tests backend Python | 265 |
| Tests frontend | 293 |
| Specs E2E Playwright | 67 |
| Módulos de endpoints API | 37 |
| Scripts Python | 95 |
| Lecciones JSON | 963 |
| Archivos JSON bajo `content/questions/` | 431 |
| Glosarios | 35 |
| Fuentes indexadas | 116 (43 `reusar`, 73 `cita`) |

Estos recuentos describen estructura, no calidad ni ejecución. El número de preguntas exacto debe salir de los auditores de catálogo sobre este SHA; el valor 14.141 que aparece en el ledger es un snapshot que no se ha recalculado aquí.

## 3. Hallazgos principales

### P0 — Bloqueos de confianza y lanzamiento

1. **CI remoto sin ejecución real.** El run más reciente observado para el HEAD `a0c14e8` es `46215988311`: los cuatro jobs (backend, frontend, E2E y Android) terminan en failure con `runner_id=0`, `steps=[]` y sin comandos ejecutados. No es un fallo funcional del código ni un PASS. No se repiten retries idénticos. Causa exacta no determinada.
2. **Sandbox de código: aislamiento por demostrar.** El playground usa Monaco y ejecuta Python con Pyodide Worker, SQL con sql.js Worker y JavaScript con Blob Worker y `new Function`. Hay límites de tiempo y restricciones de importación Python, pero un Worker del mismo origen no equivale por sí solo a un entorno sin red ni credenciales. Debe revisarse si código de alumno puede invocar `fetch`, `importScripts`, `WebSocket` o APIs expuestas por Pyodide/JS y alcanzar endpoints del mismo origen. No afirmo explotación confirmada: es un riesgo de aislamiento que exige threat model, CSP restrictiva y pruebas adversarias. La meta es ejecutar código sin acceso a cookies, tokens, API privada ni red interna.
3. **Cobro y rails de pago no son una única historia.** El plan y la política declaran Paddle como rail web; el código conserva rutas/servicios Stripe y RevenueCat. El endpoint heredado `POST /billing/checkout` sigue llamando a Stripe, mientras existe configuración pública de Paddle. `PADDLE_ENVIRONMENT` tiene default `sandbox`; los IDs y tokens pueden depender de configuración externa. El checkout real, sus importes, cancelaciones, reembolsos, idempotencia y estado productivo deben validarse como un único flujo. No afirmar que se puede cobrar hasta verificarlo con el dueño y Paddle.
4. **Protección legal no cerrada.** La carpeta legal se declara expresamente como investigación/borradores y el H.20 fue aplazado. La política publicada enumera Railway, Cloudflare, Groq, Resend, Sentry y Paddle, pero el código implementa OAuth Google/GitHub y la lista de procesadores no los identifica expresamente. La explicación de transferencias fuera del EEE es genérica; falta una matriz viva de datos, finalidad, base jurídica, destinatario, país, retención, DPA y mecanismo de transferencia.
5. **Contenido track30 sigue NO_GO.** El gate `content/release_gates.json` exige segunda revisión independiente de originalidad/similitud, factualidad, claves y pedagogía de 32 lecciones y 420 preguntas. Cambiar fuentes no prueba originalidad ni corrección. No promocionar el track hasta sign-offs.

### P1 — Producto y experiencia

6. **La renovación visual no está terminada pantalla por pantalla.** Existe `design-tokens.css` con tokens `--le-*` y un sistema visual v3, pero el ledger mantiene 53.11 (Playground, Editor SQL y Proyecto), 53.9 (Liga/Duelo/Perfil público), 53.10 (Yo/Stats/Cartera/Ajustes/Tutor) y 53.12 (Legal/Status/Marketplace/Instructor/Admin) en TODO. 53.18 sigue DOING. La serie 46 figura como 20/20 DONE, pero eso no cierra la oleada posterior de fidelidad de pantallas de la serie 53. Esta diferencia explica por qué una pantalla puede parecer cuidada y otra todavía básica.
7. **La experiencia de programación es un playground, no un IDE/laboratorio completo.** Monaco, Python/SQL/JS y un historial local son reales. Pero la pantalla revisada ofrece un editor de archivo único, botón Ejecutar, salida y restauración de historial; no se observa en ese flujo un proyecto multiarchivo, explorador de archivos, terminal de proyecto, test runner visible, depurador paso a paso, breakpoints, visualización de memoria/AST ni portafolio integrado. Los proyectos existen como pantalla aparte, pero el ledger 37.11 sigue BLOCKED y 43.6 está PARCIAL. No describir el playground como entorno de desarrollo completo.
8. **La interactividad curricular es demasiado estrecha para la ambición del producto.** Solo hay tres widgets registrados: búsqueda binaria, CIDR y JOIN SQL. La serie 40.3 (biblioteca de 15 widgets), 40.4 (sincronización widget↔código) y 40.5–40.6 (tutor que señala y tutor por voz) están TODO. Es una base prometedora, no una biblioteca de laboratorios.
9. **Gamificación existente, pero todavía no es un sistema de progresión profundo.** Hay racha, misiones, XP, hitos, congelación de racha, liga, duelos, cartera/tienda y recompensas. Aun así, 24.6 se registra PARCIAL; 40.7 (comunidad contextual) y 40.8 (grupos de estudio/revisión entre pares) están TODO. La oportunidad no es añadir puntos por añadirlos: faltan temporadas, retos por skill, misiones de proyecto, objetivos cooperativos, narrativa de ruta, recompensas ligadas a dominio real y un sistema social moderado. No deben premiarse respuestas rápidas o volumen bruto de intentos por encima del aprendizaje demostrado.
10. **Profundidad del contenido.** Hay 963 archivos de lección para 963 skills en el snapshot estructural; eso es una cobertura de unidades breves, no 963 cursos completos. La unidad de contenido prevista en ADR-54/37 es 32 skills, 10 preguntas y 1 lección por skill. Persisten 37.6 PARCIAL (tracks a forma uniforme), 37.7 TODO (tracks 24/25), 37.8 TODO (tracks nuevos por demanda), 37.11 BLOCKED (proyectos multi-paso), 37.24 PARCIAL (reserva de simulacro) y 37.15 PARCIAL (fuentes sin indexar). El ledger informa 219/1.040 preguntas reservadas en un corte anterior; hay que recalcular la cifra en HEAD antes de usarla como valor actual. La calidad también exige casos prácticos, debugging, laboratorios, proyectos, explicaciones alternativas, evaluaciones acumulativas y revisión editorial humana.
11. **Bilingüismo estructural no es paridad pedagógica.** La presencia de ES/EN en campos no demuestra que la terminología, dificultad, ejemplos, referencias, distractores y explicaciones tengan calidad equivalente. Se necesita evaluación editorial paralela por idioma y prueba de comprensión, no solo igualdad de claves i18n.

### P2 — Negocio y crecimiento

12. **Free y certificaciones: flags distintos con impacto real.** `FREE_DAILY_QUOTA_ENABLED=False` y `CERTIFICATION_PAYWALL=False` por defecto, de modo que los topes diarios Free y el paywall de certificación no se aplican por configuración por defecto (los valores de Railway no se leyeron). Pero `MOCK_EXAM_RESERVED_POOL_ENABLED=False`: el simulacro normal sigue pudiendo usar el banco de práctica, mientras el examen certificador queda no disponible para usuarios normales porque `certification._certification_available()` depende de ese flag; la pantalla deshabilita su CTA. Esto no es equivalente a tener un banco de simulacros reservado y un examen certificador listo. El criterio del producto debe mantenerse: Free conserva el motor y los exámenes finales; no activar un paywall ni cupos diarios por defecto. Completar y validar el banco reservado antes de habilitar el examen certificador.
13. **La lógica comercial tiene fuentes de verdad repetidas.** Precios aparecen en `core/prices.py`, `config.py` y `frontend/src/lib/plans.ts`; los tests intentan mantenerlos alineados. Además, el nombre interno `pro` significa Pro Max y `plus` significa Pro. Requiere un contrato de planes/entitlements versionado y una tabla única que gobierne UI, API, checkout y webhooks.
14. **Marketplace y B2B no están maduros.** El plan Creador y el rail de instructores existen parcialmente, pero el código conserva gates apagados; proyectos multi-paso están bloqueados; el panel B2B tiene dependencias humanas/legales y no debe anunciarse como feature disponible.
15. **Distribución y tiendas siguen siendo una línea aparte.** El árbol contiene configuración de Capacitor/Codemagic, pero el lanzamiento iOS/Android depende de cuentas, certificados, builds firmados, revisión de tiendas, IAP y pruebas en dispositivos. No se cuenta como funcionalidad comercial lista.

### P3 — Higiene y deuda técnica

16. **La auditoría de código muerto/duplicación es antigua.** `WHETZY_DUPLICATION_AND_DEAD_CODE.md`, `WHETZY_SECURITY_AUDIT.md`, `WHETZY_OPEN_RISKS.md`, `WHETZY_SCORECARD.md` y `WHETZY_BUSINESS_LOGIC.md` se generaron sobre `7b145b8f` (2026-11-02); el informe maestro se ancló a otro SHA de 2026-11-06. No se deben tratar como diagnóstico vigente sin revalidar cada hallazgo.
17. **Hay contradicción entre documentos históricos y código actual.** Ejemplo: la revisión legal del 2026-10-04 documenta una frase MIT en los Términos que contradecía el `LICENSE`; en el HEAD auditado, las claves ES/EN ya declaran el código propietario. El hallazgo histórico está resuelto en la rama, pero la revisión y otros documentos todavía contienen texto antiguo. También hay documentos de competencia, experiencia y contenido fechados en septiembre/octubre con estados que no reflejan los cambios de noviembre.
18. **El ledger mezcla snapshots históricos y estados activos.** `AUTONOMOUS_STATE.md` tiene 58.875 bytes (cerca del límite de 61.440) y contiene números de catálogo de cortes previos, filas antiguas con premisas fiscales sustituidas y estados que deben reconciliarse con el HEAD. La serie 55 tiene 0/17 DONE en el snapshot de plan, aunque hay código y PRs posteriores; no es correcto inferir que todo esté al 0 % ni marcarlo todo DONE. Hay que mantener el ledger compacto y registrar el detalle fechado fuera de él.

## 4. Competencia: mapa actual

La comparación se hizo con páginas públicas y documentación oficial disponible al 2026-11-29. Las características cambian; los precios de terceros no se copian aquí porque varían por país, moneda y promoción.

| Competidor | Tipo | Qué hace bien | Brecha que revela para Whetzy |
|---|---|---|---|
| Codecademy | Directo: rutas de programación/carrera | Rutas curadas con lecciones, quizzes, proyectos y milestones; asistencia IA y certificados en rutas | Whetzy necesita más proyectos guiados, rutas de rol y continuidad de proyecto, no solo preguntas |
| DataCamp | Directo: datos, IA, SQL | Ejercicios de código en navegador, proyectos de principio a fin, competencias, assessment y portfolio | Whetzy debe convertir práctica en artefactos demostrables y portfolio |
| Boot.dev | Directo: backend y entrevistas | Retos de escribir código, arreglar bugs y entrevistas; personalización, repetición espaciada, XP, rachas y quests | Es el benchmark más cercano para elevar Playground a retos de ingeniería y gamificación útil |
| LeetCode | Directo adyacente: entrevistas técnicas | Problemas curados, planes de estudio, concursos y rating | Whetzy puede integrar preparación de entrevistas sin convertirse en un clon de puzzles |
| Exercism | Directo adyacente: práctica de lenguajes | Tracks para muchos lenguajes, práctica y mentoría gratuita | Oportunidad de mentoría, revisión de soluciones y calidad de ejercicios |
| Brilliant | Indirecto fuerte: aprendizaje visual STEM/coding | Conceptos interactivos, simulaciones, práctica personalizada y tutor paso a paso | Whetzy debe ampliar widgets visuales conectados a código y feedback explicativo |
| Duolingo | Indirecto: retención/gamificación | Rachas, ligas, quests individuales y de amigos, recompensas | Whetzy necesita loops sociales y objetivos cooperativos, siempre vinculados a dominio |
| Khan Academy | Indirecto: mastery learning | Dashboard con dominio de skills, misiones, gems, achievements e historial | Reforzar el mapa de dominio, metas y claridad del siguiente paso |
| CodeCombat | Indirecto: aprendizaje basado en juego | Enseña código real mediante niveles/aventura y retos competitivos | Whetzy puede hacer laboratorios y simulaciones técnicas con propósito, no solo badges |

### Posicionamiento recomendado

No competir por ser «otro Duolingo de programación» ni por ser «otro IDE online». La cuña defendible es:

**Escuela bilingüe de tecnología y preparación de certificaciones, con dominio medido por skill, práctica real y evidencia de readiness.**

La ventaja potencial es la combinación de ES/EN, BKT + FSRS + Elo, relación skill↔exam guide y simulacros. Pero la superioridad aún no está demostrada con cohortes ni comparación ejecutable. La serie 40.13 debe medirlo antes de publicar claims.

## 5. Prioridades de producto recomendadas

### Oleada A — Reconciliación y confianza
- Rehacer matriz única de requisitos: ledger + ADR + plan + código + UI + datos + criterio de aceptación.
- Revalidar precios, planes, entitlements, checkout, webhooks, cancelación, reembolso, idempotencia y estados de proveedor.
- Auditar sandbox Python/JS/SQL, CSP, origen, red, cookies, secretos y límites de ejecución.
- Revalidar todos los hallazgos de seguridad del informe 2026-11-02 contra el HEAD actual.

### Oleada B — Consistencia visual
- Cerrar 53.13–53.18 con prioridad a 53.11 y pantallas de alta frecuencia.
- Establecer una matriz de estados por pantalla: loading, empty, error, success, disabled, offline, mobile, desktop, light/dark, ES/EN.
- Regresión visual comparable, axe y rendimiento por pantalla; no aceptar un rediseño solo por tokens compartidos.
- Consolidar navegación, densidad, jerarquía, tipografía, gráficos y microinteracciones.

### Oleada C — Laboratorio de código y proyectos
- Playground como espacio de trabajo: proyectos multiarchivo, árbol de archivos, datasets, test runner, debugging guiado, historial/versiones y exportación.
- Ejecución aislada sin credenciales ni red por defecto; cada runtime con límites CPU/memoria/tiempo y limpieza garantizada.
- Proyectos por skill/track, rúbrica, tests reproducibles, hitos, portfolio y evidencia de dominio.
- Extender Python/SQL/JS con pandas, TypeScript y Java solo tras verificar licencias, peso y seguridad.

### Oleada D — Aprendizaje y gamificación
- Ampliar widgets de red, cloud, seguridad, SQL, algoritmos y arquitectura; cada interacción debe alimentar la skill y su evidencia.
- Retos diarios/semanales, temporadas y equipos; recompensas por calidad y progreso, no por spam de respuestas.
- Comunidad contextual y revisión por pares solo con moderación, reportes, bloqueo y política aprobada.
- Profundizar lecciones y proyectos: conceptos, ejemplos, errores típicos, práctica guiada, casos reales y evaluación acumulativa.

### Oleada E — Legal, contenido y negocio
- Inventario de procedencia por pregunta/lección/imagen/código/dataset; licencia, autoría, permiso, atribución, versión y hash.
- Revisión legal profesional de términos, privacidad, desistimiento, reembolsos, DSA, AI Act, EAA, marca, derechos de contenido y operación fiscal.
- Matriz de proveedores y transferencias internacionales; DPA/garantías/retención; flujos de derechos del interesado.
- Planes y entitlements con contrato único, límites y precios explícitos; checkout y rails sin rutas residuales ambiguas.
- Separar feature implementada, feature apagada por flag, feature experimental y feature comercializable.

### Oleada F — Limpieza de código
- Repetir análisis estático/dinámico de código muerto, imports, dependencias, endpoints huérfanos, tablas y migraciones.
- Buscar duplicación semántica de servicios, cálculos, modelos, DTOs y reglas de negocio.
- Unificar logs/auditoría/errores y eliminar contradicciones de comentarios/docstrings.
- No borrar módulos solo por ausencia de imports estáticos: revisar jobs, scripts, entry points, reflection, migraciones y despliegue.

## 6. Matriz de brechas: referencia al backlog existente

| Área | Filas existentes que deben cerrar/reconciliarse |
|---|---|
| Competencia y landing | 24.0–24.2, 40.13, 35 |
| Visual y experiencia | 24.1–24.6, 53.3–53.18 |
| Gamificación/social | 24.6, 40.7–40.8, 53.9–53.10 |
| Contenido/catálogo | 37.1, 37.4, 37.6–37.11, 37.15, 37.17, 37.21, 37.23–37.24 |
| IDE y laboratorios | 37.11, 40.2–40.4, 40.10–40.12, 43.6, 53.11 |
| Tutor IA | 40.5–40.6, 54.1, 55.9 |
| Legal/IP | 21.5–21.6, H.20, H.29, H.54–H.56 |
| Seguridad/operación | 22.x, H.12, H.13, H.66, 55.1–55.8 |
| Negocio/medición | 38.x, 40.9, 54.x, 55.3–55.10 |
| Arquitectura/deuda | 41.x, 42.x, 55.1–55.17 |

**Brechas nuevas que requieren fila explícita o incorporación aprobada al backlog:** aislamiento real del runtime de código; IDE multiarchivo y test runner; inventario de derechos por artefacto de contenido; matriz de paridad pedagógica ES/EN; contrato canónico de planes/entitlements; auditoría de accesibilidad y visual por pantalla. No se deben marcar DONE por estar mencionadas en este informe.

## 7. Legal y cumplimiento — conclusiones limitadas

- **GDPR:** aplica a proveedores establecidos en la UE y también a proveedores fuera de la UE que ofrecen servicios a personas en la UE o monitorizan su comportamiento. Principios clave: transparencia, limitación de finalidad, minimización, limitación de conservación, seguridad y responsabilidad demostrable. La política y los controles deben corresponder al procesamiento real.
- **AI Act:** no todo tutor educativo es automáticamente high-risk por el mero hecho de usar IA. El Anexo III incluye usos educativos para evaluar resultados de aprendizaje o influir en el nivel/formación recibida; el artículo 6(3) contempla una excepción condicionada y exige documentar la evaluación. Debe analizarse el uso previsto real del tutor y del motor adaptativo, no asumir «riesgo medio» ni «alto» por intuición.
- **DSA:** si perfiles, nombres o contenido aportado por usuarios se almacenan y difunden a otros, debe analizarse si Whetzy presta un servicio de alojamiento/plataforma y qué obligaciones de contacto, términos y notice-and-action le corresponden. No asumir exención general por tamaño sin analizar el servicio concreto.
- **EAA:** el ámbito incluye servicios de comercio electrónico. Debe determinarse con asesoría si aplica una exención de microempresa al servicio de Whetzy; no asumir que por ser un producto pequeño queda automáticamente exento. Mantener accesibilidad como requisito de calidad incluso si una exención resultara aplicable.
- **Copyright/licencias:** el índice de fuentes tiene 116 registros (43 reusar, 73 cita). La clasificación de una fuente no sustituye la trazabilidad de cada artefacto. El gate de track30 es NO_GO y la revisión completa de los demás tracks no se ha acreditado en este corte.
- **Marca/certificaciones:** las marcas de terceros, nombres de exámenes, logos, claims de afiliación y cualquier promesa de certificación deben revisarse separadamente. Whetzy no debe insinuar aval de AWS, Microsoft, CompTIA, ISC2 o Python Institute sin autorización.

Este apartado es una guía de trabajo, no una opinión legal. La revisión final corresponde a abogado y asesor fiscal de las jurisdicciones donde opere Whetzy.

## 8. Fuentes públicas de competencia y regulación

- Codecademy — rutas, hitos, lecciones, quizzes y proyectos: https://help.codecademy.com/hc/en-us/articles/220453248-Picking-Your-Learning-Path
- Codecademy — Skill Paths y Career Paths: https://help.codecademy.com/hc/en-us/articles/360022742113-What-is-a-Skill-Path y https://help.codecademy.com/hc/en-us/articles/360022552694-What-is-a-Career-Path
- DataCamp — pricing/features, evaluaciones, proyectos, competiciones y portfolio: https://www.datacamp.com/pricing?variant=individual y https://www.datacamp.com/projects
- Boot.dev — retos, debugging, entrevistas, repetición espaciada, XP, rachas y quests: https://www.boot.dev/practice
- Brilliant — coding interactivo y tutor Koji: https://brilliant.org/topics/coding/ y https://brilliant.org/faq/
- Duolingo — rachas, ligas y Friends Quests: https://blog.duolingo.com/duolingo-101-how-to-learn-a-language-on-duolingo/ y https://blog.duolingo.com/duolingo-leagues-leaderboards/ y https://blog.duolingo.com/friends-social-features/
- Khan Academy — mastery, misiones, Gems, achievements y streaks: https://support.khanacademy.org/hc/en-us/articles/46935588089997-How-do-I-use-the-student-dashboard-in-Khan-Academy
- CodeCombat — código real en niveles de aventura: https://codecombat.com/preview
- Exercism — tracks y mentoría: https://exercism.org/tracks
- LeetCode — problemas curados y concursos: https://support.leetcode.com/hc/en-us/articles/360012067053-LeetCode-QuickStart-Guide
- Comisión Europea — principios GDPR: https://commission.europa.eu/law/law-topic/data-protection/information-and-business-organisations/principles-gdpr_en
- Comisión Europea — obligaciones y privacy by design: https://commission.europa.eu/law/law-topic/data-protection/information-and-business-organisations/obligations_en
- AI Act — Reglamento (UE) 2024/1689 y Anexo III: https://eur-lex.europa.eu/eli/reg/2024/1689 y https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3
- Directiva de contenidos/servicios digitales (UE) 2019/770: https://eur-lex.europa.eu/eli/dir/2019/770/oj
- Comisión Europea — European Accessibility Act: https://commission.europa.eu/strategy-and-policy/policies/justice-and-fundamental-rights/disability/european-accessibility-act-eaa_en
- Comisión Europea — copyright UE: https://digital-strategy.ec.europa.eu/en/policies/copyright-legislation

## 9. Qué NO se ha hecho en este corte

- No se ejecutaron tests locales ni suites de CI.
- No se ejecutó una auditoría dinámica de seguridad ni un pentest.
- No se inspeccionó el render visual de todas las pantallas en navegador real; la evaluación visual final necesita capturas comparables.
- No se leyó configuración privada de Railway, Cloudflare, Paddle, Groq, Apple o Google.
- No se confirmó constitución de entidad, situación fiscal, DPA firmados ni asesoramiento legal.
- No se modificó master, no se fusionó, no se desplegó y no se modificó WI.

**Siguiente criterio:** convertir esta lista en matriz de aceptación verificable y cerrar primero los riesgos P0; después completar visual, contenido, IDE y gamificación. Solo entonces recalcular el porcentaje global y ejecutar la fase final de pruebas y release.
