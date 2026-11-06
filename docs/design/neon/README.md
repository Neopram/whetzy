# Maquetas «neón» (serie 53)

Generadas por el dueño con ChatGPT el 2026-10-30 y subidas a `master` en `75b8ba8`.
Son la referencia visual de la serie 53 (decisión del dueño del 2026-10-30, **ADR-86** en `docs/DECISIONS.md`). Se revisaron una por una contra la app real
en la sesión `dreamy-faraday`. El arte es generado con IA (ChatGPT, OpenAI): las hojas originales conservan su
manifiesto C2PA, y cada icono y pieza que sale de ellas lleva su procedencia en el propio WebP
(XMP; `design/iconos/PROCEDENCIA.md`, que dice también cómo se regeneran).

**Qué está aplicado y qué no.** El estado de cada oleada lo dice el ledger
(`python scripts/ledger.py series 53`), no este fichero. A 2026-11-06 el ledger da 9 de 19 filas DONE (53.0–53.8: tokens y
componentes comunes, arte, landing y acceso, primer día, camino y catálogo, quiz, volver mañana y certificarse).
Siguen en DOING 53.13 (sistema v2), 53.14 (bibliotecas v2), 53.15 (landing v2) y 53.18 (fidelidad por pantalla); en
TODO, 53.9–53.12, 53.16 y 53.17. Las filas 53.19–53.22 (sistema v3, biblioteca v3, «vender el resultado» e Inicio de
escritorio) están en `docs/STATUS.md`, todavía no en el ledger.

## Las que mandan

| Fichero | Qué es | Oleada |
|---|---|---|
| `00-maestra-hoy-rutas-practicar-quiz.png` | Lámina maestra aprobada: Hoy, Rutas, Practicar, Quiz y 3 portadas | N1 |
| `01-lamina1-nucleo.png` | Rutas, Camino, Detalle de habilidad, Catálogo, Hoy certificación, Misiones | N5, N7, N8 |
| `02-lamina2-quiz.png` | Lección (salida), Quiz (acierto, fallo, salir), Resumen, Fin de sesión, Recuento | N5, N6 |
| `03-lamina3-certificacion.png` | Certificación, Simulacro en curso, Confirmar, Resultado | N8 |
| `10-estados-sistema.png` | Estados: botones, opción de quiz, chips, tarjetas, barra inferior, campos | N1 |
| `11-landing.png` | Landing a 390 px | N3 |
| `20-piezas-decorativas.png` | Cubos, pedestales, bloque, escudo, calendario, halo | N2 |
| `21`–`24-iconos-hoja*.png` | Hojas de iconos 1 (juego), 2 y 3 (rutas) y 4 (estados) | N2 |
| `25-iconos-hoja3-variante-saa.png` | Solo su celda 11 (nube sobre 3 cubos): icono de AWS Solutions Architect | N2 |
| `24b-iconos-hoja4-estados-variante.png` | Variante de la hoja 4; ningún icono sale de ella (`PROCEDENCIA.md` toma los de estado de `24-…`) | — |

### v2 (2026-10-31, ADR-86 #8 y ADR-87)

