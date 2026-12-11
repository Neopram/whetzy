export const meta = {
  name: 'piloto-lecciones-largas-v2',
  description: 'Repetición del piloto de lecciones largas (PLAN_CONTENIDO §5.5): 10 lecciones de track01 desde la rama 3.12 de cpython, un fragmento por bloque; escritor Sonnet + 3 revisores adversarios Sonnet por lección',
  phases: [{ title: 'Escribir' }, { title: 'Revisar' }],
}
const REPO = '/home/user/whetzy'
const OUT = REPO + '/scripts/content_qa/piloto_lecciones_sonnet_v2/out'
const CHECK = REPO + '/scripts/content_qa/piloto_lecciones_sonnet_v2/check_leccion.py'
const PK = '/tmp/claude-0/-home-user-whetzy/77636fdc-5215-5874-9878-bd70160df415/scratchpad/v2/pk'
const LESSONS = [
  ['pl01', 'sk010103', 'Strings (cadenas de texto)'],
  ['pl02', 'sk010204', 'break, continue y else en bucles'],
  ['pl03', 'sk010402', 'Métodos de lista'],
  ['pl04', 'sk010801', 'import y from...import'],
  ['pl05', 'sk010901', 'Leer ficheros'],
  ['pl06', 'sk010701', 'try/except/finally'],
  ['pl07', 'sk011101', 'Clases y objetos'],
  ['pl08', 'sk011203', 'Un primer recorrido por la biblioteca estándar: matemáticas y azar, fechas, rendimiento y calidad (las preguntas del banco son de math/random y datetime)'],
  ['pl09', 'sk010802', 'Módulos de la biblioteca estándar (segundo recorrido): elige el módulo central que mejor cubran los fragmentos'],
  ['pl10', 'sk010102', 'Tipos numéricos: float y sus límites'],
]
const REGLA = `REGLA DE RESPALDO (única, igual para escritor y revisores): un hecho técnico de la lección vale solo si está en uno de los fragmentos asignados al bloque (campo "fuentes_fid"; los fragmentos son las secciones del tutorial oficial de Python, documentación 3.12, licencia PSF-2.0, que están en el fichero de fragmentos de la lección). La ejecución de un programa comprueba el código y su salida; NO sustituye a la fuente: un hecho cierto que no está en los fragmentos asignados NO está respaldado. Si el tema pide un hecho que los fragmentos no contienen, no se escribe.`
const VERSION = `VERSIÓN DE PYTHON: los fragmentos son de la documentación de Python 3.12. El alumno ejecuta el código en Python 3.12 (Playground) y en 3.13. Todo programa debe dar la misma salida en 3.12 y 3.13. Si un comportamiento que cuentas depende de la versión del intérprete o de la configuración regional del sistema, dilo en el texto en vez de afirmar uno solo.`
const FORMAT = `FORMATO DEL FICHERO JSON de la lección (UTF-8, un único objeto):
{
 "id": "plNN", "skill_id": "skXXXXXX", "fuente_fichero": "Doc/tutorial/xxx.rst",
 "titulo_es": "...", "titulo_en": "...",
 "bloques": [
  {"tipo":"escenario","fuentes_fid":["f04"],"titulo_es":"","titulo_en":"","texto_es":"","texto_en":""},
  {"tipo":"concepto","fuentes_fid":["f04"], ... mismos campos; al menos 2 bloques concepto},
  {"tipo":"ejemplo","fuentes_fid":["f04"],"titulo_es":"","titulo_en":"","intro_es":"","intro_en":"","pasos":[{"es":"","en":"","codigo_ref":"c1"}],"codigo_ref":"c1"},
  {"tipo":"visual","titulo_es":"","titulo_en":"","visual":{"forma":"tabla|flujo|estados","datos":{...}},"alt_es":"","alt_en":""},
  {"tipo":"errores","fuentes_fid":["f04"],"titulo_es":"","titulo_en":"","items":[{"es":"","en":"","codigo_ref":"c2 (opcional)"}]},
  {"tipo":"mini_preguntas","ids":["q0101..."]},
  {"tipo":"resumen","fuentes_fid":["f04"],"titulo_es":"","titulo_en":"","puntos_es":["..."],"puntos_en":["..."]},
  {"tipo":"fuentes","items":[{"titulo":"","url":"https://docs.python.org/3.12/tutorial/..."}]}
 ],
 "codigos":[{"id":"c1","codigo":"programa Python completo y autocontenido","salida_esperada":"la salida exacta de stdout"}]
}
Reglas del formato: (a) CADA fragmento de código que aparezca en la lección vive en "codigos" y se referencia por codigo_ref; no hay código suelto dentro de los textos, y todo programa de "codigos" lo referencia algún bloque. (b) Cada programa se ejecuta con \`python3 -I -c\` (3.12 y 3.13) y su stdout, con strip(), es exactamente "salida_esperada"; sin entrada de usuario, sin red, sin aleatoriedad no determinista, sin fecha/hora actual; si necesita ficheros, créalos dentro del programa en un directorio temporal; si quieres mostrar un error, atrápalo con try/except e imprime su tipo o mensaje. (c) Los "pasos" del ejemplo recorren el código paso a paso, y el ejemplo resuelve EXACTAMENTE el problema planteado en el escenario. (d) "visual": solo datos, sin imágenes ni librerías. tabla: {columnas:[{"es":"","en":""}],filas:[[celda,...]]}; flujo: {nodos:[{id,texto:{"es":"","en":""}}],aristas:[[desde,hasta,{"es":"","en":""}]]}; estados: {variables:[],pasos:[{linea,valores:{}}]}. Cada celda o texto con palabras es un objeto {"es","en"}; solo se admite una cadena suelta si no lleva palabras (números, símbolos, código). alt_es y alt_en describen lo que muestra. (e) fuentes_fid: ids de fragmento (los "fid" del fichero de fragmentos) en los que se apoya el bloque. (f) mini_preguntas: 1 o 2 ids del banco de la lección que comprueben algo que la lección explica. (g) Longitud: entre 1.200 y 1.800 palabras en ES (sin contar código) y una cifra equivalente en EN.`

