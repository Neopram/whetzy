# AGENTS.md — punto de entrada obligatorio para agentes

> **Estado:** contrato operativo compartido del repositorio.  
> **Revisado:** 2026-12-19.  
> **Propósito:** hacer que una sesión nueva pueda orientarse sin depender de conversaciones, memoria externa ni resúmenes antiguos.

## 1. Regla de entrada

Antes de inspeccionar en profundidad, planificar, editar o ejecutar tareas, todo agente que trabaje en este repositorio DEBE leer este archivo completo.

Este es el **único punto de entrada común**. No dupliques sus reglas en otros prompts: los archivos específicos de cada herramienta deben remitir aquí. Los documentos enlazados abajo siguen siendo las fuentes de autoridad de cada materia; este archivo determina el orden para encontrarlos y cómo resolver conflictos.

Adaptadores:
- Agentes que reconocen `AGENTS.md`: este archivo es su instrucción compartida.
- Claude Code: `CLAUDE.md` exige comenzar por este archivo y añade las reglas específicas de Whetzy.
- GitHub Copilot: `.github/copilot-instructions.md` remite a este archivo.
- Cualquier otra herramienta o agente: recibe la ruta `AGENTS.md` como lectura obligatoria antes de trabajar. La existencia de un archivo no puede forzar a una herramienta externa que no lo cargue automáticamente; su integración debe configurarse para leerlo.

## 2. Arranque obligatorio de cada sesión

No heredes como hechos el estado, la rama, los permisos, los bloqueos ni las tareas de una conversación anterior.

1. **Lee este archivo completo.**
2. Confirma la raíz del repositorio y ejecuta:
   ```bash
   git status --short
   git branch --show-current
   git fetch origin
   git log --oneline -5 origin/master
   ```
   Si no puedes ejecutar alguno de estos comandos, declara qué comprobación no pudiste hacer. No inventes el resultado.
