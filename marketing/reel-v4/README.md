# Reel v4 — «El requisito»

Vídeo vertical de 40 s (1080×1920, 30 fps) y su corte de 15 s, para Reels, TikTok y Shorts. Se hizo
el 2026-10-30 en la sesión `dreamy-faraday`.

La historia: Valeria ve una oferta de empleo que exige CompTIA Security+. Se encuentra con 1.200
páginas y ninguna dirección. Whetzy aprende dónde falla y la lleva ahí. Termina con el resultado
del simulacro y el logo.

- **Voz:** Kokoro.
- **Audio:** ambiente, efectos y música sintetizados aquí.
- **Pantallas:** salen de las maquetas neón aprobadas (`docs/design/neon/`).

## Regenerarlo

Desde la raíz del repo:

```bash
bash marketing/reel-v4/build.sh              # todo: recursos, tiempos, audio, HTML y los dos vídeos (~5,5 min)
bash marketing/reel-v4/build.sh --sin-video  # sin los renders
bash marketing/reel-v4/build.sh --voz        # además resintetiza la voz con Kokoro
bash marketing/reel-v4/build.sh --recorte    # además vuelve a recortar a Valeria del fondo (rembg)
python3 marketing/reel-v4/scripts/verify4.py # verificación del MP4 de 40 s (código 1 si falla)
```

Requisitos:

- python3 con Pillow y numpy, node con `playwright` y Chromium, ffmpeg, y `npm ci` en `frontend/` (fuentes).
- Para `--voz` y `--recorte`: un entorno de Python 3.12 fuera del repo, en `~/.cache/whetzy/venv-tts312`,
  con `kokoro`, `rembg` y espeak-ng del sistema. Ver la cabecera de `scripts/gen_voice.py`.

**Clip opcional.** Si existe `video/valeria_intro.mp4` (un clip de Kling o Hailuo), `build.sh`
extrae sus fotogramas a `video/clip/`. Esos fotogramas sustituyen a la foto en dos escenas:

- escena 1: segundos 0–3 del clip;
- escena 3: segundos 3–6 del clip, y después se congela.

Probado el 2026-10-30 con un patrón de prueba de ffmpeg. Al quitar el clip, `reel4b.html` y
`tl4.json` vuelven a ser idénticos byte a byte.

## Guion y tiempos

| Escena | Ventana | Imagen | Texto en pantalla |
|---|---|---|---|
| 1 | 0–3 s | Valeria en la biblioteca, luz del móvil en la cara | — |
| 2 | 3–6 s | Móvil con la oferta; barrido sobre «Certificación CompTIA Security+ (obligatoria)» | Requisito: Security+ |
| 3 | 6–10 s | Primer plano; la pantalla se apaga (clic) | — |
| 4 | 10–14 s | Libros vistos desde arriba, golpe grave | 1.200 páginas. Cero dirección. |
| 5 | 14–17,5 s | Quiz de la maqueta: acierto con onda | — |
| 6 | 17,5–21 s | Evidencia por dominio, en cascada | Se adapta a ti |
| 7 | 21–26 s | Valeria → Misiones del día (en la pausa) → Valeria | — |
| 8 | 26–30,5 s | Valeria con luz dorada; la música sube | — |
| 9 | 30,5–34 s | Pantalla de bloqueo con aviso sobre el resultado desenfocado; campanilla | Security+ · Lista. |
| 10 | 34–40 s | Logo oficial y whetzy.com sobre negro; corte seco de la música | — |

El dueño confirmó el reparto del tiempo el 2026-10-30: la escena 3 pasa a 4 s y la 10 a 6 s.

El corte de 15 s usa estos tramos, en orden: 3–5,4 s, 6–9,6 s, 14–17 s y 34–40 s (escenas 2, 3, 5 y 10).

Los subtítulos se cortan en la pausa medida de cada toma y después por frases. Una frase de más
de 7 palabras va en dos mitades.

## Comprobado el 2026-10-30

- **ffprobe.** Las dos versiones salen en H.264, 1080×1920 y 30 fps, con AAC estéreo a 48 kHz:
  - 40 s: duración 40,000000 y 1.200 fotogramas;
  - 15 s: duración 15,000000 y 450 fotogramas.
- **`verify4.py`.** Las 9 tomas de voz caen en el MP4 donde dice `tl4.json`, con 0,0 ms de desfase.
  En las 9 escenas el subtítulo pasa de apagado a encendido al empezar la voz.
