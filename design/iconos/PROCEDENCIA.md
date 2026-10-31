# Iconos propios: procedencia

## Desde 2026-10-30 (53.2, ADR-86 #6): iconos neón de ChatGPT

Los iconos de `frontend/public/iconos/` (`gamificacion/` 22, `tracks/` 35, `estados/` 12) son
los de las hojas neón que el dueño generó con IA en **ChatGPT (OpenAI)** el 2026-10-30 y subió
a `master` (`75b8ba8`). Las hojas originales están en `docs/design/neon/` y **conservan su
manifiesto C2PA de OpenAI**: tienen los bloques `caBX` y `c2pa` y la cadena `OpenAI`
(comprobado el 2026-10-30).

| Hoja | Iconos |
|---|---|
| `21-iconos-hoja1-juego.png` | los 22 de gamificación, en orden alfabético (ajustes … trofeo) |
| `22-iconos-hoja2-rutas-a.png` | track01–track18, en el orden de `tracks.json`; la celda 10 (track10) no se usa porque repite la de track08 |
| `23-iconos-hoja3-rutas-b.png` | track19–track23, track26–track30, track40–track46 |
| `25-iconos-hoja3-variante-saa.png` | solo la celda 11, nube sobre 3 cubos sin medalla: track10 (SAA-C03) |
| `24-iconos-hoja4-estados.png` | 12 de estado: acierto, fallo, reloj, empezar, salir, entregado, grafico, bandera, calendario, escudo, lupa, etiqueta (`StateIcon`) |

**Formato: WebP con transparencia, no SVG.** Son iconos con volumen, cristal y brillo, y
vectorizados (`hoja_a_svg.py`) se posterizan. `scripts/iconos/hoja_a_webp.py` recorta cada celda
y convierte el fondo navy en transparencia («color a alfa»), así que el halo queda
semitransparente y se ve sobre los dos temas. También quita la sombra oscura que las hojas
ponen alrededor de cada icono, que en claro era un halo sucio. Cada icono sale a 160 px, porque el
mayor uso es 72 px a densidad 2×. Ocupan unos 10 KB cada uno.

**Procedencia en cada fichero.** Cada WebP lleva en XMP un JSON con:
- `generado_con_ia`;
- herramienta y `proveedor: openai`;
- fecha, hoja de origen, SHA-256 de la hoja y celda;
- términos.

`frontend/src/test/iconosPropios.test.tsx` comprueba que lo lleve y que la hoja siga en el repo
con ese mismo SHA-256. Se vio fallar con 5 mutaciones: sin XMP, otro proveedor, otro SHA, un icono
de menos y un SVG suelto.

**Términos de OpenAI.** openai.com devuelve 403 a la sesión, así que no se pudieron leer de primera
mano. Se consultaron por búsqueda el 2026-10-30. Según las «Europe Terms of Use»:
- el usuario es dueño del Output en la medida que lo permita la ley;
- está prohibido presentar el Output como hecho por una persona;
- no se encontró una cláusula que prohíba quitar metadatos.

Aun así, la procedencia va dentro de cada icono y las hojas con C2PA se quedan en el repo.
Antes de un uso comercial, que el dueño lea los términos vigentes en
<https://openai.com/policies/eu-terms-of-use/>.

**Regenerar** (necesita Pillow, numpy y scipy):

```bash
python scripts/iconos/hoja_a_webp.py docs/design/neon/21-iconos-hoja1-juego.png frontend/public/iconos/gamificacion \
  ajustes,bombilla,bronce,cerebro,comodin,confeti,corona,creditos,diana,duelo,estrella,gema,graduacion,informe,libro,musculo,oro,plata,racha,rayo,simulacro,trofeo
python scripts/iconos/hoja_a_webp.py docs/design/neon/22-iconos-hoja2-rutas-a.png frontend/public/iconos/tracks \
  track01,track02,track03,track04,track05,track06,track07,track08,track09,-,track11,track12,track13,track14,track15,track16,track17,track18
python scripts/iconos/hoja_a_webp.py docs/design/neon/23-iconos-hoja3-rutas-b.png frontend/public/iconos/tracks \
  track19,track20,track21,track22,track23,track26,track27,track28,track29,track30,track40,track41,track42,track43,track44,track45,track46
python scripts/iconos/hoja_a_webp.py -- docs/design/neon/25-iconos-hoja3-variante-saa.png frontend/public/iconos/tracks \
  -,-,-,-,-,-,-,-,-,-,track10,-,-,-,-,-,-
python scripts/iconos/hoja_a_webp.py docs/design/neon/24-iconos-hoja4-estados.png frontend/public/iconos/estados \
  acierto,fallo,reloj,empezar,salir,entregado,grafico,bandera,calendario,escudo,lupa,etiqueta
```

