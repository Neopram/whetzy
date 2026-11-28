# Actualización del plan maestro — 2026-11-28

> **Estado de esta actualización:** documental, sobre rama revisable. No modifica código, datos, despliegues ni autoriza fusiones.
>
> **Alcance:** este archivo sigue siendo el índice de implementación de la serie 55 (Whetzy 2036); no sustituye el ledger autónomo ni representa por sí solo todo el roadmap histórico de Whetzy.

## Dirección de producto que permanece vigente

Whetzy continúa siendo una plataforma bilingüe de aprendizaje y preparación técnica basada en evidencia, no un LMS genérico ni una promesa de aprobar certificaciones. La transformación debe evolucionar el producto existente sin reescritura ni servicios nuevos por defecto.

- **Free:** motor adaptativo completo, práctica, simulacros, examen final y certificado; no degradar artificialmente el motor ni limitar el certificado a una sola emisión.
- **Pro Max:** tutor ilimitado. No redefinir el plan como acceso a “reportes avanzados” o “certificaciones completas”.
- **Evidencia:** preparación/readiness y dominio medido; nunca garantizar aprobación.
- **Ejecución:** Python, SQL y JavaScript se ejecutan en el navegador/sandbox correspondiente; no añadir ejecución arbitraria en servidor.
- **Contenido:** fuentes gratuitas y licencias permitidas, procedencia verificable, ES/EN coherentes y revisión de calidad.
- **Arquitectura:** conservar PostgreSQL y la arquitectura existente; cualquier migración/servicio nuevo requiere necesidad demostrada, análisis de impacto y aprobación correspondiente.
- **Comercial:** no presentar claims de popularidad, tracción, usuarios, retención o superioridad sin evidencia real y fechada.

## Restricción de infraestructura vigente — ADR-61 D1

No introducir Redis como requisito de producción ni cambiar `REDIS_URL` en Railway sin una nueva decisión explícita del Owner. ADR-61 D1 ordena vaciar esa variable y provisionar Redis solo cuando exista tráfico; ADR-19 mantiene la prioridad de arquitectura preparada y coste mínimo. La propuesta Redis del PR #488 queda bloqueada para merge/deploy en su forma actual. Los controles compartidos de anti-replay, cuota global LLM y rate limiting de producción están implementados en la rama #488 con operaciones atómicas sobre PostgreSQL existente y una migración nueva; su prueba de concurrencia multi-pool está escrita pero aún no ejecutada. La readiness y el lifecycle ya no requieren Redis. No considerar W1 aceptada hasta obtener CI real, migración Postgres, pruebas concurrentes y smoke de dos workers. Redis sigue siendo opcional solo para desarrollo local. El estado detallado y los criterios están en `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md`.

## Estado de referencia y fuente de verdad

El mapa completo que agrupa las series históricas 37/40/42/43/49–55 en oleadas W0–W7, la matriz de PRs y los gates de consolidación vive en `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md`. Este archivo sigue siendo el índice específico de la serie 55; no lo sustituye ni duplica.

El plan maestro no sustituye a `docs/AUTONOMOUS_STATE.md`: el ledger mantiene estados, dependencias, prioridades y evidencia por ítem. Las decisiones permanecen en `docs/DECISIONS.md`; el historial archivado no se trata como instrucción vigente.

En la copia de `master` inspeccionada para esta actualización, la cabecera del ledger presenta la serie 55 con **0/17 DONE** y 17 ítems abiertos. Este dato es un snapshot documental, no una medición independiente de todos los diffs ni una afirmación de que no exista trabajo parcial. Antes de iniciar cada bloque hay que reconciliar ledger, código, PRs y evidencia en el SHA concreto.

La serie 55 se mantiene organizada en cuatro capacidades:
- **A · Integrity (55.1–55.4):** cuentas, auditoría, métricas limpias y pagos coherentes.
- **B · Operations (55.5–55.10):** Metric Registry, panel, trazabilidad, alertas, tutor y economía.
- **C · Intelligence (55.11–55.16):** semántica, competencias, calidad, evidencia y Content Studio.
- **D · Future readiness (55.17):** contratos para credenciales, organizaciones y API; no implica construir esos productos.

