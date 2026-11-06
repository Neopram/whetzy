# Maquetas «neón» v3 (2026-10-31 y 2026-11-02): escritorio y bibliotecas

Cuatro imágenes que subió el dueño a `master` por la web de GitHub. Este README sustituye al del mismo nombre de la
rama sin fusionar `claude/youthful-allen-i8k7zb-neon-v3`, al que apunta ADR-93: si esa rama se fusiona, hay que
quedarse con este fichero y descartar el suyo. Son arte generado con IA, como el resto de
`docs/design/neon/`. Ninguna sustituye a las láminas de `../README.md` salvo lo que dice «Decisiones» más abajo
(ADR-86 y ADR-88).

| Fichero | Qué es | Subida |
|---|---|---|
| `40-panel-inicio-escritorio.png` | Inicio a ancho de escritorio (1774 × 887): barra superior de 6 secciones, «Tu preparación», «Tu siguiente paso», «Tu progreso por dominio», fila de racha, misiones y recompensas, y barra inferior de 7 | 2026-10-31 (`5c5ce473`) |
| `41-biblioteca-iconos-y-objetos-a.png` | Iconos «Básicos» (16) y «Avanzados» (17), objetos 3D, fondos, estados y elementos de interfaz | 2026-10-31 |
| `42-biblioteca-iconos-y-objetos-b.png` | Iconos por familia (navegación, estados, certificaciones, rutas, quiz, contenido, plan, social, administración) y objetos 3D | 2026-10-31 |
| `43-panel-inicio-escritorio-b.png` | Variante de `40` (misma medida, 1774 × 887). Estaba en `frontend/` con el nombre «Neon Cloud Certification Dashboard.png» (`7b145b8f`, 2026-11-02) y se movió aquí | 2026-11-02 |

## Diferencias entre `40` y `43`

