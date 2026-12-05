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

1. **CI remoto sin ejecución real.** El último run confirmado del HEAD previo `d2d36a8` sigue siendo el run del corte anterior; no se ha ejecutado un workflow con runner real. En los últimos runs observados los cuatro jobs terminan con `runner_id=0`, `steps=[]`, sin checkout ni comandos. No es un fallo funcional del código ni un PASS. No repetir retries idénticos; reconsultar el SHA exacto tras cada commit.
2. **Sandbox de código: aislamiento mejorado, todavía no verificado en navegador.** El playground usa Monaco, Pyodide Worker, sql.js Worker y un Worker JS dedicado (`/js-worker.js`). El JS tiene CSP de respuesta `connect-src 'none'`, sin importScripts ni workers hijos, y devuelve resultados por `MessagePort`; SQL/Pyodide limitan scripts/conexiones a recursos same-origin necesarios para los runtimes y bloquean workers hijos. La CSP de Worker es defensa en profundidad, no una VM ni un aislamiento fuerte; Python conserva restricciones de importación que no deben presentarse como una frontera completa. Hay timeout/terminación en los runtimes. La prueba E2E adversarial (red, importación, child worker y spoof de `self.postMessage`) está escrita, no ejecutada. El riesgo restante es probarlo con navegador real y confirmar cabeceras en producción/preview; no afirmar «sin red» para SQL/Pyodide, que necesitan cargar assets same-origin.
3. **Rails de pago: fuente de verdad y configuración.** Paddle es el rail web declarado; el código heredado Stripe permanece desactivado por defecto (`STRIPE_LEGACY_BILLING_ENABLED=false`) y solo debe reactivarse con decisión expresa del Owner, actualización legal y validación sandbox. RevenueCat permanece inactivo hasta publicar compras en las tiendas. La configuración productiva no se ha leído ni probado; no afirmar que existe cobro real operativo.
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


---

## 10. Segunda auditoría profunda: alcance y método

**Corte ampliado:** rama `feat/whetzy-clean-transform-2026-11-28`, HEAD leído al iniciar esta segunda pasada `623fd83c44f26919ad7a9edbd9ab2dbc3968cfe6` (2026-11-29).

Esta pasada no se limita a enumerar las páginas. Se revisó el código de las 38 entradas de página, sus estilos cuando existen, los componentes clave, sus dependencias de API y una muestra de servicios/backend, contenido, scripts y documentación. Se siguieron los flujos principales: descubrimiento → onboarding → lección → práctica/quiz → progreso/readiness → examen → proyecto → informe público → pagos/perfil → administración.

**Límite de evidencia:** se ha leído cada archivo de página y se inspeccionaron dependencias representativas y críticas; no se ha hecho todavía una lectura línea por línea de todos los más de 5.000 blobs del repo. Tampoco se ha podido renderizar la rama completa en un navegador real ni ejecutar las suites porque GitHub Actions no asigna runner. Por ello, las conclusiones de interfaz se distinguen de las que requieren capturas, y los riesgos dinámicos no se presentan como exploits confirmados.

Etiquetas usadas:
- **Confirmado por código/datos:** se observa directamente en un archivo o dato del repo.
- **Riesgo por validar:** el diseño abre una posibilidad o falta una evidencia; necesita prueba específica.
- **Mejora de producto:** propuesta desde el recorrido de un alumno, no un defecto demostrado.
- **Bloqueo humano/externo:** necesita decisión, proveedor, abogado, tienda o acceso del propietario.

## 11. Recorrido como alumno: dónde me atascaría y qué cambiaría

### 11.1 Antes de registrarme

Como usuario nuevo necesito responder rápidamente: ¿qué puedo aprender?, ¿para quién es?, ¿cuánto tiempo exige?, ¿qué voy a poder hacer al final?, ¿qué evidencia recibiré?, ¿qué incluye Free?, ¿qué diferencia una ruta de una certificación?, ¿cómo se compara con el examen oficial?

La landing tiene una base ES/EN, listado de áreas, certificaciones, planes y FAQ; evita testimonios falsos, lo cual es correcto mientras no existan usuarios verificados. Pero no demuestra todavía la experiencia real del producto: faltan demostraciones cortas y navegables de una lección, una corrección con tutor, un reto de código y un informe de readiness. Una persona puede ver muchas promesas sin entender el método de enseñanza.

**Cambios propuestos**
1. Demo pública guiada de 3–5 minutos, sin crear cuenta, con una skill real y contenido editorial revisado.
2. Una página por certificación con guía oficial, objetivos cubiertos, habilidades, cantidad de práctica, muestra de lección, tipos de ejercicio, estructura del simulacro y qué significa (y qué no significa) readiness.
3. Mostrar explícitamente «qué incluye Free» y «qué aporta Pro/Pro Max», con los límites de IA visibles, sin limitar el motor de aprendizaje ni degradar artificialmente el contenido gratuito.
4. Sustituir cualquier claim genérico por datos con fecha, definición, denominador y fuente. No publicar ratings, reviews, empleabilidad, mejora media ni pass rate sin cohortes y evidencia.
5. Presentar los proyectos como entregables demostrables, pero distinguir claramente los pasos ejecutados en cliente de los que valida el servidor.

### 11.2 Al elegir una ruta

El catálogo es funcional: tracks se cargan desde API, se filtran por área y certificación, se puede buscar en ES/EN y cada ruta lleva a su currículo, mapa de progreso y glosario. El catálogo también muestra cantidad de preguntas y formato de examen cuando aplica.

Como alumno, eso todavía me dice más sobre el volumen de preguntas que sobre lo que aprenderé. No veo de forma suficientemente prominente el tiempo real de dedicación, nivel de entrada, prerequisitos, proyectos, conocimientos concretos que podré demostrar, calidad/profundidad de lecciones ni fecha/versión de referencia de la ruta.

**Cambios propuestos**
- En cada ficha: «Aprenderás a…», prerequisitos, resultados observables, herramientas/lenguajes, lecciones, prácticas, laboratorios, proyectos y evaluación.
- Cambiar el peso visual del contador de preguntas por la profundidad y variedad de actividades.
- Diferenciar preguntas de recuerdo, aplicación, diagnóstico, debugging y ejecución real.
- Añadir muestra de 1 lección y 1 reto antes de iniciar.
- Mostrar si una ruta está completa, en desarrollo, con contenido en revisión editorial o con certificación/simulacro no disponible.
- El botón de comenzar debería explicar si arranca un diagnóstico, una lección, práctica o repaso.

### 11.3 Al aprender una skill

La pantalla `LessonScreen.tsx` transforma el cuerpo de la lección en pasos de texto de unos 420 caracteres y añade una tarjeta para el ejemplo de código. Tiene progreso por pasos, fuente, botón de copiar, posibilidad de abrir el ejemplo en Playground y CTA a practicar.

El problema didáctico es que dividir un texto en tarjetas no lo convierte en una secuencia pedagógica. En la lección real muestreada de track30 (`les300601.json`), la duración declarada es **25 minutos**; la explicación tiene tres párrafos, después un ejemplo de texto/datos y una salida esperada. No se observa en ese recorrido una comprobación conceptual entre párrafos, una tarea guiada que el alumno deba resolver ni un cierre que recupere el objetivo aprendido. El ejemplo se puede abrir en Playground, pero es una acción aparte.

En esa misma muestra, la pregunta inicial de `mod3006.json` pide recordar los tres componentes de Lean Startup. Tiene opciones bilingües y explicación, pero evalúa recuerdo factual más que capacidad de aplicar el método a una situación nueva. Es una muestra, no una calificación de todas las 420 preguntas.

**Cambios propuestos por lección**
1. Objetivo de aprendizaje en lenguaje claro y criterio observable de éxito.
2. «Por qué importa» y contexto profesional.
3. Concepto/mental model explicado con analogía o diagrama.
4. Ejemplo resuelto paso a paso, con razonamiento y no solo código final.
5. Errores frecuentes y cómo diagnosticarlos.
6. Microactividad de recuperación/aplicación.
7. Laboratorio guiado o simulación.
8. Pregunta de transferencia a un caso diferente.
9. Resumen recuperable y enlace a prerequisitos/próxima skill.
10. Fuentes concretas, fecha de última revisión, versión y autor/revisor editorial.

No todas las skills necesitan la misma longitud. Una definición básica puede ser una microlección breve; una skill compleja (IAM, redes, SQL joins, threat modeling, deployment, modelos de ML) necesita una lección profunda y práctica. El motor debe decidir qué explicación suplementaria mostrar según errores, incertidumbre y prerequisitos; no reducirlo todo a una unidad de 200 palabras.

### 11.4 Al practicar

La página Practicar ofrece práctica adaptativa, repaso vencido, simulacro y duelo. Es una buena selección inicial, pero el alumno no puede entender siempre de antemano qué tipos de retos va a resolver ni cuál es el beneficio esperado. El modo adaptativo inicia una sesión de diez preguntas; no ofrece un selector visible de objetivo, duración o modalidad (p. ej. explicar, resolver, depurar, aplicar).

**Cambios propuestos**
- Antes de empezar, mostrar el objetivo de la sesión, skill/área, número estimado de tareas, por qué se eligió y qué criterio de cierre se usará.
- Permitir «tengo 5, 10 o 20 minutos» sin alterar el nivel de rigor.
- Alternar recuperación, caso aplicado, debugging, ejecución, selección razonada, explicación libre y revisión espaciada.
- Después de un error, no limitarse a mostrar la explicación: ofrecer una pista progresiva, ejemplo alternativo, microlección y un nuevo caso equivalente.
- Después de una respuesta acertada, usar preguntas de transferencia para comprobar si se entendió el concepto y no solo se memorizó la respuesta.
- Hacer visible cuándo una pregunta se repite y por qué (FSRS), diferenciando revisión deliberada de contenido nuevo.

### 11.5 Al evaluar readiness o rendir un examen

La pantalla Readiness tiene una virtud importante: presenta evidencia observada, respuestas y aciertos; usa bandas y evita convertir una estimación del motor en una probabilidad falsa de aprobar. Placement también muestra fiabilidad baja cuando el estimador tiene poca evidencia. El examen final muestra nota bruta, corte y resultados por skill.

Pero el simulacro de certificación tiene una dependencia clave: `MOCK_EXAM_RESERVED_POOL_ENABLED=False` por defecto. Con ese flag apagado, `mock_exam.py` puede usar preguntas de práctica; el examen certificador normal depende de ese pool reservado y no queda disponible para usuarios normales. Un simulacro que reutiliza preguntas ya vistas puede medir familiaridad/memoria además de conocimiento. Debe decirlo con claridad y no presentarse como rehearsal equivalente al examen oficial hasta tener banco reservado suficiente.

**Cambios propuestos**
- Mostrar cobertura del blueprint oficial, qué dominios están evaluados y cuáles aún no tienen evidencia.
- Mostrar cuántas preguntas ya se practicaron antes y cuántas son nuevas/reservadas.
- Indicar incertidumbre por dominio y tamaño de muestra; no ocultar muestras pequeñas detrás de porcentajes.
- Proporcionar una explicación de cada dominio: por qué está débil, qué skill lo explica y qué plan concreto lo mejorará.
- Congelar el blueprint/versión, el banco y la metodología de cada intento para reproducibilidad.
- Separar con claridad simulacro de práctica, examen final del track y examen certificador de Whetzy.
- No afirmar que Whetzy entrega una certificación oficial del proveedor; el certificado de Whetzy tiene que explicar exactamente qué evalúa y qué no acredita.

## 12. Auditoría pantalla por pantalla — 38 entradas

La columna «hallazgo» refleja código o comportamiento visible en la implementación inspeccionada. «Siguiente mejora» es el criterio de producto recomendado. Las comprobaciones de aspecto final, accesibilidad y estados deben terminar con capturas en 390 px y escritorio, ES/EN, oscuro/claro, además de teclado/lector de pantalla.

