> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

> **Alcance:** registro documental. No se corrige ningún documento vivo ni código en esta tarea; se anota qué sigue pendiente.

# WHETZY — Registro de discrepancias históricas

Estados: **Resuelta** (corregida y documentada), **Pendiente** (sigue sin resolver), **Retirada** (afirmación mía que ya no se sostiene). La columna *Clase* usa las etiquetas del conjunto: Verificado, Parcialmente verificado, No verificado, Obsoleto, Contradictorio.

| ID | Tema | Qué dicen las fuentes | Clase | Estado y siguiente paso |
|---|---|---|---|---|
| D-01 | Estado del CI de GitHub | `CLAUDE.md` (≈ línea 50): ningún job recibe runner desde 2026-10-01 · ledger `docs/AUTONOMOUS_STATE.md:582` (H.13): **CERRADA** 2026-10-22, runners de vuelta · observado 2026-11-02: 25 de 25 runs recientes en `failure` en 3–32 s | Contradictorio | **Pendiente.** La causa no está verificada. El ledger («cerrada») está desactualizado frente a la observación |
| D-02 | Arranque con `alembic stamp head` | `docs/RUNBOOK.md:209` lo afirma · `backend/scripts/` no contiene `stamp` (búsqueda, esta misión) · ADR-3 ya lleva el aviso «Sustituida» | Obsoleto | **Pendiente** en RUNBOOK (documento vivo ajeno; no se edita en esta tarea) |
| D-03 | ¿Todos los endpoints de Command Center exigen dueño y 2FA? | `docs/COMMAND_CENTER.md:20` lo afirma · rutas con `X-Admin-Key` (analytics, content, push) no exigen 2FA | Contradictorio | **Pendiente** en COMMAND_CENTER |
| D-04 | Dónde vive la comparación en tiempo constante | `docs/COMMAND_CENTER.md:72-81` la ubica en `content.py` y `push.py` · hoy está en `core/admin_auth.py` | Obsoleto | **Pendiente** |
| D-05 | Comentario sobre `jwt_version` al activar 2FA | `auth.py:350` dice que se sube · `enable_2fa` (`core/security.py:668-693`) no lo hace | Contradictorio (comentario vs código) | **Pendiente** (hallazgo S-4; sin corregir) |
| D-06 | Dos funciones llamadas `require_admin` | `api/v1/endpoints/admin.py:66-78` (alias de `require_owner`) y `core/admin_auth.py:116` (HMAC o clave); `authz.py` las trata igual | Contradictorio (nomenclatura) | **Pendiente**; ver R-2 en duplicación |
| D-07 | Deriva modelo/BD | `alembic check` sobre una BD migrada muestra tablas de pago sin migración y `CASCADE` real no declarado en los modelos (cuerpo del PR #408) | Contradictorio | **Pendiente**; causa y efecto no verificados (D-1 en BD) |
| D-08 | Opción C de ADR-98 frente al tamaño del examen | ADR-98: ocultar también el tamaño del examen · rama `cifras-free`: la API lo sigue enviando (necesario para simulacros) | Contradictorio (decisión vs implementación) | **Pendiente de decisión del dueño** (cuestión abierta) |
| D-09 | Informe de la sesión «Código visual de tarjeta» | Dice: «2 cambios de comportamiento» y «30 merges sin base» · no existe rama ni artefacto que los identifique | No verificado | **Pendiente** |
| D-10 | Informe de la sesión «Sobreescrituras de código en repo» | Su rama `claude/fervent-dirac-bncy96` no existe en `origin` | No verificado | **Pendiente** |
| D-11 | Plan de contenido de 20.170 líneas | La sesión «Contenido con Haiku 5.5 — Plan C» dice haberlo entregado como adjunto · no está en el repositorio | Parcialmente verificado | **Pendiente** (copia fiable: el adjunto del dueño) |
| D-12 | ADR nº 99 | La rama `admin-hmac` añade un ADR con ese número · en `master` el último es el 98 | Pendiente de integración | **Pendiente**; comprobar unicidad antes de cualquier integración |
| D-13 | Cifras de migraciones | Mi cifra «71 migraciones» (error de expresión regular) · real: 76 lineales, una cabeza | Resuelta | **Resuelta** (corregida en esta misión) |
| D-14 | Sesiones de la cuenta | Mi afirmación «no hay otras sesiones» (por `ListAgents` vacío) · `list_sessions` mostró 10 | Resuelta | **Resuelta** (corregida en el inventario) |
| D-15 | Recuento de TODOs | Mi primer `grep` dio 1 (falso positivo en «MÉTODO») · real: 0 | Resuelta | **Resuelta** |
| D-16 | Detección del nivel 2 en ejecución | Usé `pgrep -f`, que se detecta a sí mismo · método corregido: `ps -eo etime,args` con patrón anclado | Resuelta | **Resuelta** |
| D-17 | Recuento de etiquetas V/L/G/N del cuadro v1 | Dije 42/52/18/8 · recontado por código: 37/61/17/5 | Resuelta | **Resuelta** (corregido en el chat y en el cuadro) |
| D-18 | «40 dimensiones nuevas» | El encargo hablaba de 40 IDs · tras el contraste: 9 nuevas, 23 amplían, 2 fusiones, 6 diferidas | Resuelta | **Resuelta**; 129 evaluables |
| D-19 | Media global de 68 % | La publiqué en el cuadro v1 como orientación · incompatible con la regla de no usar porcentajes manuales | Retirada | **Resuelta** (retirada en v2) |
| D-20 | `admin_signing.py` | El agente de seguridad dice que no existe en `master` · existe en la rama `admin-hmac` | Resuelta | **Resuelta** (solo en rama) |
| D-21 | `docs/ARCHITECTURE.md` frente a la realidad | No se contrastó línea a línea en esta misión | No verificado | **Pendiente** |
| D-22 | Pruebas de seguridad | Se listan rutas de test pero no se leyó su contenido ni se ejecutaron | No verificado | **Pendiente** |

**Totales:** 22 entradas · Resueltas/Retiradas: 8 · Pendientes: 14.

**Cómo se mantiene:** al resolver una, se cambia su estado y se cita la evidencia (commit o comando); nunca se borra la fila.
