# Landing sobre Evidencia (2026-10-26, ADR-80 §E, fila 49.3): antes y después

Cuatro capturas de la regresión visual (`e2e/visual.spec.ts`, caso `landing`): ES claro y EN oscuro, a
1280 y 390 px. Son la primera pantalla, con el mismo Chromium y en el mismo entorno, así que la comparación
no mezcla diferencias de entorno.

- `antes/`: `master` (`9f5f397c`). Titular «Aprende Python, IA y ciberseguridad…», «Empieza gratis» en la
  barra y en el hero, y una pregunta de ejemplo dibujada (`print(len("Python"))`).
- `despues/`: titular «Prepárate para tu certificación. Sabrás cuándo estás listo.», botón principal «Crea tu
  cuenta y haz la prueba de nivel» con la nota de que la prueba pide cuenta, la barra solo con «Entrar», y
  una pregunta real de CLF-C02 (`q080102004`) que se puede responder.

Lo que no sale en estas capturas, porque está por debajo de la primera pantalla: la franja de
certificaciones, el bloque por dominio con `ExamMap` y la demo ya respondida. Los cubren
`landing.evidencia.test.tsx` y `e2e/landing-movil.spec.ts`.