| Pantalla / archivo principal | Qué veo como usuario / hallazgo | Qué mejoraría / prioridad |
|---|---|---|
| **Admin** — `frontend/src/pages/AdminScreen.tsx`, `components/command/CommandCenter.tsx`, `components/command/registry.ts` | La página es una puerta a un escritorio administrativo tipo Command Center, con dock, launcher, ventanas, deep links, paleta Ctrl/⌘K y control de 2FA. Es una experiencia distinta a la aplicación del alumno. La serie 55 todavía registra deuda en auditoría de acciones admin: resultado y request_id (55.2). | Separar navegación por rol y tareas frecuentes; evitar convertir cada pantalla en ventana si añade fricción; mostrar última actualización, propietario, permisos y fuente de cada cifra. Cerrar action log completo y pruebas de autorización por endpoint. |
| **Auth** — `pages/AuthScreen.tsx`, auth endpoints, `services/api.ts` | Email y login social están presentes; la interfaz ofrece Google, GitHub y Apple según claves i18n. La política de privacidad no identifica claramente esos proveedores en el listado actual. | Reescribir onboarding de cuenta para explicar por qué se pide cada dato, permitir recuperación/resend claro, identificar el proveedor de login y cerrar paridad entre el consentimiento de marketing y su estado persistido. Validar Sign in with Apple y reglas de tiendas antes de iOS. |
| **Certificate** — `pages/CertificateScreen.tsx`, `components/certificate/CertificateCard.tsx`, `exams.py` | El verificador público mantiene una sola tarea y no mete un upsell. El código actual distingue `ApiError 404` (no encontrado, respuesta genérica anti-enumeración) de errores de red/5xx (no disponible temporalmente) y permite reintentar. La tarjeta muestra titular, ruta, puntuación, número de preguntas, fecha y estado de revocación. | Tests unitarios ya actualizados para 404 frente a 503/reintento; aún no ejecutados. Sigue pendiente ampliar el pasaporte público con método/versión y límites exactos de lo que acredita, sin insinuar certificación oficial de proveedor. |
| **Checkout** — `pages/CheckoutScreen.tsx`, `services/paddle_billing.py`, `endpoints/billing.py` | Se muestra el plan, beneficios, renovación, checkbox de desistimiento y se espera a la confirmación del servidor tras el checkout. Buena separación entre checkout completado y suscripción realmente activa. El endpoint heredado Stripe sigue en el backend. | Mostrar desglose de precio/impuestos/periodicidad/fecha de renovación; hacer que el importe visible proceda del mismo registro que Paddle; eliminar o desactivar con claridad rutas Stripe residuales; probar reintentos, cancelación, refund, duplicados y webhook fuera de orden. Revisar consentimiento de contenido digital y confirmación durable. |
| **Delete Account** — `pages/DeleteAccountScreen.tsx`, `services/account_deletion.py` | La acción requiere confirmación explícita, no es un botón accidental. Existe una ventana de recuperación documentada de 30 días en el servicio. | Explicar antes de confirmar qué se borra, cuándo, qué se anonimiza, qué datos deben conservarse por ley y cómo revocar la solicitud. Mostrar fecha exacta de purga y estado de solicitud; probar exportación y restauración en estados combinados de suspensión/borrado. |
| **Duel** — `pages/DuelScreen.tsx`, `endpoints/duels.py` | La implementación actual conserva la opción si falla `duelsApi.answer`, muestra `answerNotSaved`, y no ofrece «Siguiente» hasta recibir respuesta confirmada (`feedback !== null`). El servidor bloquea la fila del duelo; un reenvío con la misma opción devuelve el evento almacenado y una distinta obtiene 409, evitando duplicar la transición. | Se añade regresión de timeout/fallo, bloqueo de avance y reintento de la misma opción; aún no ejecutada. E2E existente cubre un duelo completo entre dos participantes, pero falta verificar pérdida real de respuesta HTTP/reintento contra PostgreSQL. Mantener el foco en aprendizaje, no en velocidad o vergüenza. |
| **Evidence** — `pages/EvidenceScreen.tsx`, `lib/catalog.ts`, i18n | El pie actual ya no dice «contenido PSF»: indica software propietario, contenido original CC BY-NC-ND 4.0 y que el material de terceros conserva su licencia individual, en línea con `LICENSE`. La página explica límites de evidencia y catálogo, pero el estado del snapshot aún dice que la fecha se publicará al regenerar el release snapshot; no expone en pantalla el SHA ni la fecha efectiva de captura. | Mantener el texto legal actual. Pendiente: publicar fecha efectiva, SHA/versión, denominadores y método del catálogo; vincular cada cifra visible a un snapshot reproducible. No confundir texto de pie correcto con verificación de las cifras. |
| **Forgot Password** — `pages/ForgotPasswordPage.tsx`, auth endpoints | Flujo separado de autenticación. La página debe protegerse contra enumeración de cuentas y estados de token caducado. | Respuesta de interfaz indistinguible si una cuenta existe o no; mostrar expiración, reenvío, cooldown y recuperación con teclado. Probar token usado, expirado, revocado y solicitudes concurrentes. |
| **Home / Hoy** — `pages/HomeScreen.tsx`, `lib/todayAction.ts`, `lib/homeMoments.ts` | Es una buena decisión mostrar una acción prioritaria en vez de abrumar con diez CTA. La acción se deriva de repaso vencido, palanca de certificación, lección siguiente o práctica. La pantalla depende de varias peticiones de dashboard/rutas/readiness/currículo. | Explicar el «por qué hoy» de forma visible; cuando falte una petición, no presentar una recomendación genérica como personalizada. Añadir una vista semanal ligera y un plan de recuperación sin crear culpa. El contenido debe explicar qué se aprenderá en cada acción, no solo cuántas preguntas. |
| **Instructor** — `pages/InstructorScreen.tsx`, `components/instructor/*` | La pantalla está protegida por `canCreateCourses`; muestra perfil, cursos, analítica y payouts. La presencia de una pestaña de pagos no prueba que exista payout real habilitado. | Señalar estado de publicación, ventas, saldo pendiente, comisión, pago y restricciones; separar «módulo disponible» de «payout operativo». No vender a instructores un panel o ingresos sin rails, soporte, moderación y contrato listos. |
| **Landing** — `pages/LandingScreen.tsx`, i18n, prerender | Tiene lenguaje ES/EN, rutas, precios, FAQ y CTA. El producto evita fingir prueba social cuando aún no hay usuarios. | Añadir demo real de aprendizaje, tutor, laboratorio y readiness; explicar profundidad por ruta; explicar diferencia Pro/Pro Max; bajar contadores de preguntas a segundo plano. Añadir casos de uso con contenido real, no testimonios simulados. |
| **League** — `pages/LeagueScreen.tsx`, `services/gamification/service.py` | Liga semanal, zonas de ascenso/descenso y opt-out. El backend puede degradar al alumno a una liga inferior si queda en zona de descenso. No pierde maestría por eso, pero sí rango. El ranking se basa en XP, no en aprendizaje retenido. | Mantener participación opcional y permitir pausa/descanso; eliminar sensación de castigo. Clasificar por progreso saludable, mastery/revisión completada y consistencia, no solo volumen de XP. Evitar que alumnos con más tiempo disponible dominen sistemáticamente la liga. |
| **Legal** — `pages/LegalScreen.tsx`, i18n, `docs/legal/*` | Privacidad, términos y reembolsos están publicados. La cláusula de desistimiento en términos dice que puede desistir en 14 días, luego que al iniciar el servicio renuncia y también que contacte para ejercerlo: la redacción es confusa/contradictoria aunque el checkout tenga un checkbox separado con consentimiento y reconocimiento explícitos. El listado de procesadores no incluye los proveedores OAuth Google/GitHub/Apple. | Revisión profesional de consumidor/privacidad/IP; matriz proveedor–datos–propósito–rol–país–retención–base jurídica–DPA–transferencia; hacer que términos, checkbox, emails de confirmación y reembolsos digan exactamente lo mismo. Actualizar `docs/legal/README.md`: sigue diciendo que falta nombre del titular aunque el código ya publica `LEGAL_OPERATOR_NAME`. |
| **Lesson** — `pages/LessonScreen.tsx`, `lib/lessonSteps.ts`, `content/lessons/*` | Una unidad de texto se divide en tarjetas de unos 420 caracteres y el ejemplo se convierte en otra tarjeta. Es cómoda de leer en móvil, pero visualmente trocear texto no equivale a enseñar paso a paso. En la muestra track30, 25 min declarados no se acompañan de 25 min de actividades guiadas observables. | Insertar interacción real, checkpoints, pistas, ejemplos alternativos, errores frecuentes, visuales, resumen y transferencia. Medir duración real con usuarios. Dar más profundidad a skills complejas y menos densidad a skills sencillas. |
| **Marketplace / Catálogo** — `pages/MarketplaceScreen.tsx` | El código declara que la pantalla es el catálogo de lo que se puede estudiar; no es un marketplace de instructores ni de cursos de terceros. Las tarjetas muestran preguntas, badge de certificación y progreso; no muestran rating o reviews inventadas (el código anterior las eliminó porque no eran datos reales). | Renombrar a «Explorar rutas» o «Catálogo» para evitar expectativas de marketplace comercial. Añadir syllabus, resultados, horas realistas, prerequisitos, lecciones, proyectos, modalidad y estado de calidad. La cantidad de preguntas no debe ser la propuesta de valor principal. |
| **Mastery Report** — `pages/MasteryReportScreen.tsx`, endpoint de informes | Informe público por código, snapshot con nombre, username, respuestas, precisión, racha, rutas y skills dominadas. Cualquier error de API se muestra como «no encontrado», aunque la causa pueda ser temporal. | Añadir vista previa para el alumno, consentimiento explícito, campos compartibles seleccionables, caducidad/revocación y registro de generación. Diferenciar un snapshot histórico de estado actual. No compartir racha/username si no hace falta. |
| **Mock Exam** — `pages/MockExamScreen.tsx`, `services/mock_exam.py`, `services/certification.py` | Simulacro y examen certificador son modalidades distintas. El reporte evita fabricar la escala oficial; es un buen criterio de honestidad. Pero el banco reservado está apagado por defecto; el simulacro puede reciclar práctica y el examen certificador común no está disponible hasta que el banco reservado exista y se habilite. | Etiquetar reutilización de preguntas, crear reserva suficiente por blueprint, mantener bank/version hash en intentos y ofrecer plan de mejora por dominio. No mostrar CTA de examen certificador como comprable si el backend dice unavailable. |
| **Onboarding** — `pages/OnboardingScreen.tsx` | Pregunta objetivo, ruta, certificación opcional, experiencia y si empieza desde cero o hace placement. Es más útil que una inferencia automática de ruta. | Añadir una pregunta sobre contexto/resultado esperado (trabajo, proyecto, examen, curiosidad), herramientas disponibles y tiempo sostenible; hacerla opcional y editable en Perfil. No usar autodeclaración de experiencia como sustituto del diagnóstico. Al finalizar, devolver un plan personalizado comprensible, no solo llevar a Hoy. |
| **Placement** — `pages/PlacementScreen.tsx`, `services/placement.py` | Test adaptativo de 20 preguntas con estimador IRT/EAP; muestra nivel en palabras y fiabilidad baja si el dato no es suficiente; propone módulos que se pueden saltar. Es una buena base. | Enseñar qué evidencia sostiene el nivel, el margen de incertidumbre y por qué se recomienda saltar módulos; permitir repetir diagnóstico con cooldown si el alumno lo desea, sin borrar progreso adquirido. Auditar que las preguntas cubren prerequisitos del track elegido y no se reutilicen de forma sesgada. |
| **Playground** — `pages/PlaygroundScreen.tsx`, `components/quiz/MonacoCodeEditor.tsx`, `hooks/useRuntime.ts` | Editor Monaco, runtime tabs Python/SQL/JS, salida e historial local. No es un IDE de proyecto: no hay árbol de archivos, múltiples ficheros, depurador, terminal, gestor de dependencias ni diagnóstico de lenguaje completo. Además, la semántica entre runtimes difiere: Python conserva instancia del worker, SQL crea base de datos nueva en cada ejecución y JS crea/termina un worker por ejecución. | Crear workspace con archivos, consola, tests, breakpoints/step debugger, datasets, reset y persistencia explícita. Indicar «estado se conserva» o «se reinicia» por runtime. Aislar el código y bloquear red/credenciales; no confundir syntax highlighting con IDE inteligente. |
| **Practice** — `pages/PracticeScreen.tsx` | Cuatro opciones legibles: adaptativa, repaso, simulacro y duelo. El modo adaptativo abre una sesión fija de 10 preguntas y no muestra antes el mix real de tareas ni un objetivo elegido por el alumno. | Configurar intención/duración/tipo de reto y explicar la selección adaptativa. Incluir práctica conceptual, escenarios, debugging, proyectos y laboratorios además de MCQ. No añadir otro botón para cada nueva modalidad: crear un planificador de sesión. |
| **Profile** — `pages/ProfileScreen.tsx`, `hooks/usePushNotifications.ts` | La preferencia de recordatorios empieza localmente en `false` con estado de carga; el efecto consulta `pushPreferences.get()` y sincroniza el valor guardado antes de habilitar el toggle. Al desactivar, elimina primero la suscripción del navegador y solo después guarda la preferencia apagada; si falla, conserva el estado activo para reintento. Los tests existentes cubren el fallo del DELETE y el orden correcto. | Falta validación E2E multi-dispositivo/permiso revocado y prueba de recuperación tras pérdida de red; no es correcto describir el valor inicial como `true` ni dar por garantizada la sincronización entre dispositivos. |
| **Project** — `pages/ProjectScreen.tsx`, `endpoints/project.py`, `services/sql_sandbox.py` | Proyectos por pasos y progreso persistido. SQL se valida en servidor con SQLite aislado por proceso y límites de tiempo/tamaño/memoria. Python/JS se ejecutan localmente: la UI muestra el resultado como exploratorio/no verificado. El servidor ignora `passed=true`, guarda el código y no avanza el paso ni completa el proyecto en esos runtimes; `verified` solo puede activarse para SQL. | No conceder créditos, hitos ni evidencia de dominio por resultados de navegador. La prioridad pendiente es diseñar un verificador confiable para Python/JS o separar el recorrido local de un portfolio verificado; añadir rúbrica/mapping a skills, logs, tests versionados, artefacto final y exportación. La prueba backend ya intenta falsificar `passed=true`; ejecución final pendiente. |
| **Public Profile** — `pages/PublicProfileScreen.tsx`, `profiles.py` | Perfil público depende de opt-in; puede aportar portfolio y reputación. | Mostrar preview de exactamente los datos públicos, granularidad por categoría, fecha de expiración/revocación y opción de ocultar racha/username. No activar exposición de skills/progreso por defecto. |
| **Quiz** — `pages/QuizScreen.tsx`, `components/quiz/*`, `services/quiz.py` | Es el núcleo de la experiencia. El archivo principal supera 1.200 líneas y orquesta estados, respuestas, errores, animaciones, tutor, feedback y tipos de pregunta. | Extraer state machine, hooks de sesión, renderer por tipo, feedback, source panel y tutor contextual. Crear contrato por tipo de pregunta y pruebas de regresión; verificar que cada tipo tiene una experiencia pedagógica apropiada y no todo acaba en «elige A/B/C/D». |
| **Readiness** — `pages/ReadinessScreen.tsx`, `evidenceBand.ts`, `mock_exam.py` | Presenta bandas por evidencia, tamaño de muestra y dominios; evita mostrar probabilidades falsas. | Añadir contexto de cobertura, fecha y versión del exam guide, incertidumbre por dominio, habilidades sin muestrear y recomendación concreta. Evitar que una banda sólida se interprete como garantía de aprobado. |
| **Reset Password** — `pages/ResetPasswordPage.tsx` | Paso final de recuperación. | Validar expiración, repetición, fuerza de contraseña, feedback de error sin revelar cuenta y finalización de sesiones si corresponde; revisar móvil/teclado/lector de pantalla. |
| **Stats** — `pages/StatsScreen.tsx` | Resumen de actividad y dominio. | Pasar de contadores aislados a línea temporal: progreso por skill, recuperación FSRS, precisión ajustada por dificultad, práctica deliberada, proyectos terminados y cambios por semana. No confundir tiempo de pantalla con aprendizaje. |
| **Status** — `pages/StatusPage.tsx`, `main.py` | La página consulta `/health/ready`, que hace `SELECT 1`: su alcance real es proceso/API y base de datos. No verifica Groq, Paddle, Resend, jobs, pushes, Content Loader ni sandbox del navegador. | Rotular «API y base de datos» y añadir componentes/indicadores solo con probes fiables y sin revelar secretos. Registrar last success, last incident y fecha; evitar mostrar «todo operacional» si solo hay un SELECT 1. |
| **Track Exam** — `pages/TrackExamScreen.tsx`, `services/track_exam.py` | Examen final/test-out usa blueprint calculado por skill y distribuye preguntas de forma determinista; el resultado incluye desglose por skill. | Mostrar cobertura real, criterio de aprobado, tiempo, versión y por qué cada skill cuenta; proteger el test-out de preguntas ya memorizadas y no permitir que un solo examen borre/reduzca maestría previa. |
| **Tracks** — `pages/TracksScreen.tsx`, `components/tracks/*` | Tiene catálogo, vista de ruta, currículo, mapa de skills, glosario y test-out. El componente es grande (762 líneas) y mezcla selección, catálogo, detalle, mapa, glosario, test-out y CTA. | Extraer vistas/hook de ruta; poner objetivo, prerequisito, dificultad, lecciones, prácticas y proyecto en la ficha; mejorar comparación de tracks sin ranking de mercado falso. Evitar que un mapa de nodos sin contexto parezca «juego» sin explicar qué aprende cada nodo. |
| **UI Kit** — `pages/UiKitScreen.tsx` | Página de catálogo visual para componentes. | Verificar que la ruta está restringida en producción/solo desarrollo o admin. No permitir que un usuario final encuentre un playground de componentes de diseño. Mantener como harness de QA si tiene valor. |
| **Verify Email** — `pages/VerifyEmailPage.tsx` | Confirma el correo. | Estados explícitos: enlace caducado/usado, reenviar, correo cambiado, cuenta ya verificada; prevenir carreras/reenvío excesivo y mostrar ayuda sin exponer tokens. |
| **Wallet** — `pages/WalletScreen.tsx`, `services/economy.py`, `learning_rewards.py` | Presenta saldo, referidos, códigos, créditos, reportes y tienda de freezes. Los créditos son lotes con caducidad (learning credits 90 días; algunos bonuses iniciales 30). | Separar XP (progreso permanente), créditos promocionales y créditos de aprendizaje gastables. Mostrar origen, caducidad, orden FIFO, qué compra cada crédito y recibo de transacción. No permitir que una recompensa borre maestría ni que expirar saldo se interprete como perder aprendizaje. |
| **Blog** — `pages/marketing/BlogPage.tsx`, `content/blog/*` | Muestra artículos con un parser Markdown propio, no un parser general. La prueba descrita cubre fixtures y no el corpus vivo. | Validar cada artículo real en build, permitir solo protocolos de enlace seguros (https/mailto/rutas relativas), probar enlaces rotos, headings, tablas y lectura accesible. No aceptar Markdown de usuarios sin sanitización. |
| **Career** — `pages/marketing/CareerPage.tsx` | Página de carrera aún no disponible y marcada noindex. | No mostrarla como producto activo; ocultar enlaces de navegación públicos hasta que exista contenido/flujo real o publicarla como roadmap explícita con fecha y disclaimers. |
| **Enterprise** — `pages/marketing/EnterprisePage.tsx` | Página empresarial en estado no disponible/noindex. | Igual: no prometer panel, analítica de empleados, contratos, cumplimiento B2B o soporte enterprise sin módulos y términos activos. |
| **Blog Markdown** — `pages/marketing/blogMarkdown.tsx` | Parser inline permite enlaces Markdown directos, sin lista explícita de esquemas permitidos. Hoy el contenido vive en repo; el riesgo crece si llega a ser editable por un CMS/admin. | Rechazar `javascript:`, `data:`, `vbscript:` y protocolos inesperados; validar URLs, cubrir contenido real con tests y documentar que solo procesa material editorial confiable. |

