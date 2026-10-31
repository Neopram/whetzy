#!/usr/bin/env bash
# 53.14/53.15 (ADR-87 #2): extrae TODO el arte de las hojas v2 del dueño (ChatGPT/OpenAI,
# 2026-10-31, con su manifiesto C2PA) a las dos bibliotecas:
#   - docs/design/neon/v2/32-objetos-3d-v2.png  → frontend/public/arte/piezas/  (18 objetos 3D, 400 px)
#   - docs/design/neon/v2/31-iconos-v2-y-guia-de-estilo.png → frontend/public/iconos/v2/ (33 iconos, 160 px)
# Cajas fijas que dejan fuera el rótulo de cada celda; --alfa quita el fondo navy.
# La guía de estilo de la hoja 31 (tipografía, paleta, componentes, avatares) no es arte que
# se recorte: se implementa en tokens y componentes; los avatares son caras y no entran (solo Valeria).
set -euo pipefail
cd "$(dirname "$0")/../.."
S=scripts/iconos/hoja_a_webp.py
H32=docs/design/neon/v2/32-objetos-3d-v2.png
H31=docs/design/neon/v2/31-iconos-v2-y-guia-de-estilo.png

X32=("40,95,280,292" "285,95,525,292" "530,95,765,292" "770,95,1010,292" "1020,95,1255,292" "1265,95,1500,292")
fila() { local y0=$1 y1=$2; local out=(); for c in "${X32[@]}"; do IFS=, read -r a _ b _ <<<"$c"; out+=("$a,$y0,$b,$y1"); done; (IFS=';'; echo "${out[*]}"); }
python3 $S $H32 frontend/public/arte/piezas --px=400 --alfa --generada=2026-10-31 \
  nube_cubos_escudo,cubos_cristal,nube_rayo,nube_hexagono_cubos,nube_red_neuronal,nube_libro \
  --cajas="$(fila 95 292)"
python3 $S $H32 frontend/public/arte/piezas --px=400 --alfa --generada=2026-10-31 \
  nube_bombilla,grafico,servidor,escudo_medalla,serpiente_libro_medalla,candado_medalla \
  --cajas="$(fila 340 512)"
python3 $S $H32 frontend/public/arte/piezas --px=400 --alfa --generada=2026-10-31 \
  ia_asistente,documentos_llaves,ramas_nodos,tuberias,engranaje_ciclo,terminal \
  --cajas="$(fila 565 728)"

D=frontend/public/iconos/v2
X1=("25,135" "155,270" "285,400" "410,525" "530,645" "650,762")
X2=("795,905" "910,1020" "1030,1140" "1155,1265" "1275,1390" "1400,1510")
cajas() { local y0=$1 y1=$2 n=$3; shift 3; local xs=("$@") out=(); for ((i=0;i<n;i++)); do IFS=, read -r a b <<<"${xs[$i]}"; out+=("$a,$y0,$b,$y1"); done; (IFS=';'; echo "${out[*]}"); }
python3 $S $H31 $D --alfa --generada=2026-10-31 python_lapiz,python_engranaje,python_doc,herramientas,plano,red --cajas="$(cajas 58 156 6 "${X1[@]}")"
python3 $S $H31 $D --alfa --generada=2026-10-31 chip_engranaje,nube_cubos_medalla,python_doc_medalla,nube_cubos_estrella,escudo_candado,llaves_codigo --cajas="$(cajas 188 286 6 "${X1[@]}")"
python3 $S $H31 $D --alfa --generada=2026-10-31 terminal,arquitectura,globo_red,contenedores_sync --cajas="$(cajas 326 420 4 "25,140" "150,270" "285,400" "410,535")"
python3 $S $H31 $D --alfa --generada=2026-10-31 devops_ciclo,tuberias,analitica,nube_rayo,nube_hexagono,ramas --cajas="$(cajas 60 160 6 "${X2[@]}")"
python3 $S $H31 $D --alfa --generada=2026-10-31 docs_codigo,servidor_rayo,auditoria,tablero,seguridad_medalla,aprendizaje_medalla --cajas="$(cajas 195 297 6 "${X2[@]}")"
python3 $S $H31 $D --alfa --generada=2026-10-31 candado_medalla,ia_red_neuronal,base_conocimiento,idea,crecimiento --cajas="$(cajas 335 434 5 "${X2[@]}")"