Comparadas a ojo, sin medir (la medida por cuadrícula de ADR-88 #3 queda para cuando se construya):

- `43` **no tiene la tercera fila** de `40` (racha, misiones diarias, recompensas y la serpiente).
- Los botones «Practicar dominio» son de contorno en `43` y van rellenos en `40`.
- Las dos llevan la misma barra superior de 6 secciones («Inicio, Certificaciones, Rutas, Practicar, Ranking, Tienda»)
  y la misma barra inferior de 7 («Hoy, Rutas, Practicar, Certificaciones, Ranking, Tienda, Yo»).

## Decisiones del dueño

Transcritas del chat de la sesión de interfaz (2026-11-06); no se ha ampliado nada.

1. **Se mantiene ADR-93 #1: la maqueta `43` no se construye.** La barra inferior sigue con 5 pestañas, sin «Tienda»
   (la venta del marketplace sigue cerrada, ADR-70 #11) y sin barra superior. `40` y `43` sirven de referencia de
   composición del Inicio de escritorio, no de navegación.
2. **Escritorio adaptativo.** Contenido centrado con ancho máximo y rejilla en Rutas, Practicar, Quiz,
   Certificaciones y Perfil, como el Inicio de 53.22 y sin barra superior. **Esto contradice la frase final de
   ADR-93 #1** («la app sigue siendo de una columna»). `DECISIONS.md` es un fichero compartido: la enmienda la
   registra la sesión coordinadora (ver el PR de esta oleada). Hasta entonces manda esta línea, que es posterior.
3. **Tema claro:** sigue lo ya decidido en ADR-86 #5 (se deriva en código y se enseña en capturas antes de pedir la
   fusión). No hay maqueta clara.

Lo que `40` y `43` pintan y **no se copia** (ADR-60, ADR-87 #11, ADR-88 #2):

- «45 min tiempo estimado» y «12 habilidades por reforzar»: no existe el dato ni el cálculo (53.22 ya lo dejó fuera).
- «Tienda» y las 7 pestañas.
- Los números del ejemplo (Ana, 64 respuestas, 539 XP): son de muestra.
- El «36 % de acierto» solo vale como cociente aciertos/respondidas (ADR-60), nunca como probabilidad de aprobar.

## Qué está aplicado a 2026-11-06

- **Sistema v3 (53.19, ADR-93):** Manrope, la escala 32/24/18/16/14/12/11, la paleta, los cinco estados y el radio de
  tarjeta de 20, todo en `frontend/src/styles/design-tokens.css`. Las notas antiguas que decían «Inter única» o
  «Manrope no está» ya no valen.
- **Biblioteca v3 (53.20):** 65 iconos en `frontend/public/iconos/v3/` y 62 piezas en `frontend/public/arte/piezas/`,
  con procedencia en `design/iconos/PROCEDENCIA.md` y la guarda `iconosPropios`.
- **Inicio de escritorio (53.22):** rejilla de tres filas a partir de 64 rem, sin barra superior. El ancho lo decide
  `matchMedia('(min-width: 64rem)')` en `HomeScreen.tsx` y un `@media` en `HomeScreen.module.css`; el hook `useWide`
  y el atributo `data-wide` de la entrada de STATUS se retiraron en `80c56f15` por un salto de maquetación.
- **Falta** (ledger, `python scripts/ledger.py series 53`): los componentes de 53.13 b, el reparto de piezas por
  pantalla (53.14), las hojas de estados de 53.9–53.12, 53.15–53.17 y el escritorio del resto de pantallas.

## Reparto de piezas por pantalla (propuesta, sin decidir)

Regla: **cada pieza aparece donde explica algo, una vez por pantalla**. Los objetos 3D son decoración (ADR-87 #2),
los iconos de línea son interfaz y nada cubre texto (ADR-88 #2). La primera versión de esta tabla es de la sesión
coordinadora (rama `claude/youthful-allen-i8k7zb-neon-v3`, sin fusionar). Aquí se conserva el reparto y se
**corrigen las rutas**: se comprobó el 2026-11-06 que cada fichero de la columna «Fichero» existe en `frontend/public/`.
No se ha abierto cada imagen para confirmar que es la de la hoja.

| Pantalla | Pieza | Fichero |
|---|---|---|
| Inicio, «Tu preparación» | Nube con cubos y escudo | `arte/piezas/nube_cubos_escudo.webp` |
| Inicio, «Tu siguiente paso» | Diana | `iconos/gamificacion/diana.webp` |
| Inicio, dominios | Cubos de cristal, escudo, ramas y nodos, documentos y llaves | `arte/piezas/cubos_cristal.webp`, `iconos/estados/escudo.webp`, `arte/piezas/ramas_nodos.webp`, `arte/piezas/documentos_llaves.webp` |
| Inicio, racha | Calendario y racha | `iconos/estados/calendario.webp`, `iconos/gamificacion/racha.webp` |
| Inicio, recompensas | Gema y cubo | `iconos/gamificacion/gema.webp`, `arte/piezas/cubo_frontal.webp` |
| Inicio, cierre | Serpiente Whetzy | `arte/piezas/serpiente_libro_medalla.webp` |
| Rutas | Un icono por ruta (35) | `iconos/tracks/` |
| Rutas, habilidad bloqueada, abierta y con maestría | Candado con medalla y llaves | `iconos/v2/candado_medalla.webp`, `iconos/v2/llaves_codigo.webp` |
| Practicar | Diana, duelo, simulacro, comodín, lupa | `iconos/gamificacion/{diana,duelo,simulacro,comodin}.webp`, `iconos/estados/lupa.webp` |
| Quiz | Acierto, fallo, reloj, bandera (marcar) | `iconos/estados/{acierto,fallo,reloj,bandera}.webp` |
| Lección | Libro, bombilla, terminal | `iconos/gamificacion/{libro,bombilla}.webp`, `iconos/v2/terminal.webp` |
| Certificaciones | Escudo con medalla, insignia, trofeo, graduación | `arte/piezas/escudo_medalla.webp`, `iconos/v3/cert_insignia.webp`, `iconos/gamificacion/{trofeo,graduacion}.webp` |
| Perfil y logros | Oro, plata, bronce, corona | `iconos/gamificacion/{oro,plata,bronce,corona}.webp` |
| Planes y pagos | Créditos y gema | `iconos/gamificacion/{creditos,gema}.webp` |
| Landing de escritorio | Halo, lluvia de cubos, pedestales, portadas | `arte/piezas/{halo,lluvia_cubos,pedestal_redondo,pedestal_cuadrado}.webp`, `arte/portadas/` |
| Informes y estadísticas | Gráfico, analítica, informe | `iconos/estados/grafico.webp`, `iconos/v2/analitica.webp`, `iconos/gamificacion/informe.webp` |
| Administración e instructor | Tablero y auditoría | `iconos/v2/tablero.webp`, `iconos/v2/auditoria.webp` |

Sin sitio asignado a propósito: la campana de notificaciones (ADR-86 la quitó de la cabecera) y «Tienda».

Los iconos de las familias de `42` (navegación, estados, certificaciones, rutas, quiz, contenido, plan, social,
administración) ya están como `IconV3` (53.20). El reparto de esos 65 por pantalla lo hace la oleada 53.14.
