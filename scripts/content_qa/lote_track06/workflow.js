export const meta = {
  name: 'track06-lote',
  description: 'track06 Fundamentos de IA (37.6 nivel C): por skill, escritor -> juez de gemelas con reposición -> revisor adversario -> corrector -> re-revisión (todos Sonnet); ejecutables solo con stdlib',
  phases: [{ title: 'Escribir' }, { title: 'Gemelas' }, { title: 'Revisar' }, { title: 'Corregir' }, { title: 'Re-revisar' }],
}
// args: { skills: [{id, es, en, modulo, leccion}], pack, out }
const REPO = '/home/user/whetzy'
const TOOLS = REPO + '/scripts/content_qa/lote_track06'
const PACK = args.pack
const OUT = args.out
const MODEL = 'claude-sonnet-5-5'

function chk(p, quien) {
  if (p.includes('${') || p.includes('undefined') || p.includes('[object')) throw new Error('prompt mal interpolado: ' + quien)
  return p
}
const CHECK = (id, file) => `python3 ${TOOLS}/check_lote.py ${file} ${PACK}/${id}/fragmentos.json`

const FORMATO = `FORMATO DEL CANDIDATO (un único JSON, UTF-8):
{
 "skill_id": "skXXXXXX",
 "questions": [ 10 objetos, con esta MEZCLA EXACTA: 4 mcq, 1 true_false, 1 fill_blank, 1 code_output, 3 fill_blank_exec (dificultad: 4 easy, 4 medium, 2 hard),
  ids: q<digitos de la skill>001..007 para los siete no ejecutables y q<digitos>ex001..ex003 para los tres fill_blank_exec,
  {"id":"","skill_id":"skXXXXXX","type":"","difficulty_tier":"easy|medium|hard","question_es":"","question_en":"","options_es":["","","",""],"options_en":["","","",""],"correct_index":0,"correct_answer_es":null,"correct_answer_en":null,"explanation_es":"","explanation_en":"","fid":"id del fragmento en el que se apoya (campo fid de fragmentos.json)","quote":"4-25 palabras LITERALES del fragmento que respaldan la respuesta"}
 ],
 "lesson": {"title_es":"","title_en":"","body_es":"150-300 palabras, 2-3 párrafos","body_en":"150-300 words","example_code":"programa Python de la biblioteca estándar, determinista","example_output":"su salida exacta"},
 "term": {"term_es":"","term_en":"","definition_es":"1-2 frases","definition_en":"1-2 sentences","fid":"fragmento","quote":"literal"}
}
Reglas por tipo:
- mcq: 4 opciones ES y EN, correct_index 0-3, correct_answer_* null.
- true_false: options_es ["Verdadero","Falso"], options_en ["True","False"], correct_index 0 si es verdadera y 1 si es falsa.
- fill_blank: UN hueco ___ en question_es y question_en, options_* null, correct_index null, correct_answer_es/en = el texto del hueco (un término o valor corto).
- code_output: pregunta de conceptos/cálculo con 4 opciones que son SALIDAS (idénticas en ES y EN, por ejemplo números), la correcta es la salida REAL; lleva "check":{"script":"programa Python stdlib que imprime exactamente la opción correcta"}.
- fill_blank_exec: el enunciado (question_es y question_en) lleva un bloque \`\`\`python con UN solo hueco ___ y el programa imprime algo; correct_answer_es/en = la salida EXACTA (stdout recortada) que da el programa con el hueco bien rellenado; "fill" = el texto que rellena el hueco (y "fill_en" solo si en EN el programa cambia); options_* null, correct_index null. Reglas duras: el hueco vacío NO puede dar la salida publicada; el programa no puede imprimir la respuesta sin el hueco ni tener el hueco dentro de un string; el ejercicio enseña el concepto de la skill con un cálculo pequeño real (probabilidades, medias, distancias, descenso, conteos…).
Código ejecutable: SOLO biblioteca estándar de Python y programas cortos y deterministas (sin random sin semilla, sin fecha, sin red, sin ficheros). Prohibido numpy, pandas, scikit-learn, scipy, matplotlib, torch, y los módulos os, sys, subprocess, socket, multiprocessing, threading, unittest, doctest, pathlib, glob, tempfile, shutil, asyncio, sqlite3: el navegador (Pyodide) no los tiene o los bloquea. Los resultados numéricos deben ser exactos o redondeados con round()/format.
Reglas generales:
- La opción correcta NO es la única más corta ni la única más larga (en ES ni en EN): iguala longitudes con detalle plausible en los distractores. Primero decide correct_index, DESPUÉS escribe las opciones; los distractores son errores plausibles y específicos, no relleno ni coletillas ("por defecto", "siempre", "nunca", "según la documentación") que delaten la respuesta.
- ES y EN nativos, mismo contenido, con tildes. Identificadores, parámetros y código entre comillas inversas sin traducir.
- Enfoque de uso real (cuándo usar cada cosa, qué pasa si cambias un parámetro), no trivia. Nada que dependa de una versión concreta sin decirlo.
- Cada pregunta tiene que poder responderse con el fragmento (fid) que citas más el conocimiento matemático elemental del ejercicio; "quote" son 4-25 palabras LITERALES del fragmento (fuente 'reusar', scikit-learn BSD-3).
- La lección enseña el concepto con un programa stdlib (150-300 palabras ES y EN) cuyo example_code se ejecuta y da EXACTAMENTE example_output; describe lo que dice el fragmento, sin inventar comportamiento de scikit-learn.`