## Secuencia de trabajo vigente

1. Leer el ledger y las decisiones aplicables en el SHA actual; comprobar dependencias, HUMAN-BLOCKED y autorizaciones.
2. Trabajar un bloque por vez, en una rama propia desde el master vigente, con PR revisable.
3. Antes de editar, inspeccionar código, migraciones, contratos, callers y pruebas relacionados; definir el test que falla antes.
4. Implementar el alcance mínimo que resuelve el problema, sin ampliar arquitectura por anticipado.
5. Ejecutar las pruebas disponibles y registrar comandos, SHA, resultados y límites de ejecución. No convertir una prueba escrita o un workflow sin runner en prueba pasada.
6. Obtener revisión independiente cuando el criterio del bloque lo exija.
7. Actualizar ledger, changelog, documentación y criterios únicamente con evidencia del resultado real.
8. Informar al Owner antes de comenzar el siguiente bloque. Solo el Owner fusiona `master`.

Los párrafos de “órdenes de cierre”, reparto de modelos y orden de fusión fechados **2026-11-01** que aparecen más abajo se conservan como registro histórico de aquella sesión. No son órdenes operativas para el 2026-11-28; PRs, ramas, hashes y estado de CI deben volver a consultarse antes de actuar.

## Relación con WI

WI es una institución separada y un multiplicador interno de investigación/operaciones, no una dependencia de runtime de Whetzy. El contrato de integración se define en el repositorio de WI. La conexión comienza read-only, con datos agregados y privacidad por diseño. Ningún agente recibe credenciales de Owner, datos personales de alumnos, secretos de producción ni permisos de despliegue por defecto. Los cambios en Whetzy siguen el proceso de PR, pruebas, revisión y aprobación del Owner.

La finalización de la serie 55 no equivale automáticamente al lanzamiento público, validación con usuarios, certificación del motor ni alineación total con WI. Esas metas requieren sus propios gates y evidencia.

---

# Plan maestro de implementación — Whetzy 2036 (serie 55)

> **Índice, no segunda fuente de verdad.** El estado, el criterio y la evidencia de cada bloque viven en el
> ledger: `python scripts/ledger.py series 55` (ADR-40). Las decisiones, en `docs/DECISIONS.md`. Aquí solo
> están el orden, las dependencias y la definición de DONE. Aprobado por el dueño el 2026-10-31 (plan y orden,
> no una implementación automática de los 17 bloques).

## Dirección
Whetzy evoluciona sobre lo que ya existe hacia una infraestructura de confianza para medir competencias
tecnológicas. Sin reescritura, sin servicios nuevos, PostgreSQL y la arquitectura actual. Primero integridad,
después operaciones y métricas, luego inteligencia y, al final, preparación para capacidades futuras. Se
organiza en cuatro capacidades, que ordenan el trabajo y no se construyen a la vez:

| Capacidad | Bloques | Para qué |
|---|---|---|
| **A · Integrity** | 55.1 a 55.4 | cuentas, auditoría, métricas sin contaminar y pagos coherentes |
| **B · Operations** | 55.5 a 55.10 | registro de métricas, panel, trazabilidad, alertas, tutor y economía |
| **C · Intelligence** | 55.11 a 55.16 | semántica de datos, competencias, calidad, evidencia, Content Studio |
| **D · Future readiness** | 55.17 | contratos escritos de credenciales, organizaciones y API |

## Dependencias que no se saltan
- 55.3 → 55.5 → 55.6: ninguna cifra administrativa con fórmulas distintas ni con cuentas internas dentro; el
  panel primero **lee del registro** y solo después se reorganiza.
- 55.2 antes de añadir cualquier acción administrativa nueva.
- 55.5 → 55.7 → 55.11 → 55.12 → 55.14: Evidence Profile no se construye sobre campos de significado dudoso.
- 55.9 → 55.10 → 55.15: sin coste medido no hay economía por usuario; sin cohorte (H.10) no hay lectura de
  aprendizaje y nunca causalidad.
