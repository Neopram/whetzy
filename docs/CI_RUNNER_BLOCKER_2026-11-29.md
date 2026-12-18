# Whetzy — diagnóstico del bloqueo de GitHub Actions

**Fecha del corte:** 2026-11-29  
**Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489)  
**HEAD observado:** `7c18c11605bb8890eb856d5216a1a0b7ce475f5c`  
**Base observada:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`

## 1. Resultado verificable

La consulta directa a la API de GitHub para el run **46231399557**, asociado al HEAD indicado, devuelve cuatro jobs terminados con `conclusion=failure`, pero sin ejecución:

| Job | Runner ID | Steps | Resultado |
|---|---:|---:|---|
| backend | 0 | 0 | failure antes de ejecutar steps |
| frontend | 0 | 0 | failure antes de ejecutar steps |
| e2e | 0 | 0 | failure antes de ejecutar steps |
| android | 0 | 0 | failure antes de ejecutar steps |

Los cuatro jobs muestran etiqueta `ubuntu-latest`, `runner_id=0`, `steps=[]` y una ventana de ejecución aproximada de dos segundos. El resultado no demuestra que las pruebas hayan fallado: demuestra que no hay evidencia de que hayan empezado.

La consulta de los ocho runs más recientes del repositorio también mostró una secuencia de fallos inmediatos sobre distintos SHA. El patrón es consistente con un problema previo a la ejecución del runner, pero **no identifica por sí solo la causa raíz**.

## 2. Qué se comprobó y qué no

Comprobado:
- PR #489 está abierta, en draft y no fusionada.
- La rama de trabajo apunta al HEAD citado.
- El workflow `.github/workflows/ci.yml` declara los jobs backend, frontend, e2e y android con `runs-on: ubuntu-latest`.
- El último run inspeccionado contiene cuatro jobs sin runner ni steps.
- El workflow incluye validaciones de migraciones PostgreSQL, documentación, ledger, licencias, catálogo, Ruff, mypy, pytest, Vitest, typecheck, build, E2E y Android; su presencia en YAML no acredita ejecución.

No comprobado:
- cuota o límite de minutos de GitHub Actions;
- estado de facturación o suspensión de Actions;
- permisos efectivos de la instalación o repositorio;
- disponibilidad del servicio/runner de GitHub en el momento del run;
- ejecución local o en otro runner de las suites.

No atribuir la causa a billing, permisos, configuración o indisponibilidad sin evidencia adicional.

## 3. Decisión operativa

1. No lanzar reintentos idénticos: el patrón no muestra que el código haya llegado a ejecutarse.
2. Mantener PR #489 en draft y no fusionar ni desplegar.
3. Solicitar al Owner una comprobación en **Settings → Actions → General** y **Settings → Billing and licensing → Actions**: que Actions esté habilitado para el repositorio, que la política permita los workflows y que no exista bloqueo de facturación/minutos. Revisar también el resumen del run y cualquier aviso de GitHub.
4. Si el Owner confirma que el runner hospedado no está disponible, elegir una alternativa autorizada (runner local/autohospedado aislado o ejecución local reproducible) sin exponer secretos ni datos reales. Registrar sistema operativo, versiones, comandos, SHA, logs y artefactos.
5. Ejecutar primero un smoke mínimo en runner funcional y después la matriz completa. Los resultados deben quedar asociados al SHA exacto de la PR.
6. Si un run obtiene runner y steps pero falla, entonces clasificar cada fallo por suite y corregir código/configuración con evidencia.

## 4. Gate de aceptación

El bloqueo solo se considera resuelto cuando:
- al menos un run del HEAD vigente asigna runner real y registra steps;
- se conservan logs y resultados por job;
- las suites exigidas se ejecutan, no solo se encolan;
- migración fresh, downgrade/re-upgrade, pruebas PostgreSQL multi-pool, lint, tipos, tests backend/frontend, build, E2E y Android tienen resultados explícitos;
- los fallos funcionales se corrigen y se repiten en un SHA actualizado;
- el ledger y la documentación reflejan únicamente resultados observados.

**Estado al corte: BLOCKED — CI sin runner.** No es PASS, no es un fallo funcional confirmado y no habilita merge/release.


## 5. Seguimiento posterior a la actualización documental

Después de registrar este diagnóstico, GitHub generó el run **46231595334** para el HEAD actualizado `4423ee5d5ec82347e02e747156108d55517b40ec`. La consulta de sus jobs confirma el mismo patrón:

| Job | Runner ID | Steps | Resultado |
|---|---:|---:|---|
| backend | 0 | 0 | failure inmediato |
| frontend | 0 | 0 | failure inmediato |
| e2e | 0 | 0 | failure inmediato |
| android | 0 | 0 | failure inmediato |

Los jobs finalizaron aproximadamente un segundo después de iniciarse, sin runner ni steps. El run intermedio **46231593180**, asociado al commit del inventario `8125c6ecac0500ab666dd8a440a74366e5f71614`, también terminó en failure. No se repitió manualmente: fueron ejecuciones automáticas asociadas a nuevos commits de la PR.

**Estado confirmado en HEAD `4423ee5d5ec82347e02e747156108d55517b40ec`: BLOCKED — sin runner/steps.** La documentación de diagnóstico, el índice y el inventario están presentes en la rama; el checker documental sigue pendiente de ejecución real.


## 6. Revalidación tras la corrección documental BKT

Los commits `fea77277395f4dcf3ab1640feb813ffc6a922124` y `bc79ee6ed05fc0f5388c6a241fc184d44c8423a3` generaron los runs `46231892005` y `46231894422`. Ambos terminaron con los cuatro jobs en `failure`, `runner_id=0` y `steps=[]`. Por tanto, ni siquiera el job backend llegó a ejecutar el checkout o las pruebas del cambio documental/modelo. El bloqueo sigue idéntico en el HEAD actual `bc79ee6ed05fc0f5388c6a241fc184d44c8423a3`.

No se lanza retry manual: estos fueron disparos automáticos por commit y repitieron el mismo fallo pre-runner. Causa raíz no identificada; requiere comprobación de configuración/plan de Actions por Owner.


## 7. Revalidación de snapshots C0 — 2026-11-30

El run automático `46248108374`, asociado al HEAD `dff3d407818a1b18738670ff234ee1dccd8b1530`, repitió el mismo patrón después de incorporar snapshots de Quiz/Placement y sus pruebas:

| Job | Runner ID | Steps | Resultado |
|---|---:|---:|---|
| backend | 0 | 0 | failure inmediato |
| frontend | 0 | 0 | failure inmediato |
| e2e | 0 | 0 | failure inmediato |
| android | 0 | 0 | failure inmediato |

El run no llegó a ejecutar checkout, lint, migraciones ni pruebas. Los tests nuevos de snapshots y migraciones están escritos, no ejecutados. Estado: BLOCKED — sin runner/steps; no declarar tests aprobados.


### Actualización 2026-11-30 — run 46249238956

Tras los commits de snapshots de transición BKT/Elo/FSRS, el workflow 46249238956 terminó en failure. Los cuatro jobs (backend, frontend, android, e2e) reportan runner_id=0 y steps=0. Es una falla de asignación/ejecución del runner; no demuestra que los tests hayan fallado ni que hayan pasado. Los tests del nuevo snapshot de transición permanecen escritos y sin ejecución. No marcar CI verde.


### Actualización 2026-11-30 — run 46249373012

El commit 49b91617173c0507a194d8a8e7687dbf574e5cb9 volvió a disparar el workflow 46249373012. Backend, frontend, Android y E2E terminaron con `runner_id=0`, `steps=0`; por tanto, no hubo ejecución de tests. El bloqueo persiste.


**Última comprobación 2026-11-30:** workflow 46249516395 (HEAD `e04ea55f5664fbf7a9fa1ee59de2a08d0a531bac`) terminó con los cuatro jobs en `runner_id=0`, `steps=0`. No se ejecutó backend, frontend, Android ni E2E.


### Actualización 2026-11-30 — replay determinista y run 46250333448

La oleada añade el helper puro de replay BKT/Elo/FSRS y tests para práctica, declared-unknown/duelo, límites FSRS, mismatch por manipulación y rechazo de snapshots incompletos. El workflow 46250333448, sobre el commit 4ec3b596696a494bdcaf11ef40568b2624cab6d5, terminó con backend/frontend/Android/E2E en `runner_id=0`, `steps=0`. Ninguna prueba llegó a ejecutarse. No se afirma CI verde ni tests aprobados.


**Comprobación posterior del replay — run 46250462715:** workflow sobre commit `18f79f280715ef9766ce42e3f56448480e42be6b`; los cuatro jobs (backend/frontend/E2E/Android) reportaron `runner_id=0`, `steps=0`. Las pruebas siguen sin ejecutarse.


**Último run de esta tanda — 46250496140:** el commit `5a508bd08b3964e380a8f94e8b056eb512596110` volvió a terminar sin asignación: backend, frontend, Android y E2E reportaron `runner_id=0`, `steps=0`. Las suites siguen sin ejecutarse.


## 8. Revalidación de asistencia pedagógica — run 46261052449

Consulta asociada al HEAD `1a3d6731e86dbab826b7584d04a7f31253c62bde` de la PR #489:

| Job | Estado | Conclusión | Steps disponibles |
|---|---|---|---|
| android | completed | failure | null |
| e2e | completed | failure | null |
| backend | completed | failure | null |
| frontend | completed | failure | null |

La respuesta de GitHub no expone pasos ejecutados (`steps=null`) ni logs de job en esta lectura. Por tanto, esta ejecución tampoco acredita checkout, instalación, migraciones o suites. No se clasifica como fallo funcional del código ni como PASS.

La implementación de `LearningAssistanceEvent` y la integración del tutor con el snapshot de respuesta están presentes en el HEAD consultado. La prueba de regresión que cubre tutor entregado **antes de crear la sesión de práctica** se añade en un commit posterior; queda pendiente de ejecución en runner funcional.

**Estado:** BLOCKED — validación ejecutable pendiente. La causa raíz de la falta de steps no está demostrada. No repetir retries idénticos ni fusionar por este resultado.

## 9. Revalidación tras la corrección del límite temporal — run 46261435050

HEAD `19981df31fc796e5499045a51800f58122c45f69` (PR #489):

| Job | Estado | Conclusión | Steps disponibles |
|---|---|---|---|
| backend | completed | failure | null |
| frontend | completed | failure | null |
| e2e | completed | failure | null |
| android | completed | failure | null |

Los cuatro jobs vuelven a terminar sin pasos disponibles. No hay logs de job accesibles en esta lectura. No se acredita ejecución de pruebas unitarias, integración, lint, tipos, migraciones, frontend, E2E ni Android.

El HEAD contiene el cambio que fija el límite de asistencia a la hora de recepción de la respuesta, más regresiones para asistencia previa a sesión y posterior a respuesta. Su comportamiento está implementado, pero permanece **sin validación ejecutable**.

**Estado:** BLOCKED. No convertir la ausencia de runner/steps en PASS o en fallo funcional. Mantener Draft; no merge ni deploy.
## 10. Revalidación de runner y endurecimiento del replay — 2026-11-29

### CI observado
El run `46261618127`, asociado al HEAD previo `8ad3d05ce75426b807fe039949889a3ba05f0415`, terminó con los cuatro jobs (`backend`, `frontend`, `e2e`, `android`) en `failure`; la consulta de jobs devuelve `steps=null` y no expone logs. No acredita ejecución de checkout, migraciones ni pruebas. La causa raíz de la falta de runner continúa sin demostrarse.

### Hallazgo de integridad corregido en la rama
La revisión estática del replay BKT/Elo/FSRS encontró coerciones permisivas en campos JSON esenciales: por ejemplo, un valor textual en `outcome.correct` podía convertirse mediante `bool(...)`, y valores no enteros podían normalizarse mediante `int(...)`. Eso permitía que un snapshot malformado se interpretara como otro evento en lugar de rechazarse.

En el HEAD nuevo se endureció `backend/app/services/engine_transition_replay.py` para rechazar:
- `snapshot_version` booleano (Python considera `True == 1`);
- `source` que no sea string;
- `declared_unknown` y `outcome.correct` que no sean booleanos;
- `response_time_ms` no entero, booleano o negativo;
- identidad de pregunta/skill vacía o no textual;
- `expected_time_ms` no entero, booleano o no positivo.

Se añadieron seis casos parametrizados de regresión en `backend/tests/unit/test_quiz_engine_transition.py`. Los cambios están incorporados en los commits `53c33c268ed26b8139643ae999af6b2407df0589` y `fc4ba928de7ecd6ecd72d9916d21911081bd14f2`.

### Estado del nuevo HEAD
El HEAD de la PR consultado después de los commits es `fc4ba928de7ecd6ecd72d9916d21911081bd14f2`; PR #489 sigue abierta, en draft, mergeable según GitHub y sin fusionar. En la consulta posterior no apareció todavía un workflow asociado a ese SHA. Por tanto, los seis tests están **escritos, no ejecutados**. No se declara PASS.

**Decisión:** mantener el bloqueo CI; no repetir retries idénticos, no fusionar y no desplegar. La validación del cambio requiere un runner real y logs asociados al SHA `fc4ba928de7ecd6ecd72d9916d21911081bd14f2`.


## 11. Oleada de replay estricto y privacidad RGPD — 2026-11-29

### Cambios de código y pruebas incorporadas
- El replay BKT/Elo/FSRS valida tipos originales de snapshots antes de coerciones numéricas, incluidos contadores, parámetros, probabilidades, ratings, estado de tarjeta FSRS, retención y fechas.
- Se añadieron ocho casos parametrizados adicionales para datos malformados; el bloque de regresión cubre 17 escenarios.
- La prueba de integridad Alembic contrasta el grafo estático con `ScriptDirectory` y el head canónico.
- La purga de cuenta conserva acción/fecha del registro administrativo, pero desvincula actor/afectado y limpia texto libre, JSON e IP cuando cualquiera de esos roles corresponde a la cuenta purgada.
- La exportación RGPD incluye las acciones donde la persona fue actor o afectado sin revelar identificadores de terceros ni IP.
- Las pruebas de privacidad y replay están escritas; no se han ejecutado.

### Último run disponible en el corte
Run `46262837629`, asociado al SHA `d131439ab4df4184330de1e4e21595ca1c5faccd`:
- backend, frontend, Android y E2E: `failure`;
- `steps=null` en los cuatro jobs;
- logs de job no accesibles (la descarga devuelve recurso inexistente).

La evidencia no permite atribuir la causa raíz a cuota, permisos o indisponibilidad de GitHub. Sí demuestra que no hay pasos disponibles y, por tanto, no acredita checkout, instalación, migraciones, lint, typecheck ni tests. No se repiten retries idénticos.

**Decisión:** PR #489 sigue OPEN/DRAFT. No merge ni deploy. La validación en runner real es un gate externo y bloqueante; el código no se declara aprobado.


## 12. Revalidación de CI — HEAD 834e00e6e681 / run 46266477358

El run automático `46266477358` está asociado al HEAD `834e00e6e681235d75710384e545fb919f541020` de la PR #489. Los cuatro jobs finalizaron en `failure`:
`backend`, `frontend`, `android` y `e2e`; la lectura de GitHub devuelve `steps=null` para los cuatro. No hay evidencia de checkout, instalación, migraciones, lint, typecheck, tests, build ni E2E ejecutados.

El workflow en el HEAD inspeccionado declara `runs-on: ubuntu-latest` para los cuatro jobs y contiene steps explícitos. No usa un selector `self-hosted` que pueda corregirse en el YAML de la PR. No se ha demostrado una causa raíz de servicio, cuota, facturación, permisos o política; no atribuirla sin evidencia de Settings/Actions o del resumen de GitHub.

**Decisión:** no lanzar retries idénticos, no usar commits vacíos, no fusionar, no desplegar y no aplicar migraciones. PR #489 permanece OPEN/DRAFT. Se necesita que el Owner compruebe Settings → Actions → General y Billing and licensing → Actions, o autorice un runner aislado alternativo. Toda ejecución futura debe conservar los logs y asociarse al SHA exacto.

## Revalidación final — run 46269858022 / HEAD `de0b26bb75008c423495117bd796250be774dd73` (2026-11-29)

El run automático `46269858022` corresponde al HEAD indicado de la PR #489. Los cuatro jobs (`backend`, `frontend`, `android`, `e2e`) finalizaron `failure` y la API devuelve `steps=null` en todos. No hay evidencia de checkout, instalación, migraciones, lint, typecheck, Pytest, Vitest, build ni E2E.

El workflow en el SHA inspeccionado declara `ubuntu-latest` y contiene steps explícitos; el problema continúa antes de la ejecución visible. La causa raíz (servicio, cuota, facturación, permisos, política u otra condición externa) no está demostrada. No lanzar retries idénticos ni cambiar el selector del runner sin evidencia.

**Estado:** BLOCKED — sin steps. PR #489 permanece Draft. No merge, deploy, aplicación de migraciones ni aceptación de release.

## Revalidación final del corte — run 46272384695 / HEAD `101f453bcd4bbc4d35bea583f1f92b17b06f2830`

El último run automático consultado para el HEAD `101f453bcd4bbc4d35bea583f1f92b17b06f2830` terminó con los cuatro jobs (backend, frontend, Android y E2E) en `failure`; la API devuelve `steps=null` en los cuatro. No hay evidencia de checkout, install, migraciones, lint, typecheck, Pytest, Vitest, build ni E2E ejecutados.

El workflow en el SHA consultado declara `ubuntu-latest` y steps explícitos. El fallo ocurre antes de exponerlos; no se ha demostrado una causa raíz de servicio, cuota, facturación, permisos, política o disponibilidad. No reintentar idénticamente ni modificar el selector de runner a ciegas.

PR #489 sigue OPEN/DRAFT/mergeable/unmerged. No merge, deploy, aplicación de migraciones ni aceptación de release. Esperar una acción del Owner sobre Settings → Actions → General / Billing and licensing → Actions o autorización de runner aislado; entonces ejecutar contra el SHA vigente y conservar logs.

## Corte posterior a documentación — HEAD `294d33aa1f7b09dc9eec1709aac18c01e5466805` / run 46272537127

El run 46272537127 está asociado al SHA citado. Backend, frontend, Android y E2E terminan failure y los cuatro jobs exponen steps=null. No hay evidencia de checkout, install ni pruebas ejecutadas. Causa externa no demostrada; no repetir retries idénticos ni modificar runs-on a ciegas.

PR #489 continúa abierta, Draft, sin merge. No autoriza producción. La siguiente dependencia es resolver Actions en Settings/Billing o autorizar runner aislado, y ejecutar en el SHA vigente con logs y artefactos.


## Comprobación 2026-11-29 — run 46273380932

Head observado: `608694ad12e2ad0d41d11e34bd5cffe5e49c9f87`, PR #489. La API de jobs devuelve backend, frontend, Android y E2E en `failure`, pero los cuatro con `steps=null` y `logs_url=null`. No hay evidencia de checkout, instalación, migraciones, lint, typecheck, Pytest, Vitest, build ni E2E. No es fallo de código ni PASS. No se repiten retries idénticos y no se cambia `runs-on` sin causa demostrada.


## Comprobación adicional — run 46274242112 / HEAD 53b83dd

Consulta de job steps y logs:
- Jobs: backend `141381778113`, Android `141381778332`, frontend `141381778371`, E2E `141381778378`.
- `fetch_workflow_job_steps` devuelve `steps=[]` para los cuatro.
- `fetch_workflow_job_logs` devuelve HTTP 404 `BlobNotFound` para los cuatro.
- No hay checkout ni comando verificable, por lo que este run no demuestra que tests o build fallen. La causa de la no creación/retención del blob de logs no queda expuesta por la API disponible. Escalar al Owner: revisar Actions settings/billing/runner availability y confirmar que GitHub-hosted runners estén habilitados; no cambiar el selector de runner a ciegas.
- No repetir el mismo retry sin cambio de disponibilidad/causa; no modificar el código para maquillar el estado.


## Revalidación 2026-11-29 — run 46279569776 / HEAD 609b567f

El run automático `46279569776` está asociado al HEAD `609b567f8070ba70d94eb4a02cd304fca92ce8b8` de la PR #489. Los cuatro jobs —backend, frontend, Android y E2E— terminaron en failure en aproximadamente 1–2 segundos. La consulta directa devuelve `runner_id=0`, `runner_name` vacío, `steps=[]` y sin logs para los cuatro.

No hubo checkout, instalación, migración, lint, typecheck, Pytest, Vitest, build ni E2E. Este resultado no es un fallo funcional confirmado ni PASS.

La lectura del repositorio confirma que el workflow usa `ubuntu-latest` y define steps reales para las cuatro suites. La conexión GitHub informa permisos admin del repositorio, pero no expone endpoint de configuración Actions ni administración de runners; no se ha podido comprobar billing, Actions policy ni disponibilidad de runners hosted. No atribuir una causa raíz sin evidencia de Settings/Actions o respuesta de GitHub.

**Estado:** BLOCKED — CI sin runner asignado. No repetir retries idénticos, no cambiar `runs-on` a ciegas, no hacer merge ni deploy. La resolución requiere una comprobación del Owner en Settings → Actions → General / Billing and licensing → Actions, o autorización explícita de un runner aislado. Después, ejecutar smoke y matriz completa en el SHA vigente y conservar logs.


## Revalidación posterior — 2026-11-29 — run 46281090739

- HEAD probado: `6d83936a670bc44d52f19d9b41311622a905589f`.
- Run: https://github.com/Neopram/whetzy/actions/runs/46281090739
- Jobs: backend, frontend, Android y E2E; todos completaron con failure en ~1 segundo, `runner_id=0`, `runner_name=""`, `steps=[]`, sin logs.
- Ningún comando, instalación, migración, test, lint, typecheck o build se ejecutó. No es PASS ni fallo de funcionalidad: BLOCKED por ausencia de runner asignado.
- El workflow sigue dirigido a `ubuntu-latest`; no se ha cambiado `runs-on` ni se han repetido retries idénticos.
- La PR #489 permanece en Draft; no merge ni deploy. La API GitHub no expone en esta conexión el endpoint de gestión/configuración de Actions o runners. El Owner debe verificar Actions policy/billing o resolver con runner efímero aislado antes de pedir otra ejecución.


## Revalidación CI — run 46282943999 — SHA 732114c94ebc6a6c2166072c6b493ecb6e05cb67

Run: https://github.com/Neopram/whetzy/actions/runs/46282943999

Los cuatro jobs (`backend`, `frontend`, `android`, `e2e`) completaron en ~2 segundos con `runner_id=0`, `runner_name` vacío, `steps=[]`, sin logs. No hubo checkout, instalación, migración, Ruff, mypy, pytest, Vitest, build, Playwright ni compilación Android. Estado: BLOCKED — sin runner asignado. No es fallo funcional del código y no es PASS.

El workflow sigue configurado con `runs-on: ubuntu-latest` en los cuatro jobs y tiene steps de validación explícitos. No se ha cambiado el runner target a ciegas ni se han lanzado retries manuales idénticos. La conexión GitHub no expone aquí la configuración/administración de runners o Actions policy; el Owner debe verificar Settings → Actions / Billing o proporcionar un runner efímero aislado sin secretos de producción.

HEAD del run: `732114c94ebc6a6c2166072c6b493ecb6e05cb67`. La PR sigue en Draft y sin merge/deploy. La ejecución runtime de Alembic y PostgreSQL permanece pendiente.


## Revalidación exacta — 2026-11-30 — run 46363197279

- SHA: `a16b46a9373a2b728e74cc49beafd5c5b4db132f`
- PR #489: OPEN / DRAFT / unmerged.
- Run: https://github.com/Neopram/whetzy/actions/runs/46363197279
- Los cuatro jobs (`backend`, `frontend`, `android`, `e2e`) finalizaron en failure entre 1 y 2 segundos.
- Cada job declara `runner_id=0`, `runner_name=""` y `steps=[]`.
- No hay evidencia de checkout, instalación, lint, typecheck, migraciones, Pytest, Vitest, build, Playwright ni Android Gradle.
- Esto se clasifica como bloqueo de asignación/ejecución anterior a las suites. No demuestra fallo funcional del código y no es PASS.
- No se repite el retry idéntico. La conexión GitHub disponible no permite leer Settings/Billing/Actions permissions ni branch protection. El Owner debe revisar GitHub Actions/entitlements o autorizar runner efímero aislado sin secretos de producción.

El estado del runner es un bloqueo de release, no una invitación a eliminar tests, cambiar `runs-on` a ciegas o fusionar sin evidencia.
