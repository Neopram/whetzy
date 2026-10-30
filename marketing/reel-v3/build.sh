#!/usr/bin/env bash
# Regenera el reel v3 entero con un solo comando, desde la raíz del repo:
#   bash marketing/reel-v3/build.sh              → recortes, tiempos, audio, HTML y vídeo
#   bash marketing/reel-v3/build.sh --sin-video  → igual, sin el render (que tarda ~4,5 min)
#   bash marketing/reel-v3/build.sh --voz        → además vuelve a sintetizar la voz (cambia: Piper no es determinista)
# Necesita: python3 con Pillow y numpy, node con playwright, ffmpeg, y `npm ci` en frontend/ (fuentes).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
VOZ=0; VIDEO=1
for a in "$@"; do
  case "$a" in
    --voz) VOZ=1 ;;
    --sin-video) VIDEO=0 ;;
    *) echo "opción desconocida: $a" >&2; exit 2 ;;
  esac
done

python3 "$DIR/scripts/crop_assets.py"
[ "$VOZ" = 1 ] && bash "$DIR/scripts/gen_voice.sh"
python3 "$DIR/scripts/build_timeline.py"
python3 "$DIR/scripts/mix_audio.py"
python3 "$DIR/scripts/inject_tl.py"
sha256sum "$DIR/video/audio3.wav"
if [ "$VIDEO" = 1 ]; then
  node "$DIR/video/render3.js" "$DIR/entregados/whetzy-reel-certificacion.mp4"
fi