### Pantallas compartidas que no deben olvidarse

- **ForgotPassword / ResetPassword / VerifyEmail** comparten estilos/parte del sistema Auth; el mismo estándar de mensajes neutros, expiración, teclado y estados debe aplicarse a las tres.
- **Certificate y MasteryReport** comparten patrón público de verificación; no deben declarar «no existe» en errores de red.
- **Home, Practice, Tracks y Marketplace** son cuatro puertas distintas al contenido; tienen que mostrar el mismo estado del catálogo, el mismo idioma, el mismo progreso y las mismas definiciones de ruta.
- **MockExam, Readiness y TrackExam** comparten lenguaje de evidencia, pero no representan el mismo tipo de examen; el copy debe separarlos con rigor.
- **Profile, Wallet y Checkout** comparten la economía; deben mostrar el mismo saldo, plan, derechos, renovación y fecha de vencimiento.
- **Quiz, Duel, Placement, TrackExam y Project** tienen interacciones y estados propios. No debe existir una pantalla que permita saltarse silenciosamente una operación que otra pantalla considera obligatoria.

## 13. Revisión de veracidad de los datos: qué es real, qué es estimado y qué no está verificado

La respuesta correcta a «¿todo lo que la app dice está 100 % verificado?» es **no está demostrado al 100 %**. Hay datos reales, datos generados desde el repositorio, inferencias del motor, contenido editorial con fuentes y snapshots. No pueden recibir todos la misma etiqueta.

### 13.1 Datos observados y derivados

| Tipo de dato | Fuente actual | Qué significa | Riesgo / mejora |
|---|---|---|---|
| Tracks activos, módulos y skills | `tracks.json` → `content_loader.py` → DB → `GET /tracks` | Catálogo declarado y cargado, filtrado por `is_active` | Comparar en release los archivos, DB cargada y lo que ve cada pantalla; archivar versión/hash de catálogo. |
| Preguntas y explicaciones | JSON en `content/questions/**` → loader → DB | Material pedagógico escrito por el equipo/agentes con fuente | Fuente citada no equivale a verificación factual; exigir revisión por pregunta y control de clave, distractores, ambigüedad y actualización. |
| Lecciones | `content/lessons/**` → loader → DB | Texto didáctico y ejemplos | Duración declarada no está validada con tiempo de alumno; profundidad y paridad ES/EN no se prueban contando palabras. |
| Glosario | `content/glossary/**` + relación skill (migración nueva) | Vocabulario y definiciones | Revisar precisión, contexto y traducción, especialmente términos de proveedores/certificaciones y traducciones literales. |
| Respuestas, aciertos y racha | Eventos/respuestas persistidos en backend | Actividad real registrada para esa cuenta | Debe comprobarse idempotencia, doble envío, offline sync, cambio de fecha/UTC y reconciliación entre app y servidor. |
| Maestría BKT | `UserSkillState` / parámetros por skill | Estimación del estado de conocimiento según evidencia y modelo | No es un hecho observado ni una garantía de dominio; mostrar muestra, fecha, versión y explicabilidad. |
| Retención FSRS | Estado de programación de revisiones | Cuándo conviene volver a practicar | No equivale a una medición directa de recuerdo; validar contra respuestas reales y revisiones vencidas. |
| Readiness por dominio | Blueprint + respuestas por dominio | Evidencia actual en el banco Whetzy | Sin calibración y banco reservado no equivale a probabilidad de aprobar el examen real. |
| Placement | IRT/EAP con respuestas de la prueba de nivel | Estimación de habilidad y recomendaciones | Debe conservar incertidumbre y evitar convertir niveles en etiquetas profesionales absolutas. |
| Certificados | Intento, nota bruta, fecha, blueprint y registro DB | Certificado emitido por Whetzy según criterios propios | La verificación pública debe poder distinguir una caída de servicio de un código inválido; no presentarlo como certificación del titular. |
| Informes públicos | Snapshot con fecha y código | Estado en el momento de generación | Debe informar antigüedad y opción de revocación/caducidad; el informe no es un perfil actual permanente. |
| Estadísticas públicas de catálogo | `frontend/src/lib/catalog.ts`, `scripts/check_docs.py`, `EvidenceScreen.tsx` | Constantes derivadas/revisadas contra archivos en build/check | El sello visible de Evidence está fijado a 2026-11-01; la comprobación no se ejecutó en Actions en esta rama. Regenerar justo antes del release y añadir SHA/fecha de snapshot. |
| Datos de competencia | Páginas públicas externas | Oferta observada a una fecha y región | Los precios y funciones cambian por país/plan; documentar fuente, fecha, geografía, cuenta/no cuenta y si se reprodujo manualmente. |

### 13.2 Lo que ya se puede afirmar

- Los tracks ofrecidos por la app se cargan desde el catálogo real de la API; el código documenta que la UI antes tenía tracks hardcodeados y se sustituyó para evitar desincronización.
- Las pantallas de usuario consultan la API para progreso, respuestas, rachas, actividad, currículos y readiness; no son todos datos dibujados a mano.
- La maestría y las bandas están separadas de las métricas de precisión/porcentaje de respuestas, una decisión de honestidad valiosa.
- Los exámenes no convierten un porcentaje bruto a una escala oficial que Whetzy no puede calcular.
- La página de Evidence, sin embargo, muestra un corte de fecha fijo y una afirmación de licencia que no corresponde claramente al LICENSE raíz; el dato debe corregirse.
- El banco track30 está expresamente `NO_GO` hasta que se hagan cuatro sign-offs. No es aceptable decir que la totalidad de la información está verificada.

### 13.3 Qué significa «contenido verificado» para Whetzy

Aprobar un JSON, tener cuatro opciones, una fuente URL o dos idiomas no convierte automáticamente una pregunta en correcta. Cada ítem debería llevar:
1. fuente primaria y fragmento exacto que respalda el concepto;
2. fecha de consulta y versión del documento;
3. responsable y revisor editorial;
4. validación factual de clave y distractores;
5. control de ambigüedad y de más de una respuesta defendible;
6. paridad semántica ES/EN, no solo paridad de campos;
7. revisión de licencia y originalidad;
8. tipo cognitivo (recuerdo, comprensión, aplicación, análisis, debugging, ejecución);
9. dificultad calibrada con respuestas reales cuando exista muestra suficiente;
10. próximo vencimiento de revisión cuando cambie guía oficial o tecnología.

Un dato externo puede ser fiel a una fuente y aun así estar desactualizado. Una respuesta puede estar bien redactada y ser incorrecta. Por ello, «100 % verificado» es una condición de release por artefacto y versión, no una etiqueta global que se pone a todo el catálogo.

## 14. Más hallazgos de arquitectura, técnica y reglas de negocio

### 14.1 Integridad de los proyectos

**Reconciliado en la rama:** `ProjectScreen.tsx` ejecuta pruebas Python/JS en el navegador y manda `clientPassed` por compatibilidad; `endpoints/project.py` ignora `body.passed`, guarda el código, devuelve `server_verification_unavailable` y no avanza el paso ni completa el proyecto. SQL sí usa `check_sql_async` en servidor. La regresión `backend/tests/test_project_endpoints.py` intenta falsificar `passed=true` y comprueba `completed=false`, `current_step` intacto y `verified=false`.

**Impacto:** un proyecto puede aparecer finalizado por una afirmación del cliente. El código ya distingue lo no verificado, pero necesitamos mantener esa distinción en cualquier reporte, portfolio, badge o recompensa. El servicio `learning_rewards.py` correctamente no paga 200 créditos por proyecto mientras la verificación dependa del cliente; esa defensa debe conservarse.

