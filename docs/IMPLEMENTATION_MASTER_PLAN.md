# Plan maestro de implementación — Whetzy 2036 (serie 55)

> **Índice, no segunda fuente de verdad.** El estado, el criterio y la evidencia de cada bloque viven en el
> ledger: `python scripts/ledger.py series 54` (ADR-40). Las decisiones, en `docs/DECISIONS.md`. Aquí solo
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