- 55.16: la tabla de revisiones antes de permitir ninguna edición; una evaluación histórica conserva su versión.
- 55.17 solo después de 55.13 y 55.14; ninguna credencial nueva sin metodología validada.

## DONE (los criterios aplican cuando corresponden)
1. El problema original está resuelto, con una prueba que falló antes y pasa después.
2. Está conectado de extremo a extremo.
3. Los permisos se comprueban en el backend.
4. **Si hay una mutación administrativa**, deja auditoría.
5. **Si hay una cifra administrativa**, tiene definición y fuente en el Metric Registry (55.5).
6. Una migración solo existe si hace falta; es reversible y su relleno está justificado.
7. Suite entera, no solo el subconjunto.
8. La documentación refleja lo implementado.
9. Evidencia reproducible en el PR.
10. Revisión independiente (§7) de **otro agente** antes de escribir DONE.

Un cambio interno de metodología no se convierte en acción administrativa para cumplir el 4. No se introduce
complejidad ni migraciones sin necesidad demostrada.

## Orden de ejecución
Compactar el ledger → abrir la serie 55 → este índice → comparar el borrador de 55.1 con su alcance y resolver
su migración con un recuento de solo lectura → completar 55.1 → 55.2, 55.3, 55.4 y 55.5, **un bloque por vez**,
con informe antes del siguiente.

## Sin autorización todavía
- 55.3: no se inventa la regla de cuenta interna; primero alternativas e impacto.
- 55.8: ni Sentry en frontend ni otro tercero hasta resolver `check-no-third-party`.
- 55.16: bloqueado por ADR-70 #5 y la prueba G1 (ADR-90 a 92).
- 55.10: ni pagos ni reconciliación productiva mientras H.29 siga cerrado.
- 55.13 y 55.15: ninguna calibración ni causalidad como resultado demostrado sin los datos.

## Fuera de alcance
Microservicios, data warehouse, multi-tenancy completo, API comercial, white label, asistente IA administrativo
autónomo, marketplace, emisión ampliada de credenciales y LMS empresarial. Solo se documentan contratos (55.17).

## Reglas que no cambian
Nunca `master` ni `--no-verify`; un bloque, una rama y un PR; solo el dueño fusiona; sin avanzar sin informe;
no declarar ejecutado lo solo inspeccionado; no inventar datos históricos, métricas ni resultados.

## Órdenes de cierre y orden de fusión (2026-11-01)

El dueño delegó el cierre en la sesión coordinadora. Estas órdenes no autorizan fusionar: `master` es solo del
dueño (ADR-45). Los GitHub Actions no asignan runner desde ~17:03 UTC (H.66, `runner_id: 0`): **la única evidencia
es la puerta local** (nivel 1 y nivel 2, uno cada vez). No se vuelve a lanzar un run para «ver si ahora sí».

### Reparto de modelos (ADR-52/59)
- **Haiku 4.5:** leer salidas de nivel 2, inventariar diffs, listar conflictos, contar filas. Nada que se escriba para el alumno.
- **Sonnet 5:** autoría, revisión adversaria (§7), corrector, resolución de conflictos de código. El §7 lo hace un agente distinto del que escribió.
- **Nunca** Fable ni Opus 4.x. Ningún identificador de modelo en commits, PR ni código.

### Órdenes por sesión
1. **whetzy-3a (coordinadora):** abrir el PR de `docs/API.md` (rama `-api-md`); repetir el nivel 2 de #375 en `54ae25e6`;
   tras #366 en master, fusionar master en #397 y resolver `content.py`; tras #375, actualizar #377 (CHANGELOG, STATUS,
   ledger); rehacer #382 (ADR ≥ 96) y #385 cuando entre #394; filas 55.x de huecos solo cuando el dueño cierre C-01.