**Corrección requerida:** ninguna ruta admin, perfil público, badge, certificado o recompensa debe convertir `clientPassed` en prueba autoritativa. O se crea runner remoto aislado para validar Python/JS, o se presenta como práctica exploratoria no verificada sin progreso/credenciales que impliquen verificación. Si se ejecuta en cliente, firmar una respuesta del navegador no basta: el usuario controla ese entorno.

### 14.2 Runtime de código y aislamiento

**Reconciliado en el HEAD actual:** Python usa Pyodide en Worker con lista de imports restringidos y timeout por interrupción/terminación; SQL usa sql.js Worker con una base de datos nueva por ejecución; JavaScript usa un Worker dedicado same-origin (`/js-worker.js`) con CSP restrictiva y resultado por `MessagePort`, ya no Blob Worker. SQL de proyectos tiene sandbox servidor con límites de tiempo/memoria/tamaño y proceso hijo. La E2E de seguridad JS está escrita; ni ella ni el resto de esta superficie se han ejecutado en el SHA de trabajo.

**Riesgo alto que necesita pentest:** Worker no equivale a VM ni a origen aislado. El código de alumno puede tener acceso a algunas APIs del worker y potencialmente a la red del navegador; hay que verificar `fetch`, `WebSocket`, `importScripts`, IndexedDB, acceso a recursos same-origin, service worker y uso de credenciales. El preámbulo de Python bloquea módulos concretos pero hay que probar bypasses por `js`, import indirecto, estado persistente y APIs de Pyodide. No afirmamos explotación sin prueba.

**Mejora de UX:** definir y mostrar una semántica idéntica en los tres runtimes: ¿se conserva variable?, ¿se conserva tabla?, ¿se limpia al cambiar pestaña?, ¿cómo reinicio? Hoy Python conserva el worker mientras está montado, SQL crea una base nueva por ejecución y JavaScript recrea el worker por ejecución. El alumno no debería descubrir estas diferencias por accidente.

**IDE objetivo:** proyecto/workspace multiarchivo, explorador, consola/terminal, debugger, breakpoints, test runner, datasets, salida visual, plantillas, git/export, dependencias permitidas, historial/versionado y enlaces proyecto↔skill↔evidencia. No cargar todas las funciones en bundle inicial: lazy loading por runtime/curso.

### 14.3 Tutor IA contextual

**Reconciliado en el HEAD actual:** `_SYSTEM` ya describe al tutor como multidominio (programación, bases de datos, cloud, redes, ciberseguridad, ingeniería de software, testing, datos e IA) en ES/EN. `explain_question()` resuelve Track/Module/Skill desde el currículo y añade reglas específicas para Python/SQL/JavaScript y otros tipos de ejercicio; el endpoint filtra preguntas reservadas/exámenes y registra eventos de asistencia solo tras una explicación real. Esto corrige el diagnóstico antiguo de «tutor especialista en Python». Sigue pendiente evaluar factualidad, adaptación por disciplina, ground truth/citas, sesgo, coste y latencia con una batería independiente y usuarios reales.

**Impacto:** un tutor experto en Python puede responder de forma inadecuada a preguntas de ciberseguridad, AWS, GCP, SQL, Azure o ingeniería de software; puede dar un ejemplo que no corresponde al runtime o al objetivo de aprendizaje.

**Mejora:** ensamblar contexto por track, dominio, skill, runtime, versión de fuente, prerequisitos y pregunta; escoger el lenguaje del ejemplo a partir del contenido; proporcionar explicación, pista, contraejemplo y práctica siguiente. El tutor debe ver el estado real de la actividad y los pasos del alumno (no solo el texto de la pregunta), y distinguir cita oficial, explicación propia y dato no verificado.

**Guardrails:** responder «no lo puedo verificar» cuando falte fuente; referencias con fragmento; prohibir inventar certificación/nota oficial; no revelar respuesta completa antes de que el alumno intente resolver; logs de modelo/versión/tokens/latencia sin capturar innecesariamente datos personales.

### 14.4 Gamificación actual y limitación adaptativa

**Confirmado:** `gamification/service.py` asigna tres misiones diarias con `select(Mission).order_by(Mission.id).limit(3)`. Las misiones avanzan sobre tipos como preguntas respondidas, respuestas correctas, XP y combo perfecto. No existe en esa función selección según BKT, FSRS, objetivo, tiempo disponible, dificultad, skill más débil o fase de proyecto.

**Conclusión:** Whetzy tiene gamificación, pero la selección de misiones diarias es esencialmente estática. El motor adaptativo del aprendizaje aún no conduce el loop motivacional de forma personalizada.

**Además:** las ligas pueden descender al alumno de tier, aunque el opt-out existe; los freezes gratuitos y comprados protegen la racha. Los créditos de aprendizaje tienen lote con caducidad de 90 días y algunos créditos de bienvenida 30. Eso no borra maestría ni XP, pero puede hacer que la recompensa económica se sienta como una penalización por no consumirla.

### 14.5 Reglas de negocio que deben reconciliarse

- Las misiones son plantillas comunes; falta un algoritmo de selección y reequilibrio.
- El ranking de ligas usa XP; se debe reducir el incentivo a hacer volumen de intentos en vez de aprender.
- Las recompensas de aprendizaje por proyectos no se conceden todavía, precisamente porque la verificación Python/JS no es fiable; mantener ese bloqueo.
- Las recompensas/bonuses de créditos tienen caducidad y reglas FIFO; mostrarlo en UI y recibo.
- Los límites del plan Free están codificados pero `FREE_DAILY_QUOTA_ENABLED=False` por defecto. No activar el cap diario sin nueva decisión explícita del dueño: el motor completo, la práctica y el progreso base no se deben degradar para vender Pro.
- Pro `plus` tiene cupo diario de tutor; Pro Max `pro` tiene tutor ilimitado. El mapeo se repite en config, prices, frontend y docs; consolidarlo en un registro/contracto.
- `CERTIFICATION_PAYWALL=False` por defecto; `MOCK_EXAM_RESERVED_POOL_ENABLED=False` también. No confundir valor por defecto de repo con valor real en Railway: la configuración privada no se consultó.
- Paddle es el rail elegido para web; el código conserva Stripe heredado pero `STRIPE_LEGACY_BILLING_ENABLED=false` por defecto. Mantener el aislamiento, documentar la ruta legacy y no reactivarla sin decisión Owner, revisión legal y pruebas sandbox. RevenueCat permanece inactivo hasta compras en tiendas.
- El precio de certificación y los planes no se deben obtener desde constantes UI diferentes a las que crean las transacciones.
- El plan Creador y el Instructor/Marketplace no deben prometer publicación/ventas/payouts mientras sus gates y la entidad/contratos/rails no estén confirmados.
- Cobro/cancelación/refund/webhook deben ser idempotentes, reconciliables, trazables por event ID y estado. Debe existir una vista de conciliación y estados intermedios sin mensajes falsos de «activo».

### 14.6 Integridad de la UI, fallos y sincronización

- `DuelScreen` permite avanzar tras un fallo de envío de la respuesta; debe recuperar/confirmar antes de pasar.
- `CertificateScreen` y `MasteryReportScreen` muestran «no encontrado» para todo error; mostrar «no se pudo verificar» para fallos temporales sin exponer si un código existe.
- `ProfileScreen` ya inicializa `streakPushOn=false` con estado de carga y consulta la preferencia guardada antes de habilitar el toggle. La baja elimina primero la suscripción del navegador y solo después persiste la preferencia; los tests cubren fallo y orden. Pendiente E2E multi-dispositivo, permiso revocado y reconexión.
- Las acciones que actualizan idioma, horas semanales o preferencias optimistamente necesitan rollback y reintento consistente; hoy varias capturan error sin reconciliar estado en todos los casos.
- El flujo offline debe distinguir respuesta en cola, respuesta aceptada, respuesta corregida y respuesta pendiente de reconciliación. Una métrica no puede incrementarse localmente como si ya hubiese sido confirmada por el servidor.

### 14.7 Documentación y migraciones

- La rama contiene `20261128_shared_controls` (depende de `20261116_skill_bkt_params`) y `20261128_glossary_skill_id` (depende de `20261128_shared_controls`). La cadena está enlazada, pero `CLAUDE.md` aún documenta Alembic HEAD `20261113_questions_is_active`; el ledger muestra `20261116_skill_bkt_params`. Ambas referencias están desactualizadas para esta rama. `docs/RUNBOOK.md`, `docs/ARCHITECTURE.md`, `docs/README.md`, `.env.example` y el resumen de release deben tener el mismo HEAD esperado o indicar claramente master vs rama.
- `docs/legal/README.md` dice que el nombre legal del titular sigue pendiente, pero `frontend/src/lib/legalOperator.ts` y `LegalScreen.tsx` ya publican el nombre. El documento también dice que procesadores actuales son Paddle/Groq/Resend/Sentry, y no contempla expresamente los proveedores de OAuth.
- `docs/COMPETENCIA.md` declara último update 2026-10-09 y contiene precios de septiembre. Sus secciones históricas advierten que hay cifras que no se sostienen; no puede usarse como comparativa vigente.
- `docs/AUTONOMOUS_STATE.md` tiene casi el límite de bytes y cifras de contenido de un snapshot; no debe ser el lugar para guardar toda la nueva matriz.
- Informes de dead code/duplicación/seguridad actuales están anclados a SHA anteriores. Repetir análisis con herramientas sobre HEAD y vincular cada hallazgo al path/line/SHA antes de borrar.
- `frontend/src/pages/QuizScreen.tsx` (~1.279 líneas), `TracksScreen.tsx` (~762), `HomeScreen.tsx` (~549), `ProfileScreen.tsx` (~501), `AuthScreen.tsx` (~483) y `DuelScreen.tsx` (~480) son componentes/orquestadores grandes. No significa que su lógica esté mal, pero sube el coste de cambios y de comprobar todos los estados. Dividir por feature/hooks/state machine, no por trozos arbitrarios.
- `design-tokens.css` usa Manrope y JetBrains Mono; comentarios heredados en la base de estilos todavía mencionan Inter. El runtime puede usar Manrope y a la vez la documentación/comentarios dar instrucciones incorrectas. Limpiar comentarios y usar un único contrato.
- El parser de blog `blogMarkdown.tsx` reconoce un subconjunto deliberado de Markdown y sus fixtures no son el corpus real; no permitir URLs con protocolo arbitrario. Mantenerlo solo para contenido editorial controlado hasta probar sanitización.

## 15. Diferencias visuales: qué está probado y qué falta comprobar en render

No es responsable afirmar que una tarjeta es fea o que el padding no coincide sin comparar el navegador. Lo que sí está demostrado:
- El código visual tiene tokens globales, pero la serie 53.18 de fidelidad por pantalla sigue `DOING`; las pantallas 53.9–53.12 conservan filas `TODO`.
- Hay páginas de tareas con barra propia (`Lesson`, `Quiz`, `Placement`, `Playground`, `Duel`) y otras usan el marco general. Es correcto cuando representa un flujo inmersivo, pero la transición y el back behavior tienen que ser consistentes.
- Playground utiliza tema Monaco con fondo hardcoded `#1E1E1E`; hay CSS de páginas con colores directos además de tokens; hace falta decidir qué superficies pueden ser específicas y cuáles deben usar tokens.
- Los módulos CSS por página difieren en cantidad de breakpoints, bordes, sombras, densidad y manejo de overflow. Los tokens comunes no garantizan la misma jerarquía, espacio, responsividad o contraste.
- Algunas páginas son paneles/catálogos con mucha densidad (Tracks, Admin, Stats, Profile) y otras son flujos de una sola tarea (Quiz, Lesson, Placement). Debe haber reglas de layout por tipo de tarea, no una plantilla única.

**Auditoría visual ejecutable que falta**
1. Capturas del HEAD exacto en 390×844, 430×932, 768×1024, 1280×800 y 1440×900.
2. ES/EN × claro/oscuro × estados loading/empty/error/success/disabled/offline.
3. Diferencia pixel/estructura contra la maqueta aprobada en las pantallas que tienen referencia; score perceptual solo como guía, aceptación visual humana.
4. A11y con axe + teclado + foco + lector de pantalla en flujo real, no solo componentes aislados.
5. Medir LCP/INP/CLS y peso de bundles por pantalla; no solo bundle total.
6. Comprobar contraste real sobre cada superficie y en estados pressed/disabled/focus.
7. Confirmar navegación móvil, safe areas, scroll, teclado virtual, orientación y pantallas pequeñas.

## 16. Gamificación 2.0: creativa, adaptativa y no destructiva

**Principio inviolable:** el juego puede premiar el aprendizaje, pero nunca destruir lo aprendido. Ningún fallo debe quitar XP histórico, mastery, skills ya desbloqueadas, proyectos terminados o evidencias ganadas. La racha no debe tener poder para borrar progreso o avergonzar al alumno.

### 16.1 Bucle adaptativo diario

El motor construye una «expedición de aprendizaje» para hoy, usando:
- repasos FSRS vencidos y próximos;
- skills BKT con evidencia débil o incierta;
- dificultad/calibración Elo;
- prerequisitos de la ruta;
- etapa actual de un proyecto;
- preferencia de duración (5/10/20/40 min);
- progreso reciente y patrones de error;
- objetivo del alumno (certificación, carrera, proyecto o curiosidad).