- **El verificador vigila.** Se probó con dos MP4 mutados:
  - audio retrasado 100 ms: mide +99,3 ms y da FALLO;
  - vídeo retrasado 300 ms: mide −300 ms y da FALLO.
- **Fallo encontrado y corregido.** La primera versión del verificador no veía el audio retrasado:
  medía +21 ms y daba OK. Ahora suma el `start_time` de las pistas.
- **Audio.** `build.sh --sin-video` reproduce `audio4.wav` idéntico, con SHA-256 `a3f1c0f21399e755…`.
- **Vídeo.** Un segundo render de 40 s sale idéntico byte a byte al entregado, con SHA-256
  `154192d9fe9a6176…`. Kokoro no se ha probado como determinista; por eso la voz va guardada en
  `tts/kokoro/` y solo se regenera con `--voz`.
- **Fotogramas.** Uno por escena, en `entregados/fotogramas/`.

## Qué hay

| Ruta | Qué es |
|---|---|
| `build.sh` | El comando único |
| `scripts/cut_valeria.py` | Recorta la foto por encima de la cintura (deja fuera la marca de agua) y quita el fondo blanco con rembg (`isnet-general-use`) |
| `scripts/prep_assets.py` | Regenera los recortes del v3 y copia los que usa el v4 |
| `scripts/gen_voice.py` | Locución con edge-tts, Kokoro o XTTS-v2 (comparación de la Fase B); la elegida es Kokoro `ef_dora` con fonetización `es-419` |
| `scripts/build_timeline4.py` | Ventanas fijas, inicio de la voz, pausa medida → `video/tl4.json` |
| `scripts/mix_audio4.py` | Voz, ambiente de biblioteca, clic, golpe, piano y drone, campanilla, corte seco → `video/audio4.wav` y `audio4_corte.wav` |
| `scripts/inject_tl4.py` | Mete los tiempos en `video/reel4.html` → `video/reel4b.html` |
| `scripts/verify4.py` | Fase D: sincronía de voz y subtítulos sobre el MP4, y fotogramas |
| `tts/guion4.txt`, `tts/kokoro/s*.wav` | Guion y tomas de voz guardadas; `tts/edge/` son las muestras de la comparación |
| `video/reel4.html` | Las 10 escenas en una función `render(t)` y el corte en `renderCut(t)` |
| `video/render4.js` | Chromium fotograma a fotograma → ffmpeg (H.264 CRF 18 + AAC); con `--t` saca PNG sueltos |
| `video/a/valeria.webp`, `valeria_cut.png` | La foto de Valeria que dio el dueño y su recorte |
| `entregados/` | Los dos MP4 y los 10 fotogramas de verificación |

Estos ficheros se generan y no se suben:

- `video/audio4*.wav`;
- `video/reel4b.html`;
- `video/clip/`;
- las fuentes de `video/a/`.

## Decisiones tomadas sin consultar (el dueño dijo «sé creativo, decide»)

- **Valeria.** Es la única cara del vídeo, sacada de la foto del dueño. Solo se recorta, se escala
  y se mueve. Encima lleva luz suave (brillo y contraste leves; tono dorado en la escena 8). No hay
  ningún filtro que cambie el rostro.
- **Fondos y libros.** Están dibujados en CSS porque el conector de Canva agotó su cuota.
- **Escena 9.** El texto pedido tenía 5 palabras y se acortó a «Security+ · Lista.» para cumplir la
  regla de 4 palabras como máximo. El aviso de la pantalla de bloqueo es genérico: la app no tiene
  ese texto de notificación.
- **Oferta de empleo (escena 2).** Es UI genérica dibujada en HTML, no la de ninguna web real.

## Licencias y procedencia

- **Voz:** Kokoro-82M, pesos Apache-2.0 (`huggingface.co/hexgrad/Kokoro-82M`).
- **Recorte:** rembg (MIT) y el modelo `isnet-general-use`.
- **Fuentes:** Bricolage Grotesque e Inter, de `@fontsource-variable` (OFL-1.1).
- **Pantallas:** arte generado con IA (ChatGPT) por el dueño. Son maquetas aprobadas, todavía no la
  app publicada; ver `docs/design/neon/README.md`.
- **Logo:** el oficial.
- **Foto de Valeria:** la dio el dueño. Su procedencia y licencia las conoce él.
- **Audio:** ambiente, efectos y música están sintetizados en `mix_audio4.py` con semilla fija, sin
  muestras de terceros.