const writerPrompt = (s) => chk(`Eres el ESCRITOR de contenido de Whetzy, track Fundamentos de IA/ML. Escribes una skill completa: 10 preguntas, 1 lección corta y 1 término, desde fragmentos de la guía de usuario de scikit-learn (BSD-3, indexada).

Skill: ${s.id} — ${s.es} / ${s.en} (módulo ${s.modulo}; lección ${s.leccion}).
Fragmentos de fuente (tu ÚNICA fuente de hechos de scikit-learn; cada uno lleva fid, mark reusar y url): ${PACK}/${s.id}/fragmentos.json
Lista PROHIBIDA: las 60 preguntas que ya existen en el banco más parecidas a este tema: ${PACK}/${s.id}/vecinas.json. No repitas ninguna de esas situaciones, hechos ni claves, ni reescritas con otras palabras; busca otro ángulo.

${FORMATO}

Antes de entregar, EJECUTA con Bash cada fill_blank_exec con su fill, cada check de code_output y el example_code de la lección y corrige las salidas publicadas con lo que realmente imprimen. Escribe el candidato con Write en ${OUT}/${s.id}.w.json y ejecuta la comprobación local
  ${CHECK(s.id, OUT + '/' + s.id + '.w.json')}
hasta que imprima OK (máximo 8 intentos; no edites ni copies los scripts). Responde solo con el objeto del esquema.`, 'writer ' + s.id)

const judgePrompt = (s) => chk(`Eres el JUEZ DE GEMELAS de contenido de Whetzy, skill ${s.id} (${s.en}). Un escritor produjo ${OUT}/${s.id}.w.json (10 preguntas, lección y término).

1. Ejecuta: python3 ${TOOLS}/vecinas_cand.py ${OUT}/${s.id}.w.json 6 — te da, por cada pregunta, las 6 preguntas ya existentes más parecidas de TODO el banco.
2. Para cada pregunta decide si es GEMELA de alguna vecina: misma situación o hecho y misma respuesta clave aunque cambien las palabras o los números. Cuenta como gemela cualquier coincidencia con otra pregunta de track06 o de una certificación (tracks 08, 09, 10, 11, 40-46); un hecho que reaparece en otro track de aprendizaje es refuerzo y NO es gemela. Dos preguntas del propio candidato que repiten hecho también son gemelas entre sí. No te fíes de la similitud numérica: lee el sentido.
3. REPÓN cada gemela: escribe una pregunta nueva del mismo tipo y dificultad, sobre OTRO hecho de los fragmentos de ${PACK}/${s.id}/fragmentos.json que no aparezca en las vecinas, con el mismo id, y que cumpla el formato. Mantén el resto del candidato intacto.
${FORMATO}
Guarda el candidato resultante con Write en ${OUT}/${s.id}.j.json (si no hay gemelas es una copia idéntica) y ejecútale ${CHECK(s.id, OUT + '/' + s.id + '.j.json')} hasta OK. Escribe además ${OUT}/${s.id}.gemelas.json con la lista [{id, vecina, motivo}]. Responde solo con el objeto del esquema.`, 'judge ' + s.id)