La misión diaria no tiene que ser «responde diez preguntas». Ejemplos:
- **Recupera memoria:** 3 skills cuyo repaso vence hoy.
- **Repara el sistema:** corrige un bug de un concepto que fallaste dos veces.
- **Monta una defensa:** resuelve una situación de IAM/seguridad con pistas graduadas.
- **Construye una pieza:** completa un paso de proyecto y explica una decisión.
- **Explica lo aprendido:** compara dos conceptos o justifica una solución.
- **Explora una frontera:** una actividad ligeramente por encima de tu nivel, con scaffolding.
- **Consolida:** recupera 2 skills ya dominadas en contexto diferente, para probar transferencia.

El motor explica «te propongo esta misión porque…» y permite cambiarla por otra equivalente sin penalización.

### 16.2 Progresión persistente

- XP total, insignias, mastery, niveles y artefactos ganados nunca disminuyen.
- La racha actual puede terminar, pero el récord personal se conserva; no se destruye el nivel ni se bloquea contenido.
- Vacaciones/pausas, un día de gracia y recuperación amable deben ser parte del diseño, no vender reparación de racha como presión.
- Los retos que no se completan expiran como actividad temporal, no como pérdida de avance. Se pueden retomar.
- Ningún progreso educativo se reduce por no pagar, no entrar una semana o fallar una pregunta.
- Los créditos gastables son distintos de XP/maestría. Su caducidad debe mostrarse con claridad y reconsiderarse; no convertir el aprendizaje histórico en moneda temporal.

### 16.3 Mundo Whetzy / narrativa

Crear un mapa de mundo de tecnología: continentes/campos (software, cloud, data/AI, cybersecurity, systems/QA), expediciones por dominio y nodos por skill. El mapa no sustituye al currículo: cada escenario abre un concepto, una práctica y un proyecto real.

Ejemplos de eventos:
- **Cloud Rescue:** recuperar una arquitectura con IAM incorrecto, logs y presupuesto.
- **Cyber Incident Room:** clasificar un incidente, priorizar evidencias y contenerlo.
- **Data Lab:** limpiar un dataset y justificar transformaciones.
- **Bug Hunter:** descubrir una regresión con tests y debugging.
- **Build & Ship:** montar un servicio con CI/CD y explicar el despliegue.
- **AI Lab:** diseñar evaluación/RAG y detectar alucinaciones.
- **SQL Detective:** reconstruir una consulta, joins, índices y edge cases.

Recompensas: planos, skins, herramientas visuales, insignias de especialidad y piezas del mapa; nunca cajas aleatorias pagadas, azar con dinero real o recompensas que den ventaja académica por pagar.

### 16.4 Social cooperativo no tóxico

- Equipos opcionales de 3–5 participantes con una misión semanal común.
- Retos asincrónicos: cada miembro aporta una parte de un sistema/proyecto.
- Peer review con rúbrica, plantillas y anonimización opcional.
- Liga opt-in basada en mejora personal, calidad de proyectos, repaso y participación sostenible; el volumen bruto de respuestas no debería ser el único score.
- «Descanso de temporada» sin descenso punitivo y sin perder XP ni skills.
- No mostrar rankings de menores o perfiles sin consentimiento. Reporte, bloqueo, moderación y opt-out son requisitos previos, no features posteriores.

### 16.5 Motor de recompensas justo

Cada evento de gamificación debe tener:
- evento fuente confirmado por backend;
- regla de cálculo versionada;
- clave idempotente;
- límite de velocidad y antifraude;
- razón visible en el historial;
- auditoría y reversión administrativa controlada;
- test de doble evento y concurrencia;
- métrica para detectar que el incentivo no aumenta adivinación/spam.

**No premiar con XP extra** la velocidad por sí sola, intentos repetidos sin reflexión o dejar respuestas al azar. Recompensar revisar después de un error, explicar el razonamiento, resolver una variante, completar un proyecto verificado y retener conocimientos en revisiones diferidas.

## 17. Competencia ampliada y lecciones concretas

La comparación actualizada de páginas oficiales consultadas el 2026-11-29 muestra:
- **Boot.dev:** práctica de backend con escribir código, arreglar bugs, quizzes y entrevistas; recomienda retos con repetición espaciada y personalización. Su catálogo presenta cursos por docenas de lecciones y proyectos guiados/portfolio, no solo bancos de MCQ.
- **DataCamp:** proyectos de principio a fin en Data Notebooks para construir portfolio y practicar problemas de datos; su catálogo público permite filtrar proyectos por tecnología/tema/nivel.
- **Codecademy:** Skill Paths y Career Paths con secuencia de lecciones, quizzes, vídeos, proyectos y milestones; su soporte cita 14 Career Paths al corte de enero 2026.
- **Brilliant:** conceptos interactivos y tutor Koji que conoce el problema/actividad/pasos del alumno y guía sin entregar la respuesta; también adapta practice según skills débiles.
- **Khan Academy:** tablero que separa mastery, misiones diarias/semanales/de unidad, Gems y Learning Queue; las tareas atrasadas se mantienen visibles como oportunidades de catch-up.
- **Exercism:** 85 lenguajes y miles de ejercicios con práctica y mentoring; sus notas de mentoring registran pitfalls, sugerencias y recursos por ejercicio/track.
- **Duolingo:** funciones sociales y ligas tienen opt-out; es un recordatorio de que la motivación social debe ser opcional.
- **LeetCode:** planes de estudio y bancos de problemas por tema/entrevista; útil como referencia de organización de retos, no como el modelo pedagógico completo de Whetzy.

### Qué tomar y qué no copiar

| Benchmark | Adoptar | No copiar |
|---|---|---|
| Boot.dev | debugging, custom challenges, proyectos guiados, repaso adaptativo, quests | gamificación que premia más horas/volumen como medida de aprendizaje |
| DataCamp | notebooks, proyectos de principio a fin, portfolio y filtros por nivel | que cada track se convierta en catálogo comercial de proyectos sueltos |
| Codecademy | milestones, carrera/rol, vídeo/explicaciones y resultados esperados | rutas largas que bloquean contenido básico si el alumno ya sabe |
| Brilliant | interactivos visuales, tutor contextual, preguntas de razonamiento | limitar demasiado el conocimiento esencial por consumo diario |
| Khan Academy | mission queue y mastery transparente | sistema orientado a clase/teacher cuando Whetzy es primero B2C |
| Exercism | feedback de calidad y mentoring sobre soluciones | dejar todas las habilidades dependiendo de voluntarios sin SLA |
| Duolingo | objetivos sociales opcionales y persistencia | presión de racha, notificaciones y rankings como motor obligatorio |
| LeetCode | bancos y planes de entrevista, dificultad/tema | convertir Whetzy en un clon de puzzles de entrevista |

La diferencia estratégica de Whetzy debería seguir siendo ES/EN nativo + aprendizaje adaptativo por skill + preparación de certificaciones + evidencia honesta + aplicación práctica. La competencia muestra que necesitamos más profundidad y proyectos; no demuestra que ya seamos superiores.

## 18. Plan masivo de transformación: de una sensación 4/10 a criterios 10/10

El 4/10 es la percepción del dueño, no una puntuación de producto medida con usuarios. No prometeré un 10/10 absoluto. Lo convertimos en un sistema de aceptación donde cada frente necesita evidencia. Orden recomendado:

### Wave 0 — Congelar definición y fuentes de verdad
**Objetivo:** que cada dato/pantalla/plan sepa de dónde viene.
- Matriz maestra requisito → page → API → service/model → content/source → ADR → test → evidencia.
- Etiquetas: hecho, parcial, apagado, bloqueado, experimental, no verificado y no se ofrece.
- Registro único de métricas públicas con fórmula, fuente, ventana de tiempo, fecha y SHA.
- Generación de catálogo y páginas Evidence desde un snapshot versionado.
- Reconciliar todos los snapshots de AUTONOMOUS_STATE, CATALOGO_MAESTRO, README, inventario, planes, ADR y reportes.
**Aceptación:** ningún número público sin fuente/fecha/definición; cada pantalla y capacidad con propietario, estado y criterio.

### Wave 1 — Integridad crítica
- Resolver el progreso de proyecto basado en booleanos del cliente.
- Auditar aislamiento Python/JS/SQL, cookies, red, workers, CSP, origen y secrets.
- Corregir pérdida silenciosa de respuesta en Duel.
- Resolver verificación pública en errores de red.
- Corregir la licencia visible PSF y revisar todos los claims del footer.
- Reconciliar pagos Paddle/Stripe/RevenueCat, idempotencia, entitlements y cancelación.
**Aceptación:** ningún progreso/proyecto/recompensa/certificado se concede por señal no confiable; fallos no se silencian; pagos reproducibles en sandbox.

### Wave 2 — Aprendizaje y profundidad de contenido
- Calibrar cuánto texto, práctica, ejemplos y tiempo necesita cada skill.
- Rediseñar lección como enseñanza guiada, no texto fragmentado.
- Hacer auditoría cognitiva: recuerdo/comprensión/aplicación/análisis/creación.
- Revisar calidad de las explicaciones, distractores, claves y referencias por versión.
- Crear paridad pedagógica ES/EN y revisión de términos técnicos.
- Cerrar release gates actuales antes de abrir nuevas promociones.
- Crear proyectos y laboratorios por track con output real.
**Aceptación:** lección con objetivo, explicación, ejemplo guiado, error típico, actividad y recuperación; cada pregunta con fuente y revisión; no se mide catálogo por el número de ítems.

### Wave 3 — Sistema visual de punta a punta
- Revisión renderizada de las 38 páginas en 5 anchos, 2 idiomas y 2 temas.
- Diferenciar shells de tarea, dashboard, catálogo, documento público y consola admin.
- Unificar navegación, typography, spacing, cards, chart legends, botones, empty/loading/error, modales y focus.
- Corregir desbordes, scroll, keyboard, touch targets, hover-only y safe area.
- Conectar cada screenshot a una maqueta aprobada y guardar diffs.
**Aceptación:** cero desviaciones críticas, a11y revisada, estados completos, performance medido por ruta.

### Wave 4 — IDE/laboratorio que aporte valor
- Workspace por proyecto con multiarchivo.
- Consola, tests y outputs observables.
- Debugging guiado, breakpoints y estado de variables cuando el runtime lo permita.
- Datasets y escenarios reproducibles.
- Plantillas de proyecto y export a GitHub.
- Asignación por nivel, hints y explicación.
- Runtime con aislamiento probado y semantics explícitas.
**Aceptación:** alumno pasa de leer un concepto a crear un artefacto ejecutable y comprobarlo sin poder falsificar el resultado.

### Wave 5 — Gamificación adaptativa
- Motor de misiones con BKT/FSRS/Elo y contexto de ruta.
- Expediciones personales con duración elegida.
- Temporadas temáticas y objetos coleccionables no destructivos.
- Retos cooperativos opcionales.
- Portafolio/skill badges con evidencia.
- Mecanismo de pausa, recuperación y descanso sin pérdida de mastery.
- Métricas contra spam, azar, velocidad e inflación de XP.
**Aceptación:** aumenta práctica deliberada, retención y finalización de proyectos sin subir adivinación, ansiedad, churn por racha ni desigualdad por horas disponibles.

### Wave 6 — Tutor y apoyo pedagógico
- Prompt contextual por disciplina, track y runtime.
- Respuestas ancladas a contenido y fragmentos de fuente.
- Pistas progresivas, modo socrático y ejemplos multilenguaje.
- Visibilidad de incertidumbre, no alucinar y fallback honesto.
- Feedback en pantalla del alumno y análisis de errores.
- Controles privacidad/retención del contenido remitido al modelo.
**Aceptación:** tests de tutor por dominio, idioma, seguridad, grounding y corrección de ejemplos; coste/latencia observables.

### Wave 7 — Lógica comercial y operación
- Único plan registry para precios, productos, entitlements, límites y canales.
- Contrato claro Free/Pro/Pro Max/Creator.
- Auditoría de créditos, expiración, FIFO y promociones.
- Billing: web Paddle, mobile RevenueCat solo al lanzar tiendas, eliminación/aislamiento de Stripe heredado.
- Marketplace/instructores solo con moderación, contrato, payout y soporte reales.
- Soporte, reports, analytics, métricas de cohortes y data lineage.
**Aceptación:** UI y API concuerdan; no hay planes que anuncien derechos no disponibles; conciliación sin pagos duplicados.

### Wave 8 — Legal, privacidad y derechos
- Revisión profesional de Términos, privacidad, refund, desistimiento, DSA, AI Act, EAA, copyright, marcas y certificaciones.
- Mapa de datos/consentimiento/retención/proveedores/transferencias.
- Inventario de derechos por archivo de contenido y arte.
- Consentimiento/granularidad de perfiles públicos y portfolio.
- DPA y contratos con proveedores que realmente procesan datos.
- Protocolo DMCA/notice-and-action, cuentas, moderación, menores/edad y seguridad.
**Aceptación:** cada flujo cumple su texto y el texto describe el sistema real; dictamen y documentación aprobada por profesional.

