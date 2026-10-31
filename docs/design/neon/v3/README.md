# Maquetas «neón» v3 (2026-10-31): panel de escritorio y bibliotecas de iconos

El dueño subió tres imágenes a `frontend/` de `master` (commit `5c5ce473`, por la web de GitHub). Se
movieron aquí, que es donde viven las demás maquetas: en `frontend/` entrarían en el repo del cliente
sin que nada las use. Son arte generado con IA, como el resto de `docs/design/neon/`.

| Fichero | Qué es |
|---|---|
| `40-panel-inicio-escritorio.png` | Inicio a ancho de escritorio (1774 × 887): barra superior con 6 secciones, «Tu preparación», «Tu siguiente paso», «Tu progreso por dominio», racha, misiones, recompensas y una barra inferior de 7 elementos |
| `41-biblioteca-iconos-y-objetos-a.png` | Iconos principales (16) y extendidos (17), 36 objetos 3D, fondos, estados, elementos de interfaz y navegación |
| `42-biblioteca-iconos-y-objetos-b.png` | Iconos por familia (navegación, estados, certificaciones, rutas, quiz, contenido, plan, social, administración), objetos 3D y estados de dominio |

Cuál manda: ninguna de las tres sustituye a las láminas de `../README.md` hasta que el dueño lo decida
(ADR-86 y ADR-88). Son referencia de diseño, no una fuente de datos.

## Lo que se ve en la imagen y no cuadra con el repo

[Verified] = comprobado en `origin/master` de `5c5ce473`; [Visto] = visto en la imagen, sin contrastar con código.