Las celdas se detectan solas, y el script falla si no hay tantas como nombres. Un nombre `-` se
salta; si la lista empieza por `-`, va detrás de `--`.

El pendiente de `track15` (un pingüino parecido a Tux) desaparece: el icono neón es una terminal.

### Arte que no es icono: piezas 3D y portadas (`frontend/public/arte/`)

Misma procedencia, mismo XMP y misma guarda. El componente es `NeonArt.tsx`, visible en `/_ui`.

| Origen | Salida | Uso |
|---|---|---|
| `docs/design/neon/20-piezas-decorativas.png`, 12 celdas | `piezas/`, 320 px con alfa: cubo, cristal, cubo_frontal, cristal_chico, trio_cubos, lluvia_cubos, pedestal_redondo, pedestal_cuadrado, bloque_cubos, escudo, calendario, halo | `DecorPiece` |
| `docs/design/neon/00-maestra-hoy-rutas-practicar-quiz.png`, las 3 portadas de abajo | `portadas/programming`, `cloudInfra`, `security`: recorte fijo dentro del borde, sin quitar el fondo, ~405×422 | `TrackCover` de los campos con arte |

Los otros dos campos, `software` y `dataAi`, no tienen portada dibujada. `TrackCover` la compone en CSS con
la misma gramática:
- cuadrícula neón;
- halo del color del campo;
- pedestal;
- el icono de la ruta encima.

El fondo es `--le-art-bg`, navy en los dos temas como el arte, para que todas las portadas parezcan de la
misma serie.

```bash
python scripts/iconos/hoja_a_webp.py docs/design/neon/20-piezas-decorativas.png frontend/public/arte/piezas \
  cubo,cristal,cubo_frontal,cristal_chico,trio_cubos,lluvia_cubos,pedestal_redondo,pedestal_cuadrado,bloque_cubos,escudo,calendario,halo --px=320
python scripts/iconos/hoja_a_webp.py docs/design/neon/00-maestra-hoy-rutas-practicar-quiz.png frontend/public/arte/portadas \
  programming,cloudInfra,security --cajas="24,751,429,1173;449,751,846,1173;866,751,1271,1173"
```

---

## Hasta 2026-10-30: iconos de Canva (histórico)

Lo que sigue describe los SVG de Canva que los neón sustituyeron. Sus hojas siguen en
`hojas/` y `hoja_a_svg.py` sigue en el repo, pero ningún icono de la app sale ya de ahí.

Los iconos de `frontend/public/iconos/` sustituyen a los emoji, que cada sistema dibuja
distinto. **Están generados con IA** (Canva, `generate-image`) el 2026-10-18 y vectorizados
con `scripts/iconos/hoja_a_svg.py`. Decisión del dueño, 2026-10-18: iconos como SVG con la
procedencia documentada; la mascota, solo como boceto para un ilustrador (no entra aquí).

## Términos que aplican