### Wave 9 — Higiene técnica, simplicidad y observabilidad
- Auditoría de código muerto/doble implementación con call graph.
- Dividir componentes grandes por feature y state machine.
- Eliminar servicios/flags/endpoints de proveedores descartados o marcarlos legacy/deprecated.
- Unificar tipos/API contracts y validación de esquemas.
- Revisar migraciones, down_revision, índices, queries, jobs, scheduler, retries, locks, rate limits, race conditions y backup.
- Tests unitarios/integración/E2E/security/performance/visual.
**Aceptación:** menos duplicación, menos ramas de lógica, no cambiar comportamiento por refactor sin tests contractuales, performance estable.

### Wave 10 — Beta real y liberación
- Cohorte real, entrevistas, observación de tareas, onboarding completion, first lesson completion, week-1 retention, week-4 retention, practice completion, accuracy drift, project completion y tutor usefulness.
- Experimentos con hipótesis, cohortes, guardrails y rollback.
- App stores, builds firmados, IAP, accesibilidad nativa y soporte.
- QA final en staging, migraciones/restore, smoke, seguridad y legal.
- Release único y documento de aceptación con SHA exacto.
**Aceptación:** usuarios completan tareas con éxito, datos de retención/valor reales y puertas técnicas/legal/comerciales aprobadas.

## 19. Rúbrica 10/10 con criterios observables

| Dimensión | Condición de aceptación para declarar 10/10 |
|---|---|
| Primera impresión | Alumno entiende el valor y prueba una experiencia real en menos de 3 minutos. |
| Diseño | Todas las pantallas tienen identidad, densidad, accesibilidad y responsive coherentes; comparación contra referencias aprobadas. |
| Enseñanza | Cada skill tiene explicación suficiente, ejemplo, práctica guiada, recuperación y evaluación de transferencia apropiada a su complejidad. |
| Banco de preguntas | Cada ítem tiene procedencia/licencia/revisión; claves/distractores/factualidad y ES/EN validados. |
| Personalización | Próxima acción explicable con evidencia, objetivo y tiempo del alumno; no solo recomendación opaca. |
| Código práctico | Workspace/labs robustos, tests reproducibles, seguridad aislada y progreso no falsificable. |
| Tutor IA | Contextual, grounded, seguro, multilingüe y útil en todas las áreas curriculares. |
| Gamificación | Motiva sin quitar aprendizaje, con adaptatividad real y control voluntario. |
| Negocio | Planes, precios, checkout, entitlements, cancelación, refund, economía y soporte coherentes. |
| Confianza/legal | Políticas actualizadas, licencias y derechos por artefacto, clasificación regulatoria, proveedores y transferencias revisados. |
| Ingeniería | Tests ejecutados en SHA final, deuda identificada y cerrada por criterio, observabilidad y recuperación verificadas. |
| Valor real | Retención, progreso, calidad y satisfacción observados en una cohorte; no se infieren desde el volumen del catálogo. |

## 20. Brechas nuevas para incorporar al backlog formal

Estas necesidades no deben quedar únicamente en este informe. Hay que añadir filas explícitas al ledger/plan maestro tras reconciliar prioridades y dependencias:
1. **Project integrity:** la señal `passed` del cliente ya no otorga progreso Python/JS; sigue pendiente diseñar verificación fiable o un portfolio explícitamente no verificado.
2. **Tutor domain evaluation:** el contexto multidominio/track/skill/runtime ya está incorporado; siguen pendientes evaluación de exactitud, grounding y resultados por materia.
3. **Duel answer persistence:** el retry idempotente y el bloqueo de avance ya están incorporados; faltan las pruebas reales de pérdida de respuesta contra PostgreSQL/browser.
4. **Public verification error states:** Certificate/Mastery ya diferencian 404 de fallo temporal y permiten retry; pruebas añadidas, no ejecutadas.
5. **Evidence license + timestamp:** el pie de licencia ya está corregido; falta publicar snapshot con SHA/date/fórmula.
6. **Mission personalization:** selección diaria de misiones por evidencia, review queue, objetivos y tiempo elegido; no solo primeras tres plantillas.
7. **Learning design:** lecciones con actividades/checkpoints/resultados observables y duración medida.
8. **Data provenance contract:** trazabilidad por pregunta/lección/imagen/dataset/afirmación pública.
9. **Public report privacy:** scopes, preview, revocation, expiry y snapshot semantics.
10. **Runtime isolation/persistence contract:** origen/credenciales/red, CPU/memoria/tiempo, estado al cambiar runtime y threat tests.
11. **Catalog truth layer:** estado de calidad/release por track y tipo de contenido visible para alumnos.
12. **Push settings hydration:** cargar preferencia real y manejar HTTP error/rollback.
13. **Billing provider consolidation:** Paddle web / RevenueCat mobile cuando proceda; endpoints Stripe legacy segregados.
14. **Migration/documentation head:** una única fuente para Alembic head de rama/master, docs y runbook.
15. **Visual acceptance matrix:** 38 pantallas con snapshots, estados, viewport, ES/EN, claro/oscuro y accesibilidad.
16. **Stats/analytics temporal:** historial de progreso y calidad de aprendizaje por skill, con definiciones.
17. **Marketplace naming/offer:** catálogo de rutas y marketplace de instructores claramente separados.
18. **Blog parser trust boundary:** allowlist de esquema y pruebas sobre contenido real.
19. **Enterprise/Career availability gating:** ocultar páginas de producto que no se ofrecen.
20. **Public status scope:** monitores por componente y texto que no sobregeneralice el health probe.
21. **Economic non-destructive policy:** XP/mastery permanentes, créditos diferenciados y política explícita de vencimiento.
22. **Codebase modularity:** descomponer los componentes de más de 400–500 líneas con contracts/tests.
23. **Content pedagogy mix:** matriz cognitiva por skill y balance de recuerdo/aplicación/debugging/lab.
24. **Evidence and research freshness:** caducidad y revisión periódica de guías oficiales, links, leyes, APIs y precios.

## 21. Lista de pruebas necesarias para confirmar los riesgos

No se han ejecutado en esta auditoría. Deben incorporarse a la fase de pruebas local/staging:
- API: enviar `passed=true` a proyecto Python/JS con código `pass`, código arbitrario o tests que no pasan; confirmar si el servidor avanza.
- API: simular timeout/red en `duelsApi.answer`; confirmar que no aparece siguiente pregunta hasta confirmación.
- Certificados: 404, 500, timeout, DNS, código revocado y vigente; UI debe separar error operativo y estado real.
- Push: preferencias true/false persistidas, primera carga, PATCH 400/500, permiso denegado, unsubscribe.
- Tutor: asks for SQL/network/cybersecurity/cloud/GCP/Azure; el prompt y ejemplo deben corresponder al contexto.
- Runtime: probar `fetch`, WebSocket, imports, acceso same-origin, cookies, IndexedDB, service worker, postMessage y consumo de recursos; verificar aislamiento.
- Checkout: waiver aceptado/no, cancelación, renovación, refund, webhook duplicado/fuera de orden, timeout y confirmación duradera.
- Datos públicos: recomputar catálogo, módulos, preguntas y snapshot contra HEAD y loader; confirmar que Evidence refleja ese SHA y fecha.
- Contenido: factualidad, originalidad, key correctness, distractores, versiones, enlaces, licencia y paridad bilingüe en cada track.
- Migraciones: clean DB → upgrade head; upgrade desde HEAD master → upgrade branch; downgrade por migración y compatibilidad de aplicación.
- Visual: snapshots por cada página, viewport, estado, idioma y tema, sin saltarse rutas de error/empty/loading.
- Admin: intentar cada endpoint con usuario normal, admin sin 2FA, dueño con 2FA, nonce repetido, firma caducada y doble submit.
- Jobs: reinicio de worker, lock concurrente, budget reservations interrumpidas, retries, dead-letter y compensación.
- Offline: enviar respuesta offline, reconectar, duplicar evento y verificar que se aplica exactamente una vez y conserva el orden.
- Datos: comprobar que el informe público es snapshot, expiración/revocación, exposición mínima y no filtra datos no consentidos.

## 22. Conclusión de esta segunda pasada

Hay una base con muchas partes útiles, pero el producto está **descompensado**:
- fuerte en variedad de páginas, motor de aprendizaje y estructura de contenido;
- más débil en profundidad de enseñanza, variedad de práctica interactiva y laboratorios;
- desigual en fidelidad visual de las pantallas;
- incompleto en gamificación adaptativa;
- con riesgos reales en la verificación del trabajo práctico, el tutor multiasignatura y el envío de respuestas en duelos;
- con contradicciones en licencia, términos y documentación de proveedores;
- sin evidencia actual para sostener que todo el contenido esté factual, editorial y legalmente verificado.

No voy a llamar a esto 4/10 como una métrica independiente ni 10/10 como promesa. Lo que sí hay es un camino claro y verificable. Los primeros cierres deben ser integridad del progreso/proyectos, seguridad del sandbox, tutor contextual, persistencia de respuestas, exactitud de información pública y revisión legal; después, profundidad de enseñanza y rediseño renderizado; luego, gamificación adaptativa, IDE y expansión. Solo la fase final podrá declarar aceptación tras pruebas reales en un SHA concreto.


---

## 23. Addendum de cierre de auditoría — estado final de rama al 2026-11-29

Después de guardar esta segunda pasada en GitHub, volví a consultar PR, comparación y Actions.

- PR #489 sigue abierta, draft y sin fusionar.
- HEAD actual del informe y de la rama: `603778aa01fab73e557c17d170382ee47e687d7b`.
- Base `master`: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- 230 commits delante, 0 detrás.
- Diff actual informado por GitHub: 182 archivos, +14.935 / −1.474.
- Run `46218188775`, disparado sobre el HEAD actual, concluyó failure. Los jobs `backend`, `frontend`, `e2e` y `android` terminaron con `runner_id=0`, `steps=[]` y sin comandos ejecutados. Es un bloqueo de asignación de runner, no evidencia de tests fallidos ni de tests superados.

### Inventario exacto de páginas y estilos

El árbol contiene 38 entradas `.tsx` bajo `frontend/src/pages/`. Se identificaron 31 archivos de estilo `.module.css` emparejados por nombre, además de `LandingScreen.css`. Siete entradas no tienen una hoja de estilo propia con el mismo nombre:
- `AdminScreen.tsx` (delegación al Command Center)
- `ForgotPasswordPage.tsx`
- `ResetPasswordPage.tsx`
- `VerifyEmailPage.tsx`
- `marketing/CareerPage.tsx`
- `marketing/EnterprisePage.tsx`
- `marketing/blogMarkdown.tsx` (utilidad de renderizado, no página de layout independiente)

Esto no es automáticamente una deficiencia: algunas reutilizan componentes/estilos compartidos y otras no son páginas visuales autónomas. Sí significa que la comparación visual debe seguir el árbol real renderizado, no asumir que cada ruta tiene un CSS de página.

El árbol contiene además 103 componentes React TSX; 80 tienen un `.module.css` emparejado, y 23 no lo tienen. Muchos son iconos, helpers, charts, primitives o componentes de composición, por lo que tampoco se deben marcar como deuda sin revisar su implementación y estilos heredados.

### Alcance de lo realmente inspeccionado

- 38/38 entradas de página TSX enumeradas e inspeccionadas a nivel de código.
- Inventario de hojas de estilo de página y componentes emparejados.
- Flujo principal de alumno recorrido por código: onboarding, catálogo/ruta, lección, práctica/quiz, readiness, simulacro/examen, proyecto, cartera/perfil, social y verificación pública.
- Componentes y servicios críticos relacionados con proyectos, sandbox, tutor, gamificación, economía, billing, contenido, salud/estado y cargas de fondo leídos selectivamente.
- Documentos rectores e informes históricos comparados contra la rama, con contradicciones añadidas a este registro.
- No se ha leído todavía cada línea de los 5.432 blobs del árbol (incluidos los 103 componentes, 37 endpoints, 265 archivos backend de tests, 293 frontend tests y 67 specs E2E en su totalidad).
- No se ha renderizado cada ruta ni ejecutado Playwright/Vitest/Pytest/pentest; no hay runner asignado y el entorno local no se ha usado en este corte.

La conclusión y el plan de las secciones 10–22 son una auditoría profunda de producto y código con evidencia estática, no una certificación exhaustiva de todas las líneas ni una aceptación de release.


---

## 24. Ampliación estratégica y corrección del snapshot vivo — 2026-11-29

### 24.1 Snapshot vivo corregido

La sección 23 conserva el corte anterior 603778a…. Después de ese corte, GitHub muestra un HEAD posterior. Para evitar que el informe histórico se interprete como estado actual, el corte vigente al añadir esta sección queda corregido así:

| Dato | Valor consultado |
|---|---|
| PR | #489 |
| Estado | abierta, draft, no fusionada |
| Rama | feat/whetzy-clean-transform-2026-11-28 |
| HEAD | 8916acd102f73ad62ccc844940f724eed7de9f38 |
| Base/master | ea3e11b59f472bb0e8842dd56ab1f740af5a4855 |
| Divergencia | 231 commits delante, 0 detrás |
| Archivos del diff | 182 |
| Adiciones / eliminaciones | +14.976 / −1.474 |
| Último run inspeccionado para el HEAD | 46218283116 |
| Jobs | backend, frontend, e2e, android |
| Resultado | los cuatro terminaron failure antes de ejecutar steps; el campo steps no trae pasos ejecutados |

La evidencia confirma una interrupción de infraestructura/runner anterior a las suites. No demuestra que el código pase ni que falle. No se repite un retry idéntico sin diagnóstico. master y producción permanecen fuera del alcance.

