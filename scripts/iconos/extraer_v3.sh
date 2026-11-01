#!/usr/bin/env bash
# 53.20 (ADR-93, plan de 2026-10-31): extrae los objetos 3D nuevos de la biblioteca v3 del dueño
# (docs/design/neon/v3/42-biblioteca-iconos-y-objetos-b.png, ChatGPT/OpenAI, 2026-10-31) a
# frontend/public/arte/piezas/ (400 px, fondo navy convertido en alfa). Las cajas salen de detectar
# cada objeto por columnas de brillo en su banda (fila sin rótulo); los que ya existían en la
# biblioteca (cubos de cristal, tuberías, nube con rayo) no se repiten. El texto de la hoja no se copia.
set -euo pipefail
cd "$(dirname "$0")/../.."
S=scripts/iconos/hoja_a_webp.py
H=docs/design/neon/v3/42-biblioteca-iconos-y-objetos-b.png
D=frontend/public/arte/piezas
python3 $S $H $D --px=400 --alfa --generada=2026-10-31 \
  nube_datos,escudo_check,serpiente,libro,medalla,servidor_rack,cilindros,red_neuronal,grafico_crecimiento,ia,globo \
  --cajas="159,479,299,581;316,479,410,581;441,479,545,581;572,479,663,581;693,479,775,581;801,479,899,581;916,479,1030,581;1044,479,1142,581;1163,479,1265,581;1284,479,1391,581;1411,479,1509,581"
python3 $S $H $D --px=400 --alfa --generada=2026-10-31 \
  laptop,pantalla_terminal,documento,codigo,base_datos,nodos,engranaje,bombilla,calendario_grafico,calendario_racha \
  --cajas="32,606,162,709;171,606,288,709;300,606,400,709;428,606,527,709;561,606,641,709;693,606,822,709;1019,606,1117,709;1145,606,1242,709;1265,606,1371,709;1394,606,1506,709"
python3 $S $H $D --px=400 --alfa --generada=2026-10-31 \
  diana,mapa_ruta,torre,cubo_holografico,plataforma,chip,lupa,grafico_circular,trofeo,movil,ciberseguridad \
  --cajas="33,734,143,823;161,734,279,823;294,734,384,823;407,734,512,823;525,734,682,823;697,734,838,823;849,734,948,823;948,734,1039,823;1050,734,1131,823;1163,734,1239,823;1404,734,1491,823"

# Iconos de interfaz de la misma hoja (9 familias), a 160 px en frontend/public/iconos/v3/.
# Las flechas «Anterior» y «Siguiente» no se recortan: son chevrones y van en SVG.
D3=frontend/public/iconos/v3
mkdir -p $D3
python3 $S $H $D3 --alfa --generada=2026-10-31 \
  nav_inicio,nav_rutas,nav_practicar,nav_ranking,nav_yo,nav_ajustes,nav_avisos,estado_racha,estado_xp,estado_progreso,estado_completado,estado_en_curso,estado_pendiente,estado_destacado,estado_cargando,cert_certificacion,cert_certificado,cert_insignia,cert_qr,cert_compartir \
  --cajas="32,93,94,153;118,93,171,153;193,93,249,153;263,93,319,153;335,93,384,153;403,93,456,153;495,93,545,153;599,93,645,153;662,93,721,153;728,93,799,153;802,93,860,153;868,93,923,153;931,93,986,153;989,93,1041,153;1046,93,1098,153;1141,93,1203,153;1228,93,1290,153;1312,93,1367,153;1386,93,1443,153;1458,93,1509,153"
python3 $S $H $D3 --alfa --generada=2026-10-31 \
  ruta_ruta,ruta_habilidad,ruta_bloqueada,ruta_desbloqueada,ruta_dependencia,ruta_avance,ruta_objetivo,ruta_maestria,quiz_pregunta,quiz_correcta,quiz_incorrecta,quiz_marcar,quiz_temporizador,quiz_cronometro,quiz_resultados,contenido_leccion,contenido_codigo,contenido_material,contenido_video,contenido_documento,contenido_tutor \
  --cajas="29,227,96,284;106,227,172,284;189,227,244,284;260,227,310,284;326,227,386,284;392,227,448,284;449,227,506,284;509,227,559,284;596,227,649,284;663,227,714,284;728,227,779,284;794,227,839,284;948,227,1006,284;1021,227,1065,284;1083,227,1135,284;1166,227,1221,284;1231,227,1283,284;1292,227,1346,284;1351,227,1403,284;1411,227,1459,284;1467,227,1515,284"
python3 $S $H $D3 --alfa --generada=2026-10-31 \
  plan_tarjeta,plan_creditos,plan_plan,plan_promax,plan_promocion,plan_descuento,plan_seguridad,plan_pago,social_usuarios,social_equipo,social_chat,social_duelos,social_ranking,social_favorito,social_seguidores,social_compartir,admin_dashboard,admin_usuarios,admin_reportes,admin_base_datos,admin_seguridad,admin_logs,admin_filtros,admin_eliminar \
  --cajas="28,361,89,409;101,361,157,409;169,361,220,409;237,361,289,409;307,361,355,409;374,361,419,409;444,361,495,409;512,361,562,409;594,361,648,409;656,361,711,409;719,361,771,409;781,361,832,409;843,361,891,409;903,361,958,409;966,361,1019,409;1024,361,1071,409;1106,361,1162,409;1172,361,1223,409;1228,361,1278,409;1287,361,1333,409;1339,361,1387,409;1393,361,1435,409;1435,361,1476,409;1476,361,1514,409"
