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
   - ¿Existe un diseño de escritorio con barra superior, o se mantiene la columna única?
   - ¿Manrope o la fuente actual? La app no usa Manrope hoy [Verified]; cambiarla toca las 160 capturas.
   - ¿Qué color lleva «en desarrollo», el ámbar de la imagen o el azul del texto?
3. **Inicio: tarjeta «Tu preparación» y «Tu progreso por dominio».** Estados con etiqueta de texto además
   del color, datos reales y nada de porcentajes del modelo (ADR-60).
4. **Biblioteca de iconos y objetos.** Comparar `41` y `42` con `public/arte/` y los iconos propios:
   sacar la lista de los que faltan, regenerar solo esos y no copiar el texto de las hojas.
5. **Escritorio**, solo si la decisión 2 lo pide: cabecera superior y rejilla de varias columnas.
6. **Resto de pantallas por familia** (Rutas, Practicar, Quiz, Certificaciones, Perfil), con la regla
   anterior.

Criterio común de cierre (el del documento del dueño): mismos tokens en todas las pantallas, tarjetas
equivalentes con las mismas medidas, botones con las mismas alturas y estados, navegación sin contenido
tapado, y ninguna promesa de aprobado.