### 24.2 Nuevo plan integral de transformación

Se creó docs/WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md. Es la especificación estratégica completa de 12 oleadas y amplía este informe con:
- experiencia de usuario de principio a fin;
- modelo de enseñanza centrado en explicación, ejemplos y transferencia;
- pasaporte de procedencia por pregunta, lección, ejemplo, imagen y dataset;
- Whetzy Atlas, misiones adaptativas, gremios voluntarios y recompensas no destructivas;
- tutor contextual por disciplina y runtime;
- evolución browser-first del playground;
- planes, billing, créditos, marketplace y operación;
- seguridad, observabilidad, privacidad, derechos, accesibilidad y soporte;
- análisis por las 38 entradas de página;
- definición de DONE, rúbrica 10/10 y gates de release.

El documento no crea una fuente paralela de estado: las filas, los IDs y la evidencia continúan en docs/AUTONOMOUS_STATE.md. No se asignaron identificadores nuevos ni se cambió el estado de ninguna serie. La transformación estratégica no marca trabajo como implementado.

### 24.3 Investigación externa añadida

La revisión de competidores se actualizó con páginas oficiales consultadas el 2026-11-29:
- Boot.dev documenta escritura de código, debugging, entrevistas, práctica personalizada y spaced repetition.
- DataCamp muestra proyectos completos, portfolios y certificaciones basadas en competencias.
- Exercism documenta análisis automatizado y mentoría humana.
- Brilliant describe Koji como tutor contextual que guía sin entregar directamente la respuesta.
- Khan Academy muestra un dashboard con mastery, misiones y learning queue.
- Duolingo permite optar por no participar en determinadas funciones sociales.

La conclusión no es copiar un competidor: Whetzy debe combinar clase técnica profunda, proyecto verificable, evidencia de dominio y adaptación explicable.

### 24.4 Actualización normativa sobre regulación

El plan usa el calendario del AI Act consultado el 2026-11-29: la mayor parte del Reglamento aplica desde el 2026-08-02; las disposiciones para sistemas de alto riesgo de Annex III tienen la fecha revisada del 2027-12-02. El uso educativo debe clasificarse por finalidad prevista; no todo tutor IA es automáticamente alto riesgo.

La European Accessibility Act contempla servicios de e-commerce y determinadas categorías; la Directiva contiene una exención para microempresas que prestan servicios. La aplicabilidad de Whetzy depende de entidad, tamaño, servicio, canal y transposición nacional. Se establece WCAG 2.2 AA como objetivo de calidad, sin presentarlo como sustituto de una evaluación legal.

La excepción al desistimiento de contenido digital requiere revisar conjuntamente consentimiento expreso previo, reconocimiento de pérdida del derecho y confirmación durable. La redacción actual debe revisarse por profesional.

### 24.5 Alcance y honestidad

Esta actualización es documental y de investigación. No se renderizaron las 38 páginas, no se ejecutaron tests, no se hizo pentest, no se validó todo el contenido y no hubo revisión jurídica profesional. El plan transforma esos huecos en requisitos y criterios de aceptación; no los convierte en resultados ya obtenidos.


---

## 25. Reconciliación de hallazgos con el primer lote de implementación — 2026-11-29

Se ha empezado a corregir varios problemas P0/P1 detectados por la auditoría. El estado correcto es **implementado en la rama, pendiente de validación**, no resuelto a efectos de release.

| Hallazgo de auditoría | Trabajo incorporado | Qué falta |
|---|---|---|
| Proyecto Python/JS aceptaba el booleano del navegador | Endpoint ignora la señal client-side; guarda código y no avanza; UI explica diferencia entre local y verificado | Ejecutar tests backend/frontend/E2E y decidir estrategia trusted verification browser-first |
| Duel podía continuar tras error de red | Persistencia confirmada, retry idempotente y 409 para opción distinta | Probar carrera real, pérdida post-commit, reconexión y suite |
| Preferencia Push podía ser falsa | GET de preferencia persistida, hydration, ACK y manejo de suscripción | Pruebas de permiso denegado, backend caído, multi-device y E2E |
| Certificado/informe confundían errores temporales con ausencia | 404 mantiene mensaje neutro; fallo operativo muestra indisponibilidad y retry | Probar 404, 5xx, timeout y render |
| Tutor imponía Python en otras materias | Contexto por track/módulo/skill/tipo y reglas por runtime; escalada por errores sin lenguaje universal | Suite por disciplinas y revisión de calidad/grounding |
| Evidence mostraba fecha antigua y licencia no correspondiente | Fecha fija retirada; contenido original CC BY-NC-ND 4.0 y terceros con licencia propia | Regenerar snapshot final, check_docs y revisión visual |
| Status podía sugerir cobertura más amplia | Copy delimita API + DB y enumera probes no incluidos | Render y pruebas de copy |
| Lecciones “muchas preguntas, poca explicación” | Nuevo auditor read-only de extensión, ejemplos, fuentes, bilingüismo, densidad y preguntas/skill | Ejecutar inventario y revisar muestras con editor y experto técnico |
| Misiones diarias estáticas | Primera composición adaptativa por FSRS, BKT/práctica y track; repaso solo suma con evento real de due review | Pruebas, foco de skill, motivo visible, duración y alternativa equivalente |

La documentación conserva los hallazgos originales como evidencia del estado auditado. Esta tabla registra remediación parcial posterior; no elimina el riesgo hasta completar validación.

**Sin ejecución de pruebas en esta tanda.** No se ha renderizado el producto, no se ha hecho pentest, no se ha validado todo el contenido ni se ha revisado legalmente con profesional.

---

## Addendum 2026-11-29 — evolución cognitiva del motor

Se añade Whetzy Cognitive Engine como arquitectura objetivo, documentada en [WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md](WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md).

La oportunidad es diferenciar conocimiento conceptual, retención, recuperación autónoma, aplicación y transferencia, incorporando incertidumbre explícita y explicaciones por recomendación. La arquitectura coordina siete responsabilidades: Cognitive State, Memory & Forgetting, Psychometric Intelligence, Skill Graph & Transfer, Adaptive Decision Intelligence, Learning Experimentation y Explainability & Readiness.

**Estado honesto:** diseño documental; no hay implementación WCE acreditada, shadow mode activo, experimentos causales ni superioridad demostrada. BKT/FSRS/Elo/IRT continúan como baseline. No se debe reemplazar ni alterar el motor actual hasta completar C0–C10 y los gates correspondientes.

### Riesgos adicionales que pasan al registro de diseño
- Doble contabilización entre conocimiento, memoria y rendimiento si se fusionan scores sin un modelo explícito.
- Calibración IRT/Elo insuficiente o sesgo diferencial ES/EN.
- Inferencias de transferencia sin tareas nuevas.
- Recomendaciones adaptativas no explicables o que optimicen engagement en vez de aprendizaje.
- Afirmaciones causales basadas en datos observacionales.
- Uso de señales personales sin base jurídica, minimización, retención y gobernanza adecuadas.

### Próximo paso
C0: auditoría de solo lectura del motor actual, contratos, parámetros, persistencia, observaciones, callers, tests y vectores de referencia. No se crean migraciones ni filas nuevas del ledger hasta reconciliar el solapamiento con las series 32, 51, 55 y el sistema Evidence.

## Último corte de GitHub — 2026-11-29 (antes de este addendum)

PR #489 abierta, draft, no fusionada, mergeable=true. HEAD observado 93c367c1c1d8ff91b525facbf09f2ff9985aa472; 401 commits ahead / 0 behind; 252 archivos, +19.831 / -1.981. Run 46229082910: android, frontend, e2e y backend terminaron con steps=null; no se ejecutó código de pruebas. No se cuenta como PASS ni como fallo funcional. El commit documental siguiente avanzará el HEAD; este bloque conserva el corte exacto de consulta.

## Nuevo hallazgo prioritario — validez de métricas BKT/IRT (2026-11-29)

La inspección de C0 detectó una posible incoherencia entre el predictor productivo y el evaluador offline:
- El quiz carga parámetros BKT por skill y puede usar guessing por formato de pregunta.
- offline_eval.bkt_prediction crea BKTModel() con parámetros por defecto; no carga SkillBKTParams ni usa el guessing efectivo por pregunta.
- academic.calibration utiliza ese evaluador para mostrar métricas BKT. Los tests actuales verifican conteos/exclusiones, pero no equivalencia matemática con el predictor productivo.

Esto no prueba corrupción de progreso; sí invalida asumir que la métrica BKT offline representa exactamente el modelo servido. Antes de usarla como baseline científico o criterio de superioridad, hay que versionar/snapshotear la probabilidad prevista al responder y añadir pruebas de equivalencia. Los datos históricos sin snapshot exacto deben etiquetarse como aproximados.

Además, placement usa 3PL/EAP y Thompson, pero la dificultad se deriva del Elo de la pregunta; discriminación/guessing tienen defaults en el modelo Question, y la herramienta JMLE offline no persiste parámetros. La implementación no equivale todavía a calibración IRT empírica en producción.

**Prioridad:** gate de medición previo a shadow evaluation de WCE. Remediación mediante tarea de integridad del baseline, sin alterar fórmulas productivas hasta tener pruebas y revisión.

## Brecha estructural adicional — grafo de skills (2026-11-29)

El modelo SQL observado organiza Track → Module → Skill → Question. Skill solo tiene module_id/domain_id; no existe una relación explícita skill-to-skill en los modelos inspeccionados. Los módulos se desbloquean en secuencia por promedio p_known y umbral. Esto no es un Skill Graph con prerrequisitos cruzados ni transferencia entre disciplinas. WCE debe construirlo con procedencia/revisión por arista y conservar el baseline hasta validar la nueva política.

La evidencia de proyectos tampoco se vincula hoy directamente a skills ni a rúbricas de transferencia. Estas dos capacidades son brechas reales, no funcionalidades que deban darse por implementadas.

## Brecha de medición de autonomía y asistencia — 2026-11-29

Response no registra pistas, ayuda solicitada, solution reveal ni vínculo con una explicación del tutor. ExplainRequest usa question_id, mode e historial, pero no session_id/response_id. El uso del tutor puede observarse de forma agregada, no atribuirse de manera autoritativa a una respuesta concreta. response_time_ms llega desde el cliente y no debe tratarse como señal fiable por sí sola. WCE necesita un contrato mínimo de eventos de asistencia/autonomía con privacidad, minimización y exportación/borrado, sin penalizar el uso pedagógico del tutor.



## Ampliación de auditoría: cobertura D01–D15 — 2026-11-29

