# Hoy por dominios (2026-10-26): antes y después

Capturas del bloque de Hoy que sustituye a «Tu territorio», ES/EN × 390/1280 px, tema oscuro,
contra el backend real con las respuestas de progreso simuladas (las mismas que
`e2e/hoy-contadores.spec.ts`). Solo se captura el bloque, no la pantalla entera.

- `antes-*`: «Tu territorio» en `master` (`dbf7057`): las 8 skills con más dominio en tarjetas iguales.
- `despues-*`: el bloque nuevo.
  - `modulo`: ruta de aprendizaje activa (SQL): una fila por módulo, con su banda, su evidencia y
    «Practicar» o «Empezar por la lección»; el módulo bloqueado dice su requisito y no tiene botón.
  - `dominio`: certificación activa (AWS CLF-C02): una fila por dominio del examen, ordenadas por
    peso, con «N % del examen», «a de b skills practicadas», la evidencia y «Practicar».

Las cifras son de ejemplo (rutas simuladas en el spec), no de ninguna cuenta real. Las bandas salen
de `bandForDomain` / `overallBand(bandForSkill)` (`lib/evidenceBand.ts`): «sin practicar» con 0
respuestas, «Evidencia insuficiente» con menos de 7, «Fuerte» con dominio ≥ 95 % y ≥ 70 % de aciertos
(o dominio «listo» del backend), «En desarrollo» el resto.