- **Barra inferior de 7 elementos** (Hoy, Rutas, Practicar, Certificaciones, Ranking, Tienda, Yo). La app
  tiene 5 (`BottomNav.tsx`: home, tracks, practice, league, profile) [Verified]. «Tienda» choca con que la
  venta del marketplace sigue cerrada (ADR-70 #11).
- **Barra superior con 6 secciones y buscador** a ancho de escritorio. No encontré ninguna regla de
  escritorio en `components/layout`, `App.tsx` ni `global.css` [Verified]: la app es de una columna.
- **Texto de la imagen generada con errores.** En la hoja `42`: «ICONOS DE LA RLICACIÓN» y «Credificer»
  [Visto]. Nada de ese texto se copia: se reescribe.
- **«Evidencia insuficiente» en rojo y «En desarrollo» en ámbar**, con «Dominio fuerte» en verde. En el
  documento de especificación el dueño pidió azul/cian para «en desarrollo» y rojo suave para
  «evidencia insuficiente»: la imagen y el texto no coinciden en el color de «en desarrollo» [Visto].
- **«36 % de acierto»** con una barra: es el cociente aciertos/respondidas (23 de 64), que ADR-60 permite
  [Likely]. No es una probabilidad de aprobar.
- **Los números de la imagen son de ejemplo** (Ana, 64 respuestas, 12 habilidades, 45 min). No se copian.

## Lo que ya está hecho y no hay que rehacer

- Fondo `#0A0E1A` y tokens (`design-tokens.css`) [Verified]; campana fuera de la cabecera (ADR-86) [Verified].
- Hoy, Rutas y Practicar «idénticos a su lámina» (53.18, ADR-88); Quiz y Lección (53.5); Certificación (53.8).
- Familia de componentes compartidos de la serie 52 (`Surface`, `IconTile`, `StatTile`, …).

## Plan de actualización (propuesta; no se ha empezado ninguna fase)

Cada fase es un PR por pantalla con capturas antes y después, nivel 2 y §7 de otro agente. Las fases 1 a 3
tocan la UI de la serie 53, que lleva dreamy-faraday: se coordinan en #89 antes de tocar nada.

1. **Auditoría de diferencias, solo lectura.** Una tabla «imagen frente a código» de la pantalla Inicio:
   qué existe, qué contradice una ADR, qué es nuevo. Decide el dueño qué contradicciones ganan.
2. **Decisión del dueño, por escrito.** Cuatro cosas que condicionan todo lo demás:
   - ¿Barra inferior de 5 o de 7 elementos? ¿Entra «Tienda»?
   - Diseño de escritorio con barra superior: **el dueño lo confirmó (2026-10-31): `40` es cómo se ve Inicio en ordenador, distinto del móvil.** Queda por decidir si la barra de 7 elementos y «Tienda» valen para escritorio o solo para móvil.
   - ¿Manrope o la fuente actual? La app no usa Manrope hoy [Verified]; cambiarla toca las 160 capturas.
   - ¿Qué color lleva «en desarrollo», el ámbar de la imagen o el azul del texto?
3. **Inicio: tarjeta «Tu preparación» y «Tu progreso por dominio».** Estados con etiqueta de texto además
   del color, datos reales y nada de porcentajes del modelo (ADR-60).
4. **Biblioteca de iconos y objetos.** Comparar `41` y `42` con `public/arte/` y los iconos propios:
   sacar la lista de los que faltan, regenerar solo esos y no copiar el texto de las hojas.
5. ~~Escritorio con barra superior~~: descartado por el dueño. Queda la rejilla adaptativa de las tarjetas.
6. **Resto de pantallas por familia** (Rutas, Practicar, Quiz, Certificaciones, Perfil), con la regla
   anterior.

Criterio común de cierre (el del documento del dueño): mismos tokens en todas las pantallas, tarjetas
equivalentes con las mismas medidas, botones con las mismas alturas y estados, navegación sin contenido
tapado, y ninguna promesa de aprobado.

## Distribución de objetos e iconos por pantalla (propuesta)

El dueño entregó las hojas `41` y `42` «para distribuirlas con sabiduría». Regla de reparto: **cada pieza
aparece donde explica algo, una vez por pantalla**; los objetos 3D son decoración (ADR-87 #2), los
iconos de línea son interfaz, y nada de esto cubre texto (ADR-88: manda la función). La columna «en el
repo» sale de los nombres de `frontend/public/arte` e `iconos` en `5c5ce473` [Verified el nombre del
fichero; no he abierto cada imagen para confirmar que es la de la hoja].

| Pantalla | Pieza | En el repo |
|---|---|---|
| Inicio, cabecera «Tu preparación» | Nube con cubos y escudo | `arte/piezas/nube_cubos_escudo` |
| Inicio, «Tu siguiente paso» | Diana 3D | `iconos/gamificacion/diana` |
| Inicio, dominios (4 tarjetas) | Cubos de cristal · escudo · ramas y nodos · código y llaves | `cubos_cristal`, `escudo`, `ramas_nodos`, `documentos_llaves` |
| Inicio, racha | Calendario con llama | `arte/piezas/calendario`, `gamificacion/racha` |
| Inicio, recompensas | Gema y cubo | `gamificacion/gema`, `arte/piezas/cubo` |
| Inicio, cierre | Serpiente Whetzy | `serpiente_libro_medalla` |
| Rutas | Los 35 iconos de track (uno por ruta, ya asignados) | `iconos/tracks/track01…46` |
| Rutas, habilidad bloqueada / abierta / maestría | Candado, llave y medalla | `candado_medalla`, `iconos/v2/llaves_codigo` |
| Practicar | Diana, duelo, simulacro, comodín, lupa | `gamificacion/*`, `estados/lupa` |
| Quiz | Acierto, fallo, reloj, bandera (marcar) | `iconos/estados/*` |
| Lección | Libro, bombilla, terminal | `gamificacion/libro`, `bombilla`, `arte/piezas/terminal` |
| Certificaciones | Escudo con medalla, insignia, trofeo, graduación | `escudo_medalla`, `gamificacion/trofeo`, `graduacion` |
| Perfil y logros | Oro, plata y bronce, corona | `gamificacion/oro|plata|bronce|corona` |
| Planes y pagos | Créditos, gema | `gamificacion/creditos`, `gema` |
| Landing de escritorio | Halo, lluvia de cubos, pedestales, portadas | `arte/piezas/halo|lluvia_cubos|pedestal_*`, `arte/portadas/*` |
| Informes y estadísticas | Gráfico, analítica, informe | `arte/piezas/grafico`, `iconos/v2/analitica`, `gamificacion/informe` |
| Administración e instructor | Tablero, auditoría | `iconos/v2/tablero`, `auditoria` |

Los 33 iconos de la hoja `41` (Básicos 16 y Avanzados 17) ya existen en `iconos/v2` por nombre. Lo que
**puede** faltar son las familias de interfaz de la hoja `42`: navegación, estados, certificaciones,
quiz, contenido, plan y pagos, social y administración. No he comprobado cuáles existen ya como
componentes (`AppIcon`, `GameIcon`, `StateIcon`): es el primer trabajo de la fase 4.

Sin sitio asignado a propósito: la campana de notificaciones (ADR-86 la quitó de la cabecera) y
«Tienda» (la venta del marketplace sigue cerrada, ADR-70 #11).

## Decisiones del dueño del 2026-10-31 (chat; pendientes de transcribir a una ADR)

Transcritas tal cual las dio el dueño. Responden a las cuatro preguntas de la fase 2 del plan.

1. **Barra inferior: 5 elementos** (Hoy, Rutas, Practicar, Ranking, Tú). Sin «Tienda» en la navegación
   principal: si se desarrolla, va dentro de «Tú» o en una sección secundaria. Iconos de línea propios,
   sin emojis. Pestaña activa: fondo azul eléctrico con degradado cian-azul y brillo sutil. No cambia la
   estructura de navegación.
2. **Diseño adaptativo.** Contenido con ancho máximo y centrado; las tarjetas adaptan su distribución. Misma
   estructura y jerarquía en móvil y escritorio. **La barra superior de escritorio queda descartada** (el dueño,
   2026-10-31, según dreamy-faraday): no se construye.
3. **Tipografía global: Manrope.** H1 32 px · H2 24 · H3 de tarjeta 18 · título secundario 16 · texto 14
   · auxiliar 12 · etiquetas y chips 11-12. Pesos: 800 titulares, 700 secciones, 600 tarjetas y botones,
   500 navegación y etiquetas, 400 descriptivo. No se mezclan tipografías.
4. **Estados:** en desarrollo `#20C5F5` · fuerte `#20D99A` · evidencia insuficiente `#F16B73` · sin
   practicar `#8491A8` · en espera `#64748B`. El rojo no indica «no practicado», solo error o evidencia
   insuficiente.

Sistema visual global: fondo `#0A0E1A`, secundario `#101A30`, tarjetas `#121E35`, bordes `#1D477A`,
azul `#087BFF`, cian `#00D5FF`, violeta `#885BFF`, texto `#F3F6FF` y `#A3B2CC`. Espaciado 4, 8, 12, 16, 24,
32 y 48. Radios: 16 estándar, 20 tarjetas principales, 12-14 botones. Padding 20; separación entre
tarjetas 16 y entre secciones 32-48. Transiciones de 180-250 ms. Una sola fuente de tokens: ninguna
página inventa tamaños, colores ni sombras.

### Lo que esto cambia en el repo [Verified: `design-tokens.css`, `BottomNav.tsx`, `5c5ce473`]
- **Navegación:** coincide con los 5 elementos actuales; no hay barra superior de escritorio.
- **Fondo `#0A0E1A`:** ya es `--le-bg`. El resto de la paleta, los radios y los tamaños de letra hay que
  compararlos con `design-tokens.css`; no lo he hecho valor por valor.
- **Manrope:** no está en `frontend/src` ni en `index.html`. Alojarla en local (sin CDN de terceros: hay
  una guarda `check-no-third-party`) y regenerar las 160 capturas, declaradas.
- **Cifras de ADR vigentes que chocan:** ADR-86 (cabecera común sin campana) y ADR-88 (idéntico a la
  maqueta: manda la función). Quedan por reconciliar con estas decisiones en la ADR.
- Sin sitio: la campana y «Tienda» (ver arriba).