Se incorpora el catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` para comprobar quince áreas que suelen quedar fuera de una auditoría centrada solo en funcionalidades: conocimiento longitudinal; inteligencia curricular; simulación profesional; escenarios reales; pasaporte de competencias; investigación científica; aprendizaje social; inteligencia profesional; gobernanza de IA; interoperabilidad; economía unitaria; resiliencia; antiabuso; accesibilidad; e inteligencia de producto.

**Estado inicial de esta ampliación: PENDIENTE DE RECONCILIACIÓN INDIVIDUAL.** No se etiquetan las quince áreas como gaps confirmados. Hay capacidades parciales y superficies existentes; cada una debe contrastarse con código, consumidores, contratos, UX, tests y operación. Se evitará duplicar módulos o tareas que ya estén en el ledger.

### Registro de auditoría obligatorio

Para cada D01–D15, el siguiente pase debe registrar: (a) archivos y símbolos concretos; (b) endpoints y consumidores; (c) datos y migraciones; (d) flujos visibles y estados vacíos/error; (e) tests existentes y resultados realmente ejecutados; (f) riesgos de seguridad y privacidad; (g) licencias y proveedores; (h) métricas de éxito; (i) fila de ledger y dependencia; (j) decisión conservar/completar/implementar/diferir/descartar.

### Riesgos de falsa completitud que se añaden al registro

- Un simulador no equivale a entorno profesional seguro y reproducible.
- Un badge no equivale a una credencial verificable ni acredita una competencia sin rúbrica y evidencia.
- Un perfil cognitivo no debe convertirse en diagnóstico psicológico ni exponer inferencias como hechos.
- Analítica de uso no demuestra causalidad pedagógica ni debe capturar código, mensajes o PII por defecto.
- Un estándar implementado parcialmente no equivale a conformidad o interoperabilidad certificada.
- Una suite escrita o un workflow sin runner no demuestra calidad ejecutada.
- Un panel financiero no demuestra conciliación contable ni rentabilidad.
- Una auditoría automatizada de accesibilidad no sustituye pruebas manuales con tecnologías de asistencia.

El catálogo no modifica el dictamen previo ni asigna un porcentaje global nuevo. Los gaps confirmados se incorporarán al ledger solo después de comprobar que no existe ya una fila que los cubra.



## C0 — evidencias de implementación y brechas confirmadas en código (2026-11-29)

La segunda auditoría estática de C0 confirma estos puntos en la rama:

| Área | Evidencia inspeccionada | Resultado / decisión |
|---|---|---|
| BKT production/offline | `services/quiz.py`, `engine/bkt_params.py`, `models/bkt.py`, `ml/offline_eval.py`, `models/session.py` | Producción usa params por skill y guessing por pregunta; offline usa BKT defaults. `refresh_bkt_params.py` deriva priors desde contenido, no calibra con respuestas; no se encontró pipeline de promoción de parámetros calibrados. Métrica BKT offline no es baseline exacto hasta registrar parámetros/predicción efectivos y probar equivalencia. |
| Versionado de parámetros | `SkillBKTParams`, `Response` | Hay source/updated_at y snapshots de estado, pero no versión inmutable ni snapshot de params por respuesta. Replay histórico limitado. |
| IRT | `ml/irt_calibration.py`, `services/placement.py`, `engine/placement.py`, `models/content.py` | JMLE devuelve resultados offline; no se encontró promoción a DB. Runtime usa Elo para dificultad y Question a/c; Fisher de selección ignora guessing (2PL). No afirmar calibración IRT productiva. |
| Ayuda/tutor | `schemas/session.py`, `models/session.py`, `endpoints/tutor.py`, `services/ai/telemetry.py` | No hay vínculo tutor↔respuesta, ni señales de hint/solution reveal. No se puede inferir autonomía por ausencia de logs. |
| Tiempo | `QuizAnswerRequest`, `quiz.py`, `placement.py` | response_time_ms viene del cliente y participa en el grade FSRS; clasificar como client-reported, no como tiempo autoritativo. |
| Skill Graph | `models/content.py::Skill`, `quiz.py::_module_unlock_decision` | Hay Track→Module→Skill/Domain y unlock secuencial por promedio; no hay aristas explícitas skill-to-skill en el modelo inspeccionado. |
| Proyectos | `models/project.py`, `endpoints/project.py` | Proyecto asociado a track; no mapping directo proyecto/paso→skill ni rúbrica de transferencia. SQL verificado en servidor; Python/JS del navegador no son evidencia autoritativa. |
| Derechos de datos | `services/data_export.py`, `services/account_deletion.py`, tests integration/unit | Existen mecanismos de exportación y borrado con clasificación de tablas y periodo de gracia; WCE debe integrarse, no duplicarlos. |

### Orden obligatorio antes de C1/C2 y nuevas migraciones

1. Corregir la semántica de la evaluación BKT y conservar evidencia histórica aproximada separada de evidencia exacta.
2. Definir contratos/versionado para parámetros y predicciones, incluyendo question version, model version, effective guessing y fuente de parámetros.
3. Diseñar el evento mínimo de asistencia/autonomía con privacidad, retención, exportación y borrado.
4. Definir política de tiempo de respuesta fiable, sin usar el dato cliente como verdad psicométrica.
5. Completar inventario de consumidores y replay de estados históricos.
6. Especificar Skill Graph y evidencia de proyectos con mappings/rúbricas, sin otorgar credenciales todavía.

Los tests mencionados existen en el repositorio, pero no se ejecutaron en esta auditoría. El run más reciente del HEAD inspeccionado carece de steps; por tanto no hay PASS. No se asigna porcentaje global ni se cambia el ledger por esta documentación.


## C0 — consumidores secundarios y diseño de contratos — 2026-11-29

Se completó una pasada adicional de búsqueda de consumidores:
- `academic.py` usa `Response.expected_p` para discrepancia agregada por pregunta; ese campo es Elo expected score, no BKT.
- `offline_eval.py` y `engine_metrics.py` llaman a `bkt_prediction` basada en BKT defaults. `simulator.py` y `scripts/calibration_curve.py` generan datos sintéticos, que no deben confundirse con validación en alumnos reales.
- `activity.py` usa `response_time_ms` como tiempo respondiendo, con un tope de 300.000 ms. La propia definición lo separa de tiempo total de estudio; la fuente sigue siendo el cliente.
- `LLMCall` no guarda user_id ni texto deliberadamente por privacidad; `TutorUsage` agrega por usuario/día. No debe añadirse una correlación de tutor a respuesta sin una decisión explícita de minimización y privacidad.
- Exportación y borrado tienen clasificación exhaustiva de tablas y tests; WCE debe integrarse en esos mecanismos, no crear un ciclo paralelo.

La especificación lógica de evidencia y asistencia/autonomía queda en WCE §§26.1–26.4. Sigue sin autorizar DDL. Los históricos no reconstruibles deben etiquetarse como approximate/unknown; la ausencia de evento no demuestra independencia; usar el tutor no puede penalizar al alumno. El tiempo cliente no debe usarse como señal psicométrica/antifraude autoritativa.


### Confirmación frontend de C0

La UI inicia el reloj de pregunta con `Date.now()` en `QuizScreen.tsx` y `api.ts::quiz.answer` envía `response_time_ms` calculado en cliente. `api.ts::tutor.explain` envía solo question_id/mode, sin session_id/response_id. `ProjectScreen.tsx` distingue Python/JS local no verificado; el endpoint solo establece verified para SQL server-side. Los E2E del tutor mockean la red. Detalle y límites en WCE §27. No se debe presentar la UI ni los mocks como prueba de persistencia o autonomía.


### Corrección acotada de BKT — 2026-11-29

Se implementó en rama una mejora compatible: `BKTModel.predict_correct(state, p_guess=None)` ahora permite el override por ítem y valida su rango; `offline_eval.bkt_prediction` acepta `SkillParams` y `p_guess` explícitos. Se añadieron tests unitarios. El evaluador histórico de DB sigue etiquetado como aproximado y no se cambió para no inventar snapshots inexistentes. No hay migración ni cambio de producción. **Validación pendiente:** CI sin steps y tests no ejecutados.


## Addendum — reconciliación de gaps y evidencia (2026-11-29)

La orden ampliada de producto se divide en criterios e invariantes existentes, sin reemplazar el roadmap. PRODUCT_INVARIANTS.md mapea reglas a código y aceptación; UX_ACCEPTANCE_GATES.md convierte journeys, responsive, WCAG 2.2 AA y rendimiento en criterios comprobables; TECHNICAL_DEBT_REGISTER_2026-11-29.md enumera brechas con severidad/owner/dependencia y aceptación.

Gaps que siguen abiertos o no verificados:
- CI no ha ejecutado steps en los últimos runs observados; la causa raíz externa todavía no está demostrada.
- PostgreSQL fresh/upgrade/downgrade/re-upgrade para la cadena de 91 revisiones pendiente.
- BKT productivo requiere muestra real elegible y promoción controlada; los datos sintéticos no son resultados de alumnos.
- CAT replay es coherente con pool congelado, pero no demuestra exhaustividad de la consulta viva.
- Export/purge/retención y auditoría admin requieren ejecutar pruebas y cerrar plazo legal del evento mínimo.
- El nuevo timeout del cliente tiene tests escritos/no ejecutados; no demuestra límites server-side de DB/job/provider.
- La conformidad WCAG completa, rendimiento actual y UX research real no están acreditados; H.9/H.10 siguen como dependencias cuando aplique.

No crear un gap nuevo si existe una fila equivalente en el ledger; registrar solo brechas no cubiertas tras cotejo de código, tests y PR.


## Addendum de reconciliación de Oleada 1 — verificación pública, duelos y licencias — 2026-11-30

Corte estático: rama `feat/whetzy-clean-transform-2026-11-28`, HEAD de partida `dd8c139072c78104bb3c4524870c3b2ece146f80`.

- **Certificado público:** `CertificateScreen` distingue 404 tipado de indisponibilidad temporal, conserva anti-enumeración y ofrece reintento. El test anterior exigía erróneamente que un 500 se mostrara como «no encontrado» y usaba un `Error` genérico para simular 404; se actualiza para modelar `ApiError(404)` y `ApiError(503)`.
- **Informe de dominio:** `MasteryReportScreen` ya aplica el mismo contrato 404 vs. indisponibilidad y retry. Se añade regresión para fallo temporal seguido de éxito.
- **Duelo:** `handleAnswer` conserva la opción en memoria, muestra el error localizado y no permite avanzar sin `feedback` del servidor. `answer_duel` bloquea la fila, repite el resultado almacenado para la misma selección y rechaza una alternativa con 409. Se añade prueba que exige el mismo `question_id` y `selected_index` en el reintento, y que no permite «Siguiente» antes de la confirmación.
- **Licencias de Evidence:** el código actual usa `contentLicense`, no la antigua etiqueta PSF. El pie dice que el software es propietario, el contenido original es CC BY-NC-ND 4.0 y cada material de terceros conserva su licencia. La deuda restante es de lineage: fecha/SHA y método del snapshot del catálogo aún no se muestran.
- **Estado de validación:** las pruebas añadidas/modificadas son fuente escrita, no ejecución. No se declaran PASS, WCAG ni aceptación visual. CI/runner y prueba real E2E siguen siendo gates pendientes.


## Addendum — Oleada 4: sandbox y proyectos, reconciliación del contrato — 2026-11-30

- La afirmación histórica de que el endpoint aceptaba `passed=true` y avanzaba Python/JS queda supersedida: en el HEAD actual `StepSubmitRequest.passed` es compatibilidad no confiable; `submit_step` ignora el booleano para Python/JS, persiste código y devuelve `server_verification_unavailable` sin incrementar `current_step`, sin completar y con `verified=false`. SQL mantiene verificación server-side mediante `check_sql_async`.
- El frontend muestra la ejecución Python/JS como resultado local no verificado; no debe generar créditos ni credenciales de dominio. El paso siguiente queda bloqueado hasta que exista una vía de verificación confiable; esto es una limitación de producto visible, no un fallo de seguridad en el estado actual.
- El runtime JS ahora se entrega desde `/js-worker.js`, con CSP de respuesta y resultados por `MessagePort`; se retira la afirmación obsoleta de que el runtime activo usa Blob Worker.
- SQL y Pyodide conservan CSP para assets same-origin, porque necesitan cargar sus runtimes/WASM. No se afirma un sandbox de seguridad fuerte: CSP/import restrictions reducen superficie, pero no equivalen a aislamiento de VM.
- `backend/tests/test_project_endpoints.py` cubre el intento de falsificar `passed=true`; el nuevo E2E del Worker cubre CSP/red/import/worker hijo y spoof de mensaje. Todas estas pruebas siguen escritas/no ejecutadas en esta rama.


## Addendum de revalidación — Markdown, Perfil, Tutor y rails — 2026-11-30

- **Markdown:** el parser de artículos convertía directamente destinos del contenido en `href`; ahora solo admite `http:`, `https:`, `mailto:` y `tel:`. Rechaza URLs scheme-relative y elimina controles ASCII en la validación para bloquear variantes ofuscadas de `javascript:`. Destino rechazado conserva el texto del enlace como texto plano. Enlaces externos usan `rel="noopener noreferrer"`.
- **Regresiones:** se añaden casos para `javascript:`, `data:`, `vbscript:`, esquema con salto de línea, URL `//host` y enlaces legítimos mailto/tel. Test source escrito, no ejecutado.
- **Perfil / Push:** la lectura actual contradice el finding histórico de inicialización en `true`: comienza `false/loading`, consulta el servidor y solo permite cambiar después de leer; la baja remota precede al cambio de preferencia. Tests existentes verifican fallo y orden. Sigue pendiente E2E multi-dispositivo/revocación de permisos.
- **Tutor:** el prompt actual es multi-dominio, resuelve jerarquía Track/Module/Skill, aplica reglas por runtime y el endpoint bloquea banco reservado/examen en curso. El diagnóstico «Python e ingeniería IA únicamente» queda obsoleto; permanece pendiente una evaluación cuantitativa independiente por disciplina y resultados reales.
- **Pagos:** Stripe es legacy y está desactivado por defecto; no equivale a rail activo. No se inspeccionaron variables de producción ni se hicieron operaciones externas.


### Addendum de precisión — hallazgos históricos supersedidos, 2026-11-30

Las frases originales de las secciones 14.3, 14.6 y 20 se conservan como registro del primer teardown, pero sus afirmaciones de defecto no deben leerse como estado actual cuando contradicen la implementación revisada:

- El tutor ya no tiene una identidad fija de Python/IA: el prompt es multidominio, recibe Track/Module/Skill y añade reglas por runtime. La brecha actual es evaluación factual/grounding por disciplina.
- El control Push ya no parte de `true`; carga la preferencia desde el servidor antes de habilitar la interacción y maneja el fallo de baja sin mentir al usuario.
- Stripe se conserva como código heredado, pero la ruta está desactivada por defecto. El estado productivo no fue inspeccionado.
- Los flujos de Duel, Certificate y Mastery incorporaron persistencia confirmada/retry e indisponibilidad separada de 404; siguen sin pruebas ejecutadas en el SHA de release.


## Addendum de trazabilidad de Evidence — 2026-11-30

- El build ya publica tres metadatos separados en `<head>`: `whetzy-build` (commit de código), `whetzy-content-tree` (Git tree SHA de `content/`) y `whetzy-content-updated-at` (fecha ISO del último commit que tocó el árbol de contenido). Un checkout con cambios en `content/` marca el tree SHA con `-dirty`; si no hay metadatos Git, la UI muestra "no disponible" en vez de inventar una fecha.
- `/evidence` presenta esos campos por separado y aclara que la página explica el método/límites, pero no publica un contador de catálogo. El hash del árbol identifica los archivos incluidos; no demuestra su exactitud, licencia compatible ni calidad pedagógica.
- El método sigue sin ser una auditoría de datos: Track30 permanece NO_GO y la validación del contenido requiere las revisiones independientes ya descritas. Tests de metadatos escritos, no ejecutados.