const reviewPrompt = (s, fichero, nombre) => chk(`Eres el REVISOR ADVERSARIO de contenido de Whetzy, skill ${s.id} (${s.en}). Tu trabajo es ENCONTRAR defectos, no aprobar: contrasta CADA pregunta, la lección y el término de ${fichero} con su fragmento (${PACK}/${s.id}/fragmentos.json, campo fid de cada pregunta) y con las matemáticas reales.

Comprueba, pregunta por pregunta: (a) la respuesta marcada es correcta (cálculos rehechos por ti con Python) y la respalda el fragmento; (b) ningún distractor es también correcto o defendible; (c) no hay redundancia con otra pregunta del candidato; (d) sin relleno, coletillas ni pistas de longitud; (e) sin error técnico: ejecuta tú los fill_blank_exec, los check y el example_code; los ejercicios enseñan el concepto de la skill y no se pueden acertar sin hacerlos; (f) ES y EN dicen lo mismo y están bien escritos; (g) la dificultad y el tipo son los que dice; (h) afirmaciones sobre scikit-learn que el fragmento no respalde. En la lección: hechos respaldados, ejemplo ejecutado, 150-300 palabras. En el término: definición correcta.
Ejecuta también ${CHECK(s.id, fichero)} y cuenta su salida.

Etiqueta cada defecto: blocker = respuesta falsa o no respaldada, dos respuestas correctas, ejercicio que enseña algo falso; major = distractor defendible, redundancia, pista de longitud, ES distinto de EN, ejercicio acertable sin hacerlo, relleno claro; minor = estilo, matices. No marques como defecto lo que sea correcto; cada defecto con evidencia.
Escribe tu revisión con Write en ${OUT}/${s.id}.${nombre}.json: {"skill":"${s.id}","defectos":[{"id":"q... | lesson | term","etiqueta":"blocker|major|minor","motivo":"","evidencia":"","arreglo":"propuesta concreta"}],"resumen":""}. Responde con el mismo objeto.`, 'review ' + s.id)

const fixPrompt = (s) => chk(`Eres el CORRECTOR de contenido de Whetzy, skill ${s.id} (${s.en}). Candidato: ${OUT}/${s.id}.j.json. Revisión adversaria: ${OUT}/${s.id}.review.json. Fragmentos: ${PACK}/${s.id}/fragmentos.json.

Arregla TODOS los defectos blocker y major (y los minor que cuesten poco) conservando ids y tipos. Si una pregunta no se puede arreglar sin dejar de ser buena, SUSTITÚYELA por otra nueva del mismo id, tipo y dificultad sobre otro hecho que no esté en ${PACK}/${s.id}/vecinas.json ni en el resto del candidato, y anótalo. No rebajes la etiqueta de un defecto para no arreglarlo.
${FORMATO}
Guarda el resultado con Write en ${OUT}/${s.id}.json y ejecuta ${CHECK(s.id, OUT + '/' + s.id + '.json')} hasta OK. Responde solo con el objeto del esquema (cuántos defectos arreglaste por etiqueta, qué ids sustituiste).`, 'fix ' + s.id)

const WS = { type: 'object', properties: { check_ok: { type: 'boolean' }, intentos: { type: 'number' } }, required: ['check_ok'] }
const JS = { type: 'object', properties: { check_ok: { type: 'boolean' }, gemelas: { type: 'array', items: { type: 'string' } } }, required: ['check_ok', 'gemelas'] }
const RS = { type: 'object', properties: { skill: { type: 'string' }, defectos: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, etiqueta: { type: 'string' }, motivo: { type: 'string' }, evidencia: { type: 'string' }, arreglo: { type: 'string' } }, required: ['id', 'etiqueta', 'motivo'] } }, resumen: { type: 'string' } }, required: ['skill', 'defectos'] }
const FS = { type: 'object', properties: { check_ok: { type: 'boolean' }, arreglados: { type: 'object' }, sustituidas: { type: 'array', items: { type: 'string' } } }, required: ['check_ok'] }
const A = (p, label, phase, schema) => agent(p, { label, phase, schema, model: MODEL })

const res = await pipeline(args.skills,
  (s) => A(writerPrompt(s), 'escribe ' + s.id, 'Escribir', WS).then(w => ({ w })),
  (r, s) => A(judgePrompt(s), 'gemelas ' + s.id, 'Gemelas', JS).then(j => ({ ...r, j })),
  (r, s) => A(reviewPrompt(s, OUT + '/' + s.id + '.j.json', 'review'), 'revisa ' + s.id, 'Revisar', RS).then(v => ({ ...r, v })),
  (r, s) => A(fixPrompt(s), 'corrige ' + s.id, 'Corregir', FS).then(f => ({ ...r, f })),
  (r, s) => A(reviewPrompt(s, OUT + '/' + s.id + '.json', 'recheck'), 'rerevisa ' + s.id, 'Re-revisar', RS).then(v2 => {
    const n = (d) => (d || []).reduce((a, x) => { a[x.etiqueta] = (a[x.etiqueta] || 0) + 1; return a }, {})
    return { id: s.id, gemelas: (r.j && r.j.gemelas) || [], antes: n(r.v && r.v.defectos), corrector: r.f, despues: n(v2 && v2.defectos) }
  }),
)
return res
