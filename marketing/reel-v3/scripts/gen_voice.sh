#!/usr/bin/env bash
# Sintetiza la locución del reel v3 con Piper (voz es_MX-claude-high), una frase por línea
# de tts/guion.txt → tts/l1.wav … tts/lN.wav.
#
# OJO: Piper NO es determinista (mete ruido aleatorio; tres pasadas de la misma frase dieron
# tres ficheros distintos el 2026-10-30). Por eso build.sh usa las tomas guardadas y solo
# llama a este script con --voz. Volver a ejecutarlo cambia la voz y los tiempos del vídeo.
#
# El modelo (~63 MB) no va en el repo: se descarga una vez a la caché, fuera del proyecto.
set -euo pipefail
cd "$(dirname "$0")/.."

CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/whetzy/piper"
VOZ="es_MX-claude-high"
URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high"
mkdir -p "$CACHE"
for f in "$VOZ.onnx" "$VOZ.onnx.json"; do
  [ -s "$CACHE/$f" ] || curl -sSL --fail -o "$CACHE/$f" "$URL/$f"
done
python3 -c "import piper" 2>/dev/null || { echo "Falta Piper: pip install piper-tts onnxruntime" >&2; exit 1; }

i=0
while IFS= read -r linea || [ -n "$linea" ]; do
  [ -z "$linea" ] && continue
  i=$((i + 1))
  echo "$linea" | python3 -m piper -m "$CACHE/$VOZ.onnx" --length-scale 1.0 --sentence-silence 0.22 -f "tts/l$i.wav" 2>/dev/null
  echo "tts/l$i.wav"
done < tts/guion.txt
