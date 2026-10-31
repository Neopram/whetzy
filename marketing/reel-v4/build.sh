#!/usr/bin/env bash
# Regenera el reel v4 «El requisito» con un solo comando, desde la raíz del repo:
#   bash marketing/reel-v4/build.sh              → recortes, tiempos, audio, HTML y los dos vídeos (40 s y 15 s)
#   bash marketing/reel-v4/build.sh --sin-video  → igual, sin los renders
#   bash marketing/reel-v4/build.sh --voz        → además vuelve a sintetizar la voz con Kokoro
#   bash marketing/reel-v4/build.sh --recorte    → además vuelve a recortar a Valeria del fondo (rembg)
# Si existe video/valeria_intro.mp4 (clip de Kling/Hailuo), sus fotogramas sustituyen a la foto en las
# escenas 1 (0–3 s del clip) y 3 (3–6 s del clip).
# Necesita: python3 con Pillow y numpy, node con playwright, ffmpeg, `npm ci` en frontend/ (fuentes) y,
# para --voz y --recorte, el entorno ~/.cache/whetzy/venv-tts312 (ver scripts/gen_voice.py y cut_valeria.py).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PY312="${PY312:-$HOME/.cache/whetzy/venv-tts312/bin/python}"
VOZ=0; VIDEO=1; RECORTE=0
for a in "$@"; do
  case "$a" in
    --voz) VOZ=1 ;;
    --recorte) RECORTE=1 ;;
    --sin-video) VIDEO=0 ;;
    *) echo "opción desconocida: $a" >&2; exit 2 ;;
  esac
done

[ "$RECORTE" = 1 ] && "$PY312" "$DIR/scripts/cut_valeria.py"
python3 "$DIR/scripts/prep_assets.py"
rm -rf "$DIR/video/clip"
if [ -f "$DIR/video/valeria_intro.mp4" ]; then
  mkdir -p "$DIR/video/clip"
  ffmpeg -v error -i "$DIR/video/valeria_intro.mp4" -vf "fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" \
    -q:v 2 "$DIR/video/clip/%04d.jpg"
fi
[ "$VOZ" = 1 ] && "$PY312" "$DIR/scripts/gen_voice.py" kokoro
python3 "$DIR/scripts/build_timeline4.py"
python3 "$DIR/scripts/mix_audio4.py"
python3 "$DIR/scripts/inject_tl4.py"
sha256sum "$DIR/video/audio4.wav" "$DIR/video/audio4_corte.wav"
if [ "$VIDEO" = 1 ]; then
  mkdir -p "$DIR/entregados"
  node "$DIR/video/render4.js" "$DIR/entregados/whetzy-reel-v4-40s.mp4" render 40 "$DIR/video/audio4.wav"
  node "$DIR/video/render4.js" "$DIR/entregados/whetzy-reel-v4-15s.mp4" renderCut 15 "$DIR/video/audio4_corte.wav"
fi