| Fichero | Qué es | Oleada |
|---|---|---|
| `v2/30-landing-v2.png` | Landing v2: hero con el móvil y los cubos, campos, motor, planes, FAQ y CTA. Se copia el diseño, no los datos (ADR-87 #11) | 53.15 |
| `v2/31-iconos-v2-y-guia-de-estilo.png` | Iconos «Básicos» (16) y «Avanzados» (17), más la guía de estilo | 53.13, 53.14 |
| `v2/32-objetos-3d-v2.png` | 18 objetos 3D decorativos: biblioteca `public/arte/`, no iconos (ADR-87 #2) | 53.14 |

### v3 (2026-10-31 y 2026-11-02, ADR-93)

Cuatro imágenes de escritorio y bibliotecas; el detalle, las decisiones del dueño y el reparto de piezas por
pantalla están en **`v3/README.md`**.

| Fichero | Qué es | Oleada |
|---|---|---|
| `v3/40-panel-inicio-escritorio.png` | Inicio de escritorio con la fila de racha, misiones y recompensas | 53.22 (hecho) |
| `v3/41-…-a.png`, `v3/42-…-b.png` | Bibliotecas de iconos y objetos 3D | 53.20 (hecho), 53.14 |
| `v3/43-panel-inicio-escritorio-b.png` | Variante de `40` sin esa fila. **No se construye** (barra de 7 y «Tienda» chocan con ADR-93 #1): es referencia | — |

`descartadas/` guarda las versiones anteriores que el dueño corrigió (logos de marca, textos o
comportamientos inventados). No se usan.

## Qué no se copia aunque salga en una maqueta

Los datos y el comportamiento son los de la app: CLF-C02 son 65 preguntas y 90 minutos, los dominios
son los del examen y el simulacro no corrige pregunta a pregunta. Tampoco se copian:

- porcentajes del modelo (ADR-60);
- logos de marcas, ni la campana de notificaciones (la cabecera lleva 🔥, ⚡ y ⚙);
- textos que la app no dice («1 h de estudio», «tu progreso no se guardará»).

El logo y el icono de la app son los oficiales.

**Sin maqueta.** Ninguna de las de la tabla de arriba es del Marketplace (el enlace «Catálogo de cursos» de Yo abre
`MarketplaceScreen`): queda en la fila 53.12 y se hace con el sistema ya construido. No lo confundas con «Catálogo de
rutas» (lámina 1, cuadro 4), que es la pantalla de Rutas y ya lleva su buscador.

`inventario-*.png` son las capturas de la app antes de la serie (2026-10-25/26) y los 71 iconos que
usaba, para comparar antes y después.

## Inventario de fidelidad (ADR-88, 2026-10-31)

Cada pantalla de `frontend/src/pages/` con la maqueta que la define:

| Pantalla | Maqueta | Anchura y tema |
|---|---|---|
| Landing | `v2/30-landing-v2.png` (y la antigua `11-landing.png` a 390 px) | escritorio, oscuro |
| Hoy (`HomeScreen`) | `00`, `01` (Hoy de certificación y misiones) | 390, oscuro. **Construida idéntica a `00` (53.18, #384)** |
| Rutas, catálogo, camino y detalle (`TracksScreen`) | `00`, `01` | 390, oscuro. **Construida con `01` (53.18, #384)** |
| Practicar (`PracticeScreen`) | `00` | 390, oscuro. **Construida con `00` (53.18, #384)** |
| Quiz, resumen, fin de sesión y recuento (`QuizScreen`) | `00`, `02` | 390, oscuro. **Construido con `02` (53.18, #384)** |
| Lección (`LessonScreen`) | `02` (salida) | 390, oscuro. **Construida con `02` (53.18, #384)** |
| Certificación: simulacro, confirmar y resultado (`MockExamScreen`, `ReadinessScreen`) | `03` | 390, oscuro. **Simulacro construido con `03` (#387); Preparación con el lenguaje neón (ADR-89)** |
| Estados comunes (botones, opción, chips, campos, barra) | `10` | 390, oscuro |

**Sin maqueta** (25), **construidas con el lenguaje neón sin lámina previa (ADR-89, 2026-10-31)**:
- acceso, correo verificado y contraseñas;
- onboarding y prueba de nivel;
- liga, duelo y perfil público;
- yo, estadísticas y cartera;
- checkout y certificado;
- examen del track, informe de dominio y evidencia;
- playground y proyecto;
- marketplace e instructor;
- legal, estado, borrar cuenta y admin.

**Sin maqueta en ninguna pantalla:** el tema claro, y el escritorio de todas las pantallas salvo Inicio (que tiene
`v3/40`). Decisión del dueño del 2026-11-06 (`v3/README.md`): el escritorio es adaptativo, con contenido centrado y
rejilla como el Inicio de 53.22, y sin barra superior; el tema claro se deriva en código (ADR-86 #5).

### Láminas derivadas (ADR-88 #4, opción B)

| Lámina | Pantallas | Estado |
|---|---|---|
| `derivadas/d1-primer-contacto.png` | Acceso (métodos y correo), correo verificado, ¿olvidaste tu contraseña?, revisa tu correo, contraseña nueva | aprobada por el dueño (31-10) y construida en el #384 |