3. Comprueba los Pull Requests abiertos y sus ramas antes de elegir una tarea o tocar archivos compartidos. Usa GitHub/gh disponible en el entorno. No incorpores el trabajo de otro PR por accidente.
4. Lee `CLAUDE.md` completo como reglas generales del proyecto, aunque no uses Claude. Es la política detallada de Whetzy; este archivo no la sustituye.
5. Lee en `docs/DECISIONS.md` las ADR aceptadas relevantes para la tarea, incluidas sus enmiendas posteriores. Comprueba si una decisión figura como propuesta, aceptada, sustituida o retirada.
6. Sitúate en el ledger, que es la fuente de verdad del trabajo pendiente:
   ```bash
   python scripts/ledger.py next
   python scripts/ledger.py blocked
   python scripts/ledger.py stats
   ``
   Después consulta `python scripts/ledger.py show <ID>` para la tarea elegida y, si hace falta, `series <N>`. **No leas `docs/AUTONOMOUS_STATE.md` entero**: es grande y debe consultarse por secciones o mediante el script.
7. Consulta las secciones pertinentes de `docs/ORCHESTRATOR.md` para el flujo de ejecución y de `docs/PROTOCOLO_VERIFICACION.md` para pruebas, evidencia y cierre.
8. Si hay trabajo paralelo, consulta `docs/SESIONES.md` y verifica el estado actual del issue #89 (bus de coordinación histórico del proyecto). No des por vigentes ramas, asignaciones o participantes enumerados en documentos antiguos.
9. Consulta `docs/CATALOGO_MAESTRO.md` para alcance, contenido, fuentes y criterios de catálogo. Consulta `docs/CONECTORES.md` antes de usar Railway, Sentry, PostHog u otros conectores.
10. Usa `docs/README.md` como índice para cualquier documento adicional. Los ficheros de `docs/archive/` son históricos: no son instrucciones vigentes salvo que un documento vivo los cite expresamente como evidencia.

## 3. Autoridad y resolución de contradicciones

Los documentos tienen autoridad por materia; no son una lista plana ni todos mandan sobre todo.

1. **Instrucción explícita y actual del propietario:** define el objetivo de esta sesión. No concede por sí sola permisos para operaciones que las reglas reservan al humano, salvo autorización explícita y concreta para esa operación.
2. **`docs/DECISIONS.md`:** fuente de decisiones aprobadas del propietario. La ADR aceptada más reciente y sus enmiendas prevalecen sobre resúmenes o decisiones antiguas. Una ADR propuesta no es una autorización.
3. **`CLAUDE.md`:** invariantes y reglas generales obligatorias del proyecto, excepto cuando una ADR posterior aceptada o una instrucción actual del propietario las haya sustituido explícitamente.
4. **`docs/CATALOGO_MAESTRO.md`:** define el alcance y las puertas de calidad del catálogo educativo; un plan o prompt no puede ampliar ese alcance por su cuenta.
5. **`docs/AUTONOMOUS_STATE.md`:** fuente de verdad para tareas, prioridades, dependencias, evidencia y bloqueos. Describe el estado del trabajo; no autoriza acciones ni sustituye las ADR.
6. **`docs/PROTOCOLO_VERIFICACION.md`:** manda sobre cómo verificar, demostrar evidencia y declarar `DONE`. Cuando contradiga a `ORCHESTRATOR.md` en materia de verificación, prevalece el protocolo.
7. **`docs/ORCHESTRATOR.md`:** procedimiento de trabajo y autonomía, subordinado a las decisiones, invariantes, permisos y protocolo de verificación anteriores. Una frase de autonomía no elimina un bloqueo humano.
8. **`docs/SESIONES.md` + coordinación vigente:** gobiernan la propiedad de archivos y el trabajo paralelo. Si el documento remite al issue #89, comprueba que sigue abierto y vigente; no reutilices una asignación antigua sin confirmarla.
9. **Prompts de arranque, handoffs, scorecards, STATUS y documentos históricos:** sirven como contexto, no como autoridad superior. Comprueba siempre sus fechas, rama, SHA y vigencia.

Si dos fuentes con autoridad equivalente se contradicen y no existe una enmienda clara, **no elijas arbitrariamente**: deja el trabajo afectado sin ejecutar, documenta la contradicción y márcalo como bloqueo para el propietario. No conviertas una suposición en una decisión.

## 4. Límites que toda sesión debe respetar

- Trabaja en una rama propia y abre un Pull Request por tema u oleada, con alcance pequeño y evidencia. Actualiza la rama según el procedimiento vigente antes de publicar cambios.
- **Nunca hagas push a `master`, nunca fusiones Pull Requests y nunca cambies la configuración de auto-deploy.** La fusión a `master` corresponde al propietario (ADR-45). Un push a `master` puede desplegar backend y frontend.
- No uses `--no-verify` ni omitas hooks o guardas para conseguir un resultado verde.
- No escribas en bases de datos de producción, no ejecutes pagos reales, no publiques en tiendas/redes, no cambies DNS, secretos, credenciales ni recursos externos, ni realices acciones irreversibles. Son operaciones reservadas al humano salvo autorización actual, explícita y específica.
- Antes de usar conectores, aplica `docs/CONECTORES.md`. Una capacidad técnica o credencial disponible no equivale a autorización.
- No cambies precios, prestaciones, planes, límites, jurisdicción, políticas legales ni decisiones de producto sin aprobación del propietario y reflejo correcto en ADR.
- No añadas contenido educativo sin fuente verificable, licencia compatible y paridad nativa ES/EN. Respeta las puertas de `CATALOGO_MAESTRO.md` y `PLAN_CONTENIDO.md`.
- No ejecutes migraciones destructivas ni uses `create_all`. Las migraciones de esquema siguen Alembic y el proceso de coordinación definido por el proyecto.
- No leas ni expongas secretos. Si detectas uno en el repositorio, no lo copies a logs, comentarios o respuestas; sigue el proceso de seguridad del proyecto.

## 5. Evidencia: cuándo una tarea está terminada

La regla es **evidencia ejecutable o no pasó**.

- Código escrito no equivale a funcionalidad verificada.
- Tests escritos no equivalen a tests ejecutados.
- Tests locales no equivalen a CI verde.
- Un build local no prueba que el cambio esté desplegado.
- Un PR abierto no está integrado.
- Un despliegue no está verificado en producción hasta comprobarlo de forma autorizada.

No marques una tarea como `DONE` sin cumplir `docs/PROTOCOLO_VERIFICACION.md`, incluida la verificación adversaria independiente que exige el protocolo. Si no se puede comprobar, degrada el estado a `BLOCKED`, `PARCIAL` o la categoría aplicable, explicando por qué. Nunca inventes resultados, fechas, porcentajes, métricas ni salidas de comandos.

Distingue siempre:
- `IMPLEMENTED`: cambio presente en código.
- `TESTED`: pruebas ejecutadas con resultado comprobable.
- `MERGED`: integrado en la rama de destino.
- `VERIFIED IN PRODUCTION`: comportamiento comprobado en producción de forma autorizada.

## 6. Selección y ejecución del trabajo

- Prioriza la tarea ejecutable de menor `PRI` en el ledger, respetando dependencias y bloqueos.
- No inventes un roadmap paralelo. Si aparece un P0 real (regresión grave, riesgo de seguridad o fallo visible que no puede esperar), regístralo con criterio de aceptación y evidencia antes de desplazar la prioridad.
- Antes de tocar un archivo compartido, comprueba quién lo posee, los PR abiertos y el mecanismo de coordinación vigente.
- Cambia una unidad pequeña, añade o actualiza pruebas con el código y ejecuta las guardas correspondientes a los archivos tocados.
- No declares que una suite completa pasó si solo ejecutaste un subconjunto.
- Si no puedes ejecutar tests, navegador, CI, conectores o verificaciones de producción, dilo expresamente y deja el estado como no verificado.

## 7. Cierre obligatorio de cada sesión

Entrega un resumen que permita a otra sesión continuar sin preguntarte qué ocurrió:

1. Rama y SHA de partida/final; PR creado o actualizado.
2. Archivos modificados y motivo.
3. Tareas del ledger afectadas y estado resultante.
4. Comandos ejecutados y salida real resumida; distingue local, CI y producción.
5. Verificación adversaria y resultado, o razón por la que quedó pendiente.
6. Bloqueos humanos, decisiones necesarias y riesgos conocidos.
7. Siguiente tarea sugerida según el ledger.

No presentes trabajo sin commit, sin evidencia o sin estado claro como terminado.

## 8. Mantenimiento de estas instrucciones

- `AGENTS.md` es el punto de entrada común; no crees otro manual paralelo.
- Si cambian las reglas, edita este archivo y los adaptadores mínimos que apuntan a él; no copies su contenido entero a otros archivos.
- Mantén `CLAUDE.md`, `.github/copilot-instructions.md`, `docs/ORCHESTRATOR.md`, `docs/PROMPT_CONTROL_TOTAL.md`, `README.md` y `docs/README.md` apuntando aquí.
- Antes de cambiar permisos, jerarquía o límites, exige una decisión explícita del propietario y registra la decisión cuando corresponda.
- Revisa y actualiza la fecha de revisión cuando cambie este contrato. No incluyas porcentajes ni snapshots de progreso que envejezcan.
