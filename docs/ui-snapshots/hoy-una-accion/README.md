# Hoy con una sola acción (2026-10-26, ADR-74): antes y después

Las 8 capturas de Hoy de la regresión visual (`e2e/visual.spec.ts`, caso `hoy`), ES/EN × oscuro/claro ×
390/1280 px. Son la primera pantalla, no la página entera, con los datos simulados de ese spec (una cuenta
«Ana» en la ruta Python con 3 repasos vencidos); las cifras no son de ninguna cuenta real. Los recuadros
magenta son las zonas que el spec tapa porque cambian solas (contadores de la barra superior y de misiones).

- `antes/`: Hoy en `master` (`3f651ad`): «Tu estado» y «Siguiente paso» arriba; debajo «Repaso pendiente»,
  «Tu racha» con sus hitos y la compra de comodines, «Otras rutas en curso», misiones, el resumen por dominio
  o módulo y «Herramientas»: cuatro llamadas a la acción a la vez.
- `despues/`: «Hoy toca» con una sola acción (aquí, «Repasar 3», porque hay repasos vencidos), «Tu estado»
  en una línea con «Ver detalle» y la tira de racha y misiones.

La insignia «Elo» solo existe en desarrollo (ADR-60); en producción la línea de «Tu estado» no la lleva.
