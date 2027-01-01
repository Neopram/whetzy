# Estado verificado de Whetzy — 1 de enero de 2027

**Corte de evidencia:** 2027-01-01 20:25 UTC  
**Repositorio:** [Neopram/whetzy](https://github.com/Neopram/whetzy)  
**SHA de `master` observado:** `a52359abf23ab60bfe34fe646edafcba956c8923`  
**Alcance:** estado de integración, CI y bloqueos observados por GitHub. Este documento no certifica producción ni sustituye los informes de seguridad.

## 1. Integrado en master

- **#529 — actualización de dependencias frontend:** fusionado antes de este corte.
- **#523 — protección de IP y webhooks de pagos:** fusionado en `a52359abf23ab60bfe34fe646edafcba956c8923`. El merge commit fue firmado y GitHub lo verificó como válido. Su CI exacto terminó con los cuatro jobs en verde: backend, frontend, E2E y Android ([run 53188865806](https://github.com/Neopram/whetzy/actions/runs/53188865806)).

## 2. PR abiertos con CI nuevo en curso

Los resultados que siguen pertenecen al SHA exacto indicado. Mientras los workflows no terminen, no se consideran aceptados ni listos para merge.

| PR | HEAD | Run exacto | Estado observado |
|---|---|---|---|
| #528 — 18 dependencias Python | `dc0fbeb8e9a22d45bf70ab9e7ad23f478f036611` | [53193363653](https://github.com/Neopram/whetzy/actions/runs/53193363653) | Android y frontend verdes; backend y E2E en curso |
| #530 — sandbox JavaScript de origen opaco | `01e99b194819e4cb2b95d157ae0e0d5d1de7cad4` | [53193689747](https://github.com/Neopram/whetzy/actions/runs/53193689747) | Android y frontend verdes; backend y E2E en curso |
| #520 — entrada obligatoria para agentes | `d5317c8330cb88e533b5fee4814d9dbfdc6ca08b` | [53194497647](https://github.com/Neopram/whetzy/actions/runs/53194497647) | Backend, frontend, E2E y Android en curso |
| #490 — registro histórico de horas | `820dc0cdf532bd48cc9bc9e3e6f1784eb95711cf` | [53194522017](https://github.com/Neopram/whetzy/actions/runs/53194522017) | En cola al corte |

#528 y #530 fueron actualizados para incluir el master posterior a #523. #520 y #490 también se actualizaron sobre ese mismo SHA. Cualquier nuevo movimiento de master exige volver a comprobar la base y el CI exactos antes del merge.

## 3. P0 de sandbox

[Issue #492](https://github.com/Neopram/whetzy/issues/492) continúa abierto.

#530 añade el iframe sandboxed de origen opaco y nuevas defensas contra serialización abusiva y concurrencia. El navegador no ofrece una cuota dura de memoria para estos workers. La aceptación exige que el CI exacto termine en verde, que los resultados/trazas de Chromium, Firefox y WebKit se revisen y que el riesgo residual de memoria tenga aceptación explícita. No declarar cerrado el P0 solo porque el código o las pruebas unitarias existan.

## 4. PR bloqueados o que requieren reconciliación

- **#527 — sincronización documental anterior:** la versión inicial bajaba `CATALOG_QUESTIONS` de 14.531 a 14.021 y sustituía snapshots posteriores. Se retiraron esos cambios de cifras y catálogo de esta propuesta. Este PR se ha reducido a este documento de estado, que debe mantenerse ligado a evidencias exactas.
- **#489 — transformación de 508 archivos:** permanece Draft y NO-GO. Su último CI exacto conocido ([47519416723](https://github.com/Neopram/whetzy/actions/runs/47519416723)) falló en backend y E2E. No integrar por volumen de commits.
- **#516 — candidato de integración de 647 archivos:** permanece Draft y no está autorizado para validación completa mientras el checkpoint `QA-01-004` siga `TO_AUTHOR` / `validation_mode=deferred`. Se han documentado defectos estáticos en las ramas Paddle y una incompatibilidad entre dos definiciones/migraciones de `billing_provider_events` frente a #523. Requiere censo de autoría, reconciliación de una sola migración/modelo y apertura formal del gate antes de cualquier aceptación.
- **WAOS #505 → #506 → #507 → #508 → #509 → #510 → #511 → #512 → #515:** es un stack de PRs, no nueve cambios independientes sobre master. Los últimos workflows exactos conocidos son fallidos; #510 falló además su suite específica de gobernanza/orquestación/evidencia/conectores. No fusionar la cadena hasta actualizarla sobre una base válida y conseguir pruebas exactas verdes de cada nivel y del conjunto.
- **#527 no debe restaurar contadores estáticos antiguos ni sobrescribir el catálogo público.** Los valores que constaban en master al corte eran 35 tracks, 224 módulos, 963 IDs de skill y 14.531 preguntas; el archivo maestro marca algunos recuentos de lecciones/glosario como snapshots, no como una auditoría recién ejecutada.

## 5. Protección de ramas

En la consulta administrativa, GitHub seguía devolviendo `master.protected=false`; el ruleset `Security` estaba con `enforcement=disabled`. Esto no invalida el resultado de los tests, pero sí es un riesgo de gobernanza. Habilitar revisiones obligatorias y status checks en GitHub antes de continuar con fusiones de mayor alcance. Ningún script debe utilizar `--admin`, forzar actualizaciones ni saltarse CI.

## 6. Regla de aceptación

Una PR solo puede considerarse candidata a merge cuando:

1. Está abierta, no Draft o ha sido marcada Ready tras la revisión correspondiente.
2. Su base es la rama actual y no hay conflictos.
3. Todos los checks publicados sobre su HEAD exacto terminaron satisfactoriamente.
4. No quedan revisiones `CHANGES_REQUESTED`.
5. Si es parte de un stack, sus dependencias ya están integradas en el orden correcto.
6. Los artefactos y los riesgos residuales relevantes se han revisado.

**Estado global al corte:** #523 y #529 están integrados. #528, #530, #520 y #490 están siendo revalidados. #492 sigue abierto. #489, #516 y el stack WAOS no están autorizados para una fusión ciega.