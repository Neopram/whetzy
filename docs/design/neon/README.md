# Maquetas «neón» (serie 53)

Generadas por el dueño con ChatGPT el 2026-10-30 y subidas a `master` en `75b8ba8`.
Son la referencia visual de la serie 53 (decisión del dueño del 2026-10-30, **ADR-86** en `docs/DECISIONS.md`). Se revisaron una por una contra la app real
en la sesión `dreamy-faraday`. El arte es generado con IA (ChatGPT, OpenAI): las hojas originales conservan su
manifiesto C2PA, y cada icono y pieza que sale de ellas lleva su procedencia en el propio WebP
(XMP; `design/iconos/PROCEDENCIA.md`, que dice también cómo se regeneran).

**Qué está aplicado y qué no.** El estado de cada oleada lo dice el ledger
(`python scripts/ledger.py series 53`), no este fichero. A 2026-10-31, en `master` están 53.1 (tokens y
componentes comunes), 53.2 (arte), 53.3 (landing y acceso), 53.4 (primer día) y el contenido de 53.5 y 53.6 (camino,
buscador de rutas, lección, quiz). Quedan 53.7–53.12.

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