const writerPrompt = (L) => `Eres el ESCRITOR de una lección larga de Python para la plataforma Whetzy (alumnos que estudian en español o en inglés; ES y EN nativos, no traducción palabra por palabra).

Lección ${L[0]}: skill ${L[1]} — ${L[2]}.
Tus únicas fuentes: ${PK}/${L[0]}_fragmentos.json (los fragmentos asignados; no leas ningún otro fichero de la documentación) y el banco de preguntas existentes de la skill, ${PK}/${L[0]}_banco.json, para elegir 1-2 mini-preguntas.

${REGLA}

${VERSION}

OTRAS REGLAS DE AUTORÍA:
1. Palabras propias: nunca copies más de 8 palabras seguidas de los fragmentos (el código puede parecerse al de la fuente). Parafrasea.
2. Sin relleno ni coletillas: cada frase aporta un hecho, un paso o una advertencia. Si los fragmentos no dan material para llegar a la longitud pedida, profundiza en lo que SÍ está en ellos (más pasos, más casos de uso de lo explicado, más errores típicos de lo explicado); no añadas hechos externos.
3. Escribe primero el escenario (un problema concreto y pequeño que el alumno querría resolver) y asegúrate de que el ejemplo resuelto lo resuelve de verdad, con su salida real.
4. Cuando anuncies cuántas cosas hay («tres pasos», «cuatro métodos»), la cifra tiene que coincidir con el ejemplo.
5. Un concepto central bien profundo, dentro de lo que cubren los fragmentos.

${FORMAT}

PROCESO: escribe el fichero ${OUT}/${L[0]}.json con la herramienta Write; ejecuta tus programas con python3.12 y python3.13 (Bash) y copia la salida real a "salida_esperada"; luego ejecuta la comprobación local
  python3 ${CHECK} ${OUT}/${L[0]}.json ${PK}/${L[0]}_capitulo.rst ${PK}/${L[0]}_banco.json ${PK}/${L[0]}_fragmentos.json
y corrige el fichero hasta que imprima OK (como máximo 8 intentos; no edites ni copies el script). Responde solo con el objeto del esquema.`