2. **funny-clarke (#366):** mantener la rama al día con master; test del bloqueo consultivo de la purga (B6, sin probar);
   repetir el nivel 2 y separar por nombre los 4 fallos de master; dejar escritas las decisiones del dueño (§3 del plan).
3. **Panel (#398, 54.1):** nivel 2 sobre la cabeza actual; ejecutar la migración contra un Postgres desechable
   (subida, bajada, subida); tras #366, re-apuntar `down_revision`, 75 → 76 y las tres líneas HEAD. `llm_prices.json` sigue
   vacío hasta tener precio con fuente y fecha. 54.2 no empieza hasta fusionar 54.1 y haber datos.
4. **dreamy-faraday (#394 y serie 53):** nivel 2 local de #394 (el e2e con backend es la única prueba de que el CLS
   desaparece); numerar sus ADR desde el 96; no tocar UI de otras sesiones.
5. **Duelos (#365):** fusionar master (va ~160 commits atrás), nivel 2 en la cabeza actual y marcar listo si sale verde;
   la carrera de `get_or_create_current_entry` (500 en `/league/current`) va en un PR aparte.
6. **Haiku Plan C (contenido):** opción B (Sonnet revisando todo lo escrito), porque ADR-52/59 exige revisión
   adversaria completa de Sonnet 5 y los pilotos de Haiku ya superaron el umbral de 3 `blocker`/`major` [Likely: no he
   leído su informe]. Si el dueño prefiere A o C, manda el dueño.
7. **Proximidad a lanzamiento:** publicar en #89 su estado y sus PRs; esta sesión no tiene datos suyos.
8. **#183 (marketplace, S1):** 763 commits atrás y sesión archivada; propuesta: cerrarlo y rehacerlo desde master si
   sigue haciendo falta. Lo decide el dueño.

### Orden de fusión propuesto
Medido el 2026-11-01 con `git merge-tree` simulando cada fusión sobre `master` `202f9293` (sin CI de GitHub):

| # | PR | Por qué ahora | Tras fusionar, quién actualiza |
|---|---|---|---|
| 1 | #392 payouts | Solo `backend/`; nivel 2 verde, 3 §7 CONFIRMADA; sin conflicto con nada | — |
| 2 | #366 ciclo de vida de cuenta | Fija la cabeza de Alembic. Sin conflicto con master. **Antes: decisiones C-03 y las del §3 del plan.** Nivel 2 rojo solo por 4 fallos que ya están en master | #398, #397, #375 |
| 3 | #394, #365 | Sin conflicto con #366 ni #392 | — |
| 4 | #390 docs serie 55 | Sin conflicto; antes de que otros toquen el ledger | #375, #377 |
| 5 | #375 PCEP | Conflicto solo en `AUTONOMOUS_STATE.md` (cifras); lo resuelve la coordinadora | #377 |
| 6 | #398 (54.1) | Tras #366: choca en `CLAUDE.md`, `AUTONOMOUS_STATE.md` y `RUNBOOK.md` (las tres líneas HEAD) | Panel |
| 7 | #397 auditoría | Tras #366: conflicto en `content.py` | coordinadora |
| 8 | #377 AZ-900 | Tras #375: conflicto en ledger, CHANGELOG y STATUS | coordinadora |

No fusionar aún: #382 y #385 (rehacer tras #394), #183 (propuesta de cierre). El conflicto en un PR lo resuelve la
sesión dueña con un merge de `master` (nunca reescribir historia); no se fusiona nada con un conflicto abierto.


## Corte de integración vigente — 2026-11-28

La sección §31 de `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md` contiene el último snapshot consultado de #488 (HEAD, diff, los 16 PRs restantes, solapamientos, artefactos WIP y estado del CI). Prevalece sobre las fotografías anteriores de §§21–23 y 26–30 para el estado de GitHub observado en esta revisión. El snapshot no certifica pruebas funcionales: el run actual terminó antes de mostrar steps ejecutados. No se declara ninguna oleada DONE por la mera actualización documental.

La estrategia de integración sigue siendo extraer cambios por feature/track, no fusionar ramas divergentes completas. Los PRs de contenido se mantienen pendientes de curación de licencias, IDs, ES/EN, sandbox y duplicados. Los PRs de dependencias se mantienen pendientes de instalación limpia y auditorías. #488 permanece draft y sin fusionar/desplegar; solo el Owner decide su fusión a master. WI no se modifica ni se convierte en dependencia runtime.
