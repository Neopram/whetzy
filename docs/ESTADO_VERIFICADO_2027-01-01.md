# Whetzy — estado verificado y sincronización documental

> **Corte:** 2027-01-01 (UTC) · **Base examinada:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` · **Último commit de master observado:** 2026-11-19.
>
> Este documento registra una comprobación de solo lectura del árbol GitHub, los checks y los PR visibles en la fecha indicada. **No sustituye** el ledger ni convierte código existente en trabajo probado. No se ejecutó localmente la suite ni se inspeccionó la base de datos o la configuración de producción. Las comprobaciones de ramas/PR se identifican por SHA.

## 1. Dictamen

Whetzy tiene una base de producto extensa y varias áreas principales implementadas: aplicación web, backend, motor adaptativo, aprendizaje bilingüe, preguntas y lecciones, tutor IA, ejecución de código, certificaciones, progreso y gamificación.

**No está listo para declararse terminado ni para un lanzamiento comercial amplio.** El estado actual exige estabilizar primero el camino que ya existe: integración de ramas, CI, aislamiento del runtime, seguridad, pagos, contenido y evidencia operacional.

No se publica un porcentaje global. Mezclar presencia de código, pruebas satisfactorias y operación real produciría una cifra engañosa. La regla de estado es:

- **IMPLEMENTED:** el código o la configuración aparecen en el repositorio.
- **TESTED:** existe una ejecución identificable y satisfactoria en el SHA concreto.
- **MERGED:** el cambio forma parte de `master`.
- **VERIFIED IN PRODUCTION:** el comportamiento se observó en el entorno real.

Una categoría no sube automáticamente de nivel por tener muchos archivos o tests.

## 2. Base de código y cifras que sí se han vuelto a comprobar

La lectura del árbol de `master` y de `content/curriculum/tracks.json` confirma:

| Indicador | Recuento observado |
|---|---:|
| Archivos en el árbol Git | 4.966 |
| Archivos Python bajo `backend/` | 536 |
| Archivos de código bajo `frontend/src/` | 506 |
| Archivos de tests Python | 262 |
| Archivos de tests frontend | 357 |
| Migraciones Alembic | 79 |
| Tracks definidos en `tracks.json` | 35 |
| Módulos definidos | 224 |
| IDs de skill distintos en `tracks.json` | 963 |
| Ficheros JSON de preguntas | 431 |
| Ficheros JSON de lecciones | 963 |
| Ficheros JSON de glosario | 35 |

Los recuentos de ficheros JSON **no equivalen** al número de preguntas, lecciones o términos dentro de esos ficheros. La cifra de 963 se refiere a IDs de skill distintos, no a una medición de calidad pedagógica.

El manifiesto `scripts/metas_catalogo.json` conserva 45 filas de catálogo: 24 tracks construidos, 2 en cuarentena y 19 planificados; además, las certificaciones están modeladas como tracks. El código de currículo actual contiene 35 tracks: 24 tracks de aprendizaje construidos y 11 de certificación.

### Cifras que todavía requieren recálculo completo

El ledger y el catálogo aún muestran el último bloque de cifras documentado (14.021 preguntas, 912 lecciones y 1.335 términos de glosario, con medición declarada de 2026-10-16). No se vuelven a presentar aquí como recuentos actuales, porque en esta revisión no se ejecutó `scripts/project_snapshot.py`, `scripts/catalog_coverage.py` ni `scripts/check_docs.py`.

**Discrepancia confirmada:** los 912 skills publicados en documentos antiguos no coinciden con los 963 IDs distintos que hay ahora en `tracks.json`. La página de catálogo también declaraba 211 cursos/módulos; se ha actualizado `CATALOG_COURSES` a 224, el total de módulos del árbol actual. Antes de modificar el resto de cifras canónicas, ejecutar en un checkout limpio:

```bash
python scripts/project_snapshot.py
python scripts/catalog_coverage.py --json
python scripts/check_docs.py
python scripts/ledger.py check
```

Después deben sincronizarse, con esa salida, `docs/AUTONOMOUS_STATE.md`, las cifras de preguntas/lecciones/glosario de `docs/CATALOGO_MAESTRO.md` y `docs/ARCHITECTURE.md`, y cualquier cifra pública vigilada por `check_docs.py`. Las cifras estructurales ya actualizadas son tracks, módulos/cursos y skills. No copiar estimaciones ni inferir recuentos a partir del número de archivos.

## 3. Estado actual de CI y PR

### `master`

El último SHA de `master` observado es `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`. El workflow de CI **sí recibe runners y ejecuta los jobs**; ya no es correcto describir el problema actual como `runner_id: 0` o como una caída de Actions sin ejecución.

Ejecución programada del 2027-01-01: [run 53137407091](https://github.com/Neopram/whetzy/actions/runs/53137407091).

| Job | Resultado | Paso que falla |
|---|---|---|
| Backend | FAIL | `Dependency audit (pip-audit)` |
| Frontend | FAIL | `Dependency audit (npm audit)` |
| E2E | FAIL | `Run E2E tests` |
| Android | FAIL | `Assemble debug APK` |

La ejecución anterior del 2026-12-31 (run [52960538648](https://github.com/Neopram/whetzy/actions/runs/52960538648)) también terminó con los cuatro jobs en fallo. La causa concreta de cada error debe leerse en sus logs; no debe sustituirse por la hipótesis antigua de falta de runners.

### Ramas con trabajo no integrado

| PR | Estado observado al corte | Evidencia y decisión |
|---|---|---|
| [#522](https://github.com/Neopram/whetzy/pull/522) — estabilización CI, dependencias, backend y Android | Abierto, no fusionado | En el SHA `7a690b117f69fe5f09015a744d2a6bc88fe9ea1f`, los cinco checks (backend, frontend, E2E, Android y Cloudflare Pages) constan como success el 2026-12-26. Es la base de estabilización mejor validada. |
| [#523](https://github.com/Neopram/whetzy/pull/523) — seguridad de IP y webhooks de pagos | Draft, no fusionado | En el SHA `768dec68240deb6b8635906f451e82ea7503d403`, cuatro checks pasan y backend falla. Debe corregirse y volver a validar el SHA final. |
| [#516](https://github.com/Neopram/whetzy/pull/516) — candidato de integración unificada | Draft, no validado para producción | Declara 647 archivos modificados y requiere validación completa en su SHA exacto: CI, backend, frontend, Android, PostgreSQL limpio, migraciones y E2E. No integrar por volumen ni por la cantidad de commits. |

El éxito de #522 **no convierte** a `master` en verde: es evidencia del SHA del PR, no del SHA de producción. #523 y #516 tampoco se consideran integrados.

## 4. Bloqueos de producto y lanzamiento

### P0 — no abrir el runtime a código no confiable todavía

[Issue #492](https://github.com/Neopram/whetzy/issues/492) sigue abierto. El riesgo es que un Worker del mismo origen pueda acceder a IndexedDB o CacheStorage de la aplicación. La aceptación exige demostrar aislamiento real, canal de mensajes no falsificable, límites de recursos, cancelación y recuperación en navegadores reales (Chromium, Firefox y WebKit), sobre el SHA candidato. Una prueba unitaria simulada no cierra este riesgo.

### Seguridad, sesiones y pagos

La auditoría de seguridad detallada tiene fecha 2026-11-02. Parte del trabajo posterior aparece en #522 y #523, pero no se ha fusionado todo en `master`. No se deben repetir ciegamente todos los hallazgos de noviembre como si siguieran idénticos, ni marcarlos como corregidos en producción por existir una rama.

Los cambios de IP confiable, límites de estado del rate limiter, caducidad de suscripciones y tratamiento idempotente/manual de eventos incompletos deben integrarse y verificarse antes de activar pagos con tráfico real. También siguen pendientes las comprobaciones operacionales de configuración, secretos, logs, backups y restauración.

### Aplicaciones nativas

- La web/PWA es la superficie de producto más avanzada.
- Android tiene proyecto Capacitor, pero el job de compilación debug de `master` falló en el run actual. #522 sí pasó el job Android en su SHA.
- iOS no tiene una compilación de producción verificada en esta revisión.
- Las fichas, firmas, cuentas de desarrollador, compras nativas y presentación a las tiendas no equivalen a una app publicada.

### Evidencia de aprendizaje y negocio

El código del motor BKT/FSRS/Elo está presente. Falta demostrar con una cohorte real que produce aprendizaje y retención satisfactorios. El criterio del proyecto incluye una beta de al menos 30 usuarios y mediciones de D1/D7. No hay evidencia en esta revisión de que esa cohorte se haya completado.

## 5. Orden de cierre recomendado

El alcance debe centrarse en terminar la superficie web ya construida, no en añadir otra ola de funcionalidades:

1. **Consolidación segura:** revisar #522, integrar solo con aprobación del dueño y evidencia final; corregir el fallo backend de #523 y validar su SHA; mantener #516 separado hasta que supere todos sus gates.
2. **P0 de seguridad:** cerrar #492 con evidencia de aislamiento multi-navegador; completar revisión de autenticación, permisos, pagos, concurrencia, logs y gestión de secretos.
3. **Fiabilidad de datos y operación:** verificar Alembic desde una base vacía, migraciones PostgreSQL, backup y restauración; comprobar configuración y despliegue real sin exponer secretos.
4. **Flujo completo del alumno:** registro → onboarding → nivel → lección → práctica/ejecución → adaptación → progreso → examen; validar móvil y escritorio, ES/EN, accesibilidad y rendimiento.
5. **Contenido:** ejecutar las herramientas canónicas de recuento y cobertura; corregir discrepancias, problemas de carga y calidad antes de invitar a la beta.
6. **Beta medida:** probar con usuarios reales, observar retención, errores, coste del tutor y evidencia de aprendizaje.
7. **Después:** pagos comerciales, tiendas, comunidad, marketplace, nuevos tracks y capacidades avanzadas.

Las acciones que requieren cuentas, credenciales, dispositivo físico, revisión legal o aprobación de publicación siguen siendo decisiones del dueño. Este documento no las autoriza.

## 6. Documentación: qué manda y qué se conserva

- `docs/AUTONOMOUS_STATE.md` sigue siendo el backlog y la fuente de verdad de estados y bloqueos. Este snapshot añade evidencia reciente; no sustituye las filas del ledger.
- `docs/STATUS.md` es un registro histórico por sesión y **no se reescribe hacia atrás**.
- `WHETZY_SCORECARD.md`, `WHETZY_EXECUTIVE_DIAGNOSIS.md`, `WHETZY_SECURITY_AUDIT.md`, `WHETZY_OPEN_RISKS.md` y `WHETZY_TESTING_AND_QUALITY.md` son fotografías fechadas principalmente el 2026-11-02. Úsalas como hallazgos históricos, contrastados con PRs y CI posteriores.
- El inventario del catálogo de 2026-10-16 no es una medición nueva. La discrepancia 912/963 queda explícita hasta ejecutar la herramienta canónica de recuento.

## 7. Alcance y límites de esta sincronización

Esta revisión consultó el árbol Git de `master`, la estructura de currículo, los documentos vivos relevantes, los PR #522/#523/#516, el issue #492 y los checks de GitHub. No ejecutó pytest, Vitest, Playwright, Docker, migraciones, build local, comprobaciones HTTP de producción ni restauración de backups. Tampoco inspeccionó variables o secretos de Railway/Cloudflare.

**No afirmar** que se ha desplegado, que la base de datos está sincronizada, que el runtime es seguro, que los pagos funcionan en producción o que la app está lista para tiendas hasta que exista la evidencia correspondiente.
