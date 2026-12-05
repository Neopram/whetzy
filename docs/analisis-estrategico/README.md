# Análisis estratégico

`00-auditoria-e2e.html` es la única página de esta carpeta que se ha **medido**: sale de
leer el árbol y de ejecutar los guardias y las suites el 2026-09-19, más peticiones reales
contra producción. Empieza por ahí.

Las otras cuatro son análisis de negocio escritos el 2026-09-18 con el modelo Fable 5.1 en
una sesión interactiva del dueño. **No son documentos normativos** y su estado del producto
venía de una memoria del 08-sep: cada una lleva arriba un aviso con lo que hoy sabemos que
es falso. Si algo ahí contradice a la auditoría, al ledger o a un documento vivo del índice
`../README.md`, gana el otro.

| Fichero | Qué contiene |
|---|---|
| `00-auditoria-e2e.html` | **Estado medido**: contenido, backend, frontend, producción, guardias y lo que no está demostrado |
| `01-como-funciona-y-competencia.html` | Arquitectura resumida, posición competitiva (44/100, techo ≈ 66), probabilidad por segmento |
| `02-proyeccion-ingresos-1k-20k.html` | Neto mensual/anual a 1 K · 5 K · 10 K · 15 K · 20 K usuarios con suscripciones + certs + bootcamps async |
| `03-hito-1M-usuarios.html` | Escenario hipotético a 1 M usuarios con live bootcamps e instructor marketplace |
| `04-coste-desbloqueo-total.html` | Tres caminos (solo · híbrido · equipo), coste por pieza en tres tiers, techo de calidad |

## Errata del 18-sep (se mantiene por trazabilidad)

Los HTML se escribieron desde una memoria del estado del proyecto **del 2026-09-08**.
Entre esa fecha y el 18-sep el proyecto avanzó ~10 series. Afirmaciones que hoy son
**falsas** y que cualquier lector debe ignorar:

| Afirmación en el HTML | Realidad (ledger, 2026-09-18) |
|---|---|
| «Stripe / RevenueCat NO construidos» | 7.2 Stripe checkout+webhook **DONE** (test-mode); 7.3 entitlements **DONE**; 17.14 IAP `HUMAN-BLOCKED` (cuentas) |
| «Solo 3 ficheros de tests; test infra es la mayor deuda» | Q.1–Q.10 **DONE**: 24 unit + 28 integration + 16 e2e; cobertura backend 83 % (11.5) |
| «`exec_correct` viene del cliente — hay que cerrarlo» | 2.3 **DONE**: validación server-side |
| «Login social pendiente» | 19.1 GitHub+Google **DONE** (`48bd81c`); 19.2 Apple `HUMAN-BLOCKED` (H.2) |
| «Onboarding, reset de contraseña, email transaccional no existen» | P.1–P.4 **DONE** |
| «Apps nativas Capacitor pendientes» | 7.5 **DONE** (Android; iOS bloqueado por H.14, sin Xcode) |
| «Observabilidad pendiente» | 6.1–6.7 **DONE** (JSON logs, OTEL, Prometheus, Sentry-compatible, rate limiting) |
| «Accesibilidad WCAG pendiente» | 9.2 **DONE** (axe); 9.7 audit con lector real `HUMAN-BLOCKED` |
| «Legal básico pendiente» | 9.4 **DONE** pero `legal/*.md` aún dice «Learning Engine» y lista planes que no existen → Serie 20/21 |
| «1.253 preguntas» | 10.989 preguntas · 35 tracks · 723 skills el 2026-09-30 (`python scripts/catalog_coverage.py`) |
| Metas de catálogo en cursos o por volumen fijo | ADR-54 (2026-10-01): forma única 32 skills × 10 preguntas por track, certificaciones con práctica ≥ máx(300, 3 × examen) y simulacro reservado de 2 × examen, tracks por demanda medida (sustituye el suelo y el ideal de ADR-53) |
| «Marketplace de certificaciones = Fase 10 pendiente» | La «fase 10» ya no existe como plan: 10.1–10.3 **DONE** (schema, 300 Q AWS CP, simulacro). El marketplace es la **serie 28**; no se abre antes de ≥ 100 usuarios activos (ADR-47); plan Creador y 80/20 en ADR-41 |

Lo que **sigue siendo válido**: el marco competitivo (distribución 34 %, techo ≈ 66
sin usuarios), las proyecciones de ingresos por escala (dependen de conversión, no
del estado del código), la secuencia Tier 1 → distribución → Tier 2 → Tier 3, y la
conclusión de que la única variable que mueve el marcador es la distribución.


## Referencia estratégica vigente — 2026-11-29

El alcance actualizado de producto está en `../WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` y el plan de doce oleadas en `../WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md`. Los análisis históricos de esta carpeta siguen sin ser normativos y no deben prevalecer sobre el ledger, ADRs, auditoría de código o fuentes actuales.
