# Whetzy — Track30 remediation review

**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA de entrada:** `f2e60c8180844aad3130ff791e2975f7e22be9e9`  
**Estado:** REMEDIATION IMPLEMENTED / VALIDATION PENDING / NO_GO

## Inventario verificado estáticamente

La inspección de la rama encontró 32 archivos de lección, ocho módulos de preguntas y un total de 420 preguntas distribuidas en 32 skills: cinco módulos de 60 preguntas y tres módulos de 40. En la lectura estructural de los 420 registros se observaron campos bilingües, cuatro opciones, claves válidas y ausencia de IDs o stems repetidos en ES y EN. Es una inspección estática, no una ejecución del loader ni una evaluación manual de cada distractor.

## Remediación aplicada

- 300 preguntas de los módulos 3001–3005: sustitución de la referencia genérica a Scrum Guides por citas temáticas concretas y ajustes de afirmaciones de Scrum 2020, Nexus, SAFe, Kano, RICE, velocity/throughput, Tuckman y deuda técnica.
- Nueve lecciones únicas corregidas/afinadas: 300201, 300202, 300203, 300204, 300402, 300403, 300501, 300502 y 300504.
- Correcciones adicionales: quitar el término obsoleto Development Team en preguntas, no definir Increment como potentially shippable/deliverable, eliminar el 5–10% como regla de refinement, distinguir Kano (satisfacción) de MoSCoW (prioridad), y presentar los scores de prioridad como heurísticas no universales.

## Guard automatizado

Se añadió `scripts/check_track30_release_gate.py` al workflow backend. Es offline y comprueba ocho módulos con recuentos previstos, 32 lecciones bilingües y una lección por cada skill, 420 preguntas/32 skills, campos obligatorios, cuatro opciones por idioma, clave correcta, IDs y stems duplicados, y al menos una URL HTTPS por pregunta/lección. Rechaza el root genérico de Scrum Guides.

No verifica similitud/plagio, exactitud de todas las afirmaciones, calidad pedagógica, traducción nativa, disponibilidad de fuentes o licencia legal de cada fuente. **No se ha ejecutado** porque los jobs CI permanecen queued.

## Decisión

`content/release_gates.json` conserva `track30.status=NO_GO`; remediation = `IMPLEMENTED_PENDING_VALIDATION`; `independent_review_completed=false`; `approved_at/by=null`.

La instrucción del dueño permitió implementar la remediación y la arquitectura, pero no fingir una firma independiente. Para avanzar a GO se requiere ejecutar el guard, content-loader y license gate en runner real, completar segunda revisión independiente de las 32 lecciones y 420 preguntas, y registrar revisor, alcance, evidencia y fecha. No es aprobación legal ni autorización de release.