[Canva AI Product Terms](https://www.canva.com/policies/ai-product-terms/), «effective as of
26 June 2026». Texto pegado por el dueño el 2026-10-18 (desde la sesión la página da 403).
Lo que importa aquí, citado:

- Propiedad: «you own your Output, except for any Output that modifies or incorporates
  Licensed Content». Las hojas se generaron solo con texto, sin contenido de la biblioteca.
- Uso: «You may use your Output for any lawful purpose, provided that you comply with these
  terms and that you accept that any such use is at your own risk.»
- No exclusivos: «outputs may not be unique, and other users may receive similar Outputs».
- Prohibido «Remove, alter, or disable any provenance or metadata tags from any AI-generated
  content, including but not limited to C2PA metadata». Por eso cada SVG lleva su procedencia
  en `<metadata>` (lo vigila `frontend/src/test/iconosPropios.test.tsx`).
- Prohibido «Mislead anyone that the content generated by AI Products is human-generated».
- Recomiendan «professional and independent advice before you … use any Output in a
  commercial context».

Según la ayuda de Canva (respuesta del Centro de Ayuda, 2026-10-18), una imagen generada con
su IA **no se puede registrar como marca** por no ser exclusiva: por eso la mascota no entra.

## Hojas de origen (`hojas/`)

| Hoja | Canva media id | Contenido |
|---|---|---|
| `MAHYWMbQrwM-gamificacion.jpg` | MAHYWMbQrwM | 16 iconos de gamificación, 4×4 |
| `MAHYWMr4et0-tracks-1.jpg` | MAHYWMr4et0 | track01–track12 |
| `MAHYWD1gfR0-tracks-2.jpg` | MAHYWD1gfR0 | track13–17, 19–21, 23, 26 (se descartan la ballena y el rombo: parecían logos) |
| `MAHYWO-ZzRc-tracks-3.jpg` | MAHYWO-ZzRc | track27–30, 40, 42–46 (se descarta la serpiente doble: parecía el logo de Python) |
| `MAHYWBbykx4-reemplazos.jpg` | MAHYWBbykx4 | track18 (cajas), track22 (nube con rayo), track41 (serpiente con libro) |
| `MAHZBQWWMdU-creditos.png` | MAHZBQWWMdU | `creditos` (2026-10-25, ADR-73) |
| `MAHZBTOEQQA-duelo.png` | MAHZBTOEQQA | `duelo` |
| `MAHZBdYteYU-simulacro.png` | MAHZBdYteYU | `simulacro` |
| `MAHZBYEq8aU-hoja-47.png` | MAHZBYEq8aU | hoja 3×2 de los seis; histórica: desde 2026-10-26 no sale ningún icono de ella (`MAHZBYEq8aU-hoja-47-x4.png` es la misma reescalada ×4) |
| `MAHZEhTYnjs-comodin.png` | MAHZEhTYnjs | `comodin` (2026-10-26: sustituye al de la hoja reescalada) |
| `MAHZErbhN1I-informe.png` | MAHZErbhN1I | `informe` (2026-10-26: ídem) |
| `MAHZF4orFPI-ajustes.png` | MAHZF4orFPI | `ajustes` (2026-10-26: ídem; con él, ninguno sale ya de la hoja) |

Las de 2026-10-25 (ADR-73) son las vistas previas de 200 px que devuelve el conector de Canva a la sesión (no deja descargar el original de 1536 px), con la hoja de 2026-10-18 como referencia de estilo. Las anteriores son los JPG que el dueño descargó de Canva y adjuntó en el chat: llegaron
recomprimidos (800 px de ancho, 550 la de gamificación) y **sin metadatos C2PA**; no se sabe
si los originales de Canva los traían. Los `procedencia-<id>.json` listan cada icono con su
celda y el SHA-256 de su hoja.

## Cómo se regeneran

```bash
python -m venv /tmp/v && /tmp/v/bin/pip install vtracer pillow   # vtracer: MIT
python scripts/iconos/hoja_a_svg.py design/iconos/hojas/MAHYWMbQrwM-gamificacion.jpg 4 4 \
  frontend/public/iconos/gamificacion racha,rayo,trofeo,oro,plata,bronce,corona,gema,estrella,confeti,diana,cerebro,bombilla,musculo,graduacion,libro \
  --media-id=MAHYWMbQrwM --generada=2026-10-18 --copia="…"
```

Un nombre `-` salta la celda. Fondo quitado por inundación desde el borde de la celda (por
color se comía el contorno oscuro); trazado en polígonos: 2–10 KB por icono. El fondo por
defecto es el navy de las hojas (`0A0E1A`); una imagen sobre otro fondo lo indica con
`--fondo=RRGGBB` (`ajustes`: `--fondo=FDFDFD`). Un hueco cerrado (el centro del engranaje)
no toca el borde y conserva el color del fondo.

## Pendiente

- Línea de créditos visible («iconos generados con IA»; hasta 2026-10-30 decía Canva, hoy son ChatGPT/OpenAI) y, si
  procede, matizar `legal.termsP8` («diseño … propiedad de Whetzy»): textos legales, los fija el dueño (ADR-55). A
  2026-10-31 ni `frontend/src/i18n` ni `legal.termsP8` (`es/common.json:805`) dicen que los iconos son de IA.
- ~~`track15` es un pingüino sobre una terminal; se parece a Tux.~~ Resuelto por 53.2: el icono neón de `track15` es una
  ventana de terminal (`frontend/public/iconos/tracks/track15.webp`).
- Los emoji que no tienen icono propio (⏱️, 🧪, avatares, landing) siguen como están.

### Bibliotecas v2 (53.14/53.15, 2026-10-31)

Las dos hojas v2 del dueño (`docs/design/neon/v2/`, ChatGPT/OpenAI, con su manifiesto C2PA) se extraen **enteras**
con `scripts/iconos/extraer_v2.sh`:

| Origen | Salida | Uso |
|---|---|---|
| `32-objetos-3d-v2.png`, 18 objetos | `frontend/public/arte/piezas/`, 400 px con alfa | `DecorPiece` |
| `31-iconos-v2-y-guia-de-estilo.png`, 16 «Básicos» + 17 «Avanzados» | `frontend/public/iconos/v2/`, 160 px con alfa | `IconV2` |

Cada caja deja fuera el rótulo de la celda. `--alfa` (nuevo en `hoja_a_webp.py`) quita el fondo navy dentro de
una caja fija. La celda 18 de «Avanzados» está vacía en la hoja («Vacío para futuro») y no se extrae.

Lo que no se recorta de la hoja 31:
- la guía de estilo (tipografía, paleta, espaciado, componentes y gráficos): va en tokens y componentes;
- los tres avatares: son caras, y la única cara permitida es la de Valeria.

`iconosPropios` comprueba que los nombres del tipo y los ficheros en disco coinciden.