const LENS = [
  'HECHOS Y EJECUCIÓN: contrasta cada afirmación técnica con los fragmentos asignados al bloque y con la ejecución real; ejecuta TODOS los códigos con python3.12 y python3.13 y comprueba que la salida coincide con salida_esperada y con lo que dicen los textos.',
  'PEDAGOGÍA Y COHERENCIA: ¿el ejemplo resuelto responde de verdad al escenario?, ¿los pasos describen lo que el código hace realmente?, ¿la visual muestra lo mismo que el código?, ¿las mini-preguntas (ids reales del banco) comprueban algo que la lección explica?, ¿ES y EN dicen lo mismo y son nativos?, ¿las cifras anunciadas coinciden con el ejemplo?',
  'FORMATO, COPIA Y RELLENO: ¿longitud 1.200–1.800 palabras en ES?, ¿hay más de 8 palabras seguidas copiadas de los fragmentos?, ¿relleno o coletillas?, ¿código suelto fuera de "codigos"?, ¿visual con datos bilingües y alt_es/alt_en?, ¿esquema respetado?',
]
const reviewPrompt = (L, k) => `Eres el REVISOR ADVERSARIO ${k + 1} de 3 (independiente de los demás) de una lección larga de Python de Whetzy. Tu trabajo es ENCONTRAR defectos, no aprobar. Un revisor que no encuentra nada, se equivoca más a menudo de lo que acierta.

Lección: ${OUT}/${L[0]}.json. Fragmentos asignados (tu única fuente de verdad): ${PK}/${L[0]}_fragmentos.json. Banco: ${PK}/${L[0]}_banco.json. Ejecuta con \`python3.12 -I -c\` y \`python3.13 -I -c\` en Bash. Para medir formato puedes ejecutar: python3 ${CHECK} ${OUT}/${L[0]}.json ${PK}/${L[0]}_capitulo.rst ${PK}/${L[0]}_banco.json ${PK}/${L[0]}_fragmentos.json
Tu foco principal: ${LENS[k]} Pero señala cualquier defecto grave que veas, sea del foco que sea.

${REGLA}

${VERSION}

Severidades: blocker = hecho falso, código que no ejecuta o salida distinta, ejemplo que no responde al escenario, contenido que contradice la fuente; major = afirmación no respaldada por los fragmentos asignados, explicación engañosa que un alumno aprendería mal, incumplimiento claro del formato (longitud fuera de rango, copia > 8 palabras seguidas, código fuera de "codigos", visual no bilingüe); minor = estilo, relleno leve, matices. No marques como defecto lo que sea correcto; cada defecto lleva EVIDENCIA comprobable (cita literal del fragmento o salida real de tu ejecución).
Escribe tu revisión en ${OUT}/${L[0]}.revision-r${k + 1}.json con Write: {"lesson":"${L[0]}","reviewer":"r${k + 1}","defectos":[{"severidad":"blocker|major|minor","bloque":"tipo del bloque","cita_leccion":"texto literal de la lección afectado","motivo":"...","evidencia":"..."}],"veredicto":"..."}. Responde con el mismo objeto.`

const WSCHEMA = { type: 'object', properties: { palabras_es: { type: 'number' }, bloques: { type: 'number' }, mini_preguntas: { type: 'array', items: { type: 'string' } }, check_ok: { type: 'boolean' }, intentos: { type: 'number' } }, required: ['palabras_es', 'bloques', 'mini_preguntas', 'check_ok'] }
const RSCHEMA = { type: 'object', properties: { lesson: { type: 'string' }, reviewer: { type: 'string' }, defectos: { type: 'array', items: { type: 'object', properties: { severidad: { type: 'string' }, bloque: { type: 'string' }, cita_leccion: { type: 'string' }, motivo: { type: 'string' }, evidencia: { type: 'string' } }, required: ['severidad', 'bloque', 'motivo'] } }, veredicto: { type: 'string' } }, required: ['lesson', 'reviewer', 'defectos'] }

const res = await pipeline(LESSONS,
  (L) => agent(writerPrompt(L), { label: 'escribe ' + L[0], phase: 'Escribir', schema: WSCHEMA, model: 'claude-sonnet-5-5' }),
  (w, L) => parallel([0, 1, 2].map(k => () => agent(reviewPrompt(L, k), { label: `revisa ${L[0]} r${k + 1}`, phase: 'Revisar', schema: RSCHEMA, model: 'claude-sonnet-5-5' }))).then(rs => ({ id: L[0], writer: w, revisiones: rs.filter(Boolean).map(r => ({ r: r.reviewer, n: (r.defectos || []).reduce((a, d) => { a[d.severidad] = (a[d.severidad] || 0) + 1; return a }, {}) })) })),
)
return res
