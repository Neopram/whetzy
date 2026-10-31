# Reel v3 — «¿Te estás preparando para una certificación?»

Vídeo vertical de 53,5 s (1080×1920, 30 fps) para Reels/TikTok/Shorts, hecho el 2026-10-30 en la
sesión `dreamy-faraday`. Explica el método adaptativo con palabras simples, con locución,
subtítulos y música propia. Las pantallas salen de las maquetas neón (`docs/design/neon/`).

## Regenerarlo

Desde la raíz del repo:

```bash
bash marketing/reel-v3/build.sh              # todo: recortes, tiempos, audio, HTML y vídeo (~5 min)
bash marketing/reel-v3/build.sh --sin-video  # sin el render
bash marketing/reel-v3/build.sh --voz        # además resintetiza la voz (cambia el resultado)
```

Requisitos:

- python3 con Pillow y numpy;
- node con `playwright` y Chromium;
- ffmpeg;
- `npm ci` en `frontend/`, para las fuentes.

Comprobado el 2026-10-30: con las tomas de voz guardadas, el comando reproduce **byte a byte** el
`audio3.wav` y el `entregados/whetzy-reel-certificacion.mp4` originales:

- `audio3.wav`: SHA-256 `1dc479cc6aba5cda…`
- `whetzy-reel-certificacion.mp4`: SHA-256 `488a63108ea9d8bb…`

**Piper no es determinista.** La misma frase sintetizada tres veces dio tres ficheros distintos.
Por eso la voz va guardada en `tts/l1…l10.wav` y solo se regenera con `--voz`.

## Qué hay

| Ruta | Qué es |
|---|---|
| `build.sh` | El comando único |
| `scripts/crop_assets.py` | Recorta las maquetas (coordenadas medidas a mano) y quita el fondo al logo y a los cubos |
| `scripts/gen_voice.sh` | Síntesis con Piper, voz `es_MX-claude-high`; descarga el modelo a `~/.cache/whetzy/piper` |
| `scripts/build_timeline.py` | Calcula cuándo suena cada frase → `video/tl3.json` |
| `scripts/mix_audio.py` | Voz, colchón (La m–Fa–Do–Sol) y golpes en los cortes → `video/audio3.wav` |
| `scripts/inject_tl.py` | Mete los tiempos en `video/reel3.html` → `video/reel3b.html` |
| `tts/guion.txt`, `tts/l*.wav` | Guion y tomas de voz guardadas; `tts/muestras/` son pruebas de voces |
| `video/reel3.html` | Todas las escenas, textos, subtítulos y efectos, en una función `render(t)` |
| `video/render3.js` | Chromium fotograma a fotograma → ffmpeg (H.264 CRF 18 + AAC) |
| `video/reel.html`, `reel2.html`, `render.js`, `render2.js`, `preview*.js` | v1 y v2, como se hicieron. Llevan rutas absolutas de la sesión |
| `video/a/` | Recortes de maquetas. `build.sh` los regenera idénticos |
| `entregados/` | Los cuatro MP4 entregados: v1 30 s, v2 45 s y 15 s, v3 |

`video/audio3.wav`, `video/reel3b.html` y las fuentes de `video/a/` se generan y no se suben.

## Licencias y procedencia

- **Voz:** Piper `es_MX-claude-high`. Su ficha dice que el dataset es Apache-2.0
  (`huggingface.co/rhasspy/piper-voices`, `es/es_MX/claude/high/MODEL_CARD`). La ficha no
  dice de qué modelo base sale, así que el uso comercial no está confirmado al 100 %.
- **Fuentes:** Bricolage Grotesque e Inter, de `@fontsource-variable` (OFL-1.1).
- **Pantallas y piezas 3D:** arte generado con IA (ChatGPT) por el dueño; ver `docs/design/neon/README.md`.
- **Logo:** el oficial, de `design/brand/whetzy-logo-dark.png`.
- **Música y golpes:** sintetizados en `mix_audio.py`, sin muestras de terceros.
