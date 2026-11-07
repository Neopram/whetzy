export const meta = {
  name: 'track15-lote',
  description: 'track15 Linux/shell (37.6 nivel A): por skill, escritor -> juez de gemelas con reposición -> revisor adversario -> corrector -> re-revisión (todos Sonnet)',
  phases: [{ title: 'Escribir' }, { title: 'Gemelas' }, { title: 'Revisar' }, { title: 'Corregir' }, { title: 'Re-revisar' }],
}
// args: { skills: [{id, es, en, modulo}], pack: ruta de los paquetes, out: carpeta de salida }
const REPO = '/home/user/whetzy'
const TOOLS = REPO + '/scripts/content_qa/lote_track15'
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
 "questions": [ 10 objetos:
  {"id":"q<digitos de la skill>001".."010","skill_id":"skXXXXXX","type":"mcq|true_false|fill_blank|code_output","difficulty_tier":"easy|medium|hard",
   "question_es":"","question_en":"","options_es":["","","",""],"options_en":["","","",""],"correct_index":0,"correct_answer_es":null,"correct_answer_en":null,
   "explanation_es":"","explanation_en":"","fid":"id del fragmento en el que se apoya (campo fid de fragmentos.json)","quote":"4-25 palabras LITERALES del fragmento que respaldan la respuesta (obligatorio si el fragmento es 'reusar'; en 'cita' puede ir vacío)","check":null}
 ],
 "lesson": {"title_es":"","title_en":"","body_es":"150-300 palabras, 2-3 párrafos","body_en":"150-300 words","example_code":"comandos bash deterministas","example_output":"la salida real de example_code"},
 "term": {"term_es":"","term_en":"","definition_es":"1-2 frases","definition_en":"1-2 sentences"}
}
Reglas del formato:
- Tipos: mcq (4 opciones ES y EN, correct_index 0-3, correct_answer_* null); true_false (options_es ["Verdadero","Falso"], options_en ["True","False"], correct_index 0 si es verdadera y 1 si es falsa); fill_blank (UN hueco ___ en question_es y question_en, options_* null, correct_index null, correct_answer_es/en = el texto que rellena el hueco); code_output (4 opciones = posibles salidas, la correcta es la salida REAL, con "check").
- "check": {"script":"...","expected":"salida exacta"}. Se ejecuta de verdad con \`bash --noprofile --norc -c\` en un directorio temporal vacío (LC_ALL=C, TZ=UTC, sin red, sin root). En code_output es obligatorio y "expected" tiene que ser la opción correcta (con saltos de línea reales). En fill_blank el script lleva {ANS} donde va la respuesta (se sustituye por correct_answer_en) y "expected" es lo que imprime. En el resto, opcional (ponlo si el hecho se puede comprobar con herramientas locales).
- Mezcla de las 10 preguntas: 4 mcq, 2 true_false (una verdadera y una falsa), 2 fill_blank, 2 code_output; dificultad: 4 easy, 4 medium, 2 hard. Enfoque de uso real (qué comando o salida resuelve esta situación), no trivia del formato del fragmento.
- Primero decide correct_index, DESPUÉS escribe las opciones. La correcta ni es la más larga ni siempre la más corta; los distractores son errores plausibles, no relleno ni palabras sueltas; sin coletillas ("por defecto", "según la especificación", "siempre", "nunca") que delaten la respuesta.
- ES y EN nativos, mismo contenido, con tildes. Los comandos y la salida van entre comillas inversas.
- Nada de código Python (la pista de shell no lo usa); si por algo aparece, no importa os, subprocess, socket, multiprocessing, threading, unittest, doctest, pathlib, glob, tempfile (el sandbox de Pyodide los bloquea).
- Nada que dependa de la distribución, de root, de la red o de la fecha de hoy; nada que cambie con la versión sin decirlo.
- Cada pregunta tiene que poder responderse solo con el fragmento (fid) que citas. Si la fuente es 'cita' (manual de Bash, TLCL) redacta con palabras tuyas: nunca más de 8 palabras seguidas iguales a las del fragmento (en inglés). Si es 'reusar' (tldr-pages, exercism-bash) pon en "quote" una cita literal.
- El ejemplo de la lección (example_code) tiene que ejecutarse en un directorio temporal vacío con bash, sin red, y example_output es EXACTAMENTE su salida real.`

const writerPrompt = (s) => chk(`Eres el ESCRITOR de contenido de Whetzy, track Linux y Shell. Escribes una skill completa: 10 preguntas, 1 lección corta y 1 término, todo desde fragmentos de fuentes del índice.

Skill: ${s.id} — ${s.es} / ${s.en} (módulo ${s.modulo}).
Fragmentos de fuente (tu ÚNICA fuente de hechos; cada uno lleva fid, fuente, mark reusar|cita y url): ${PACK}/${s.id}/fragmentos.json
Lista PROHIBIDA: las 60 preguntas que ya existen en el banco más parecidas a este tema: ${PACK}/${s.id}/vecinas.json. No repitas ninguna de esas situaciones, hechos ni claves, ni reescritas con otras palabras; busca otro ángulo del fragmento.

${FORMATO}

Antes de entregar, EJECUTA con la herramienta Bash cada "check" de tus preguntas y el example_code de la lección y corrige "expected"/"example_output" con lo que realmente imprimen. Escribe el candidato con Write en ${OUT}/${s.id}.w.json y ejecuta la comprobación local
  ${CHECK(s.id, OUT + '/' + s.id + '.w.json')}
hasta que imprima OK (máximo 8 intentos; no edites ni copies los scripts). Responde solo con el objeto del esquema.`, 'writer ' + s.id)

const judgePrompt = (s) => chk(`Eres el JUEZ DE GEMELAS de contenido de Whetzy, skill ${s.id} (${s.en}). Un escritor produjo ${OUT}/${s.id}.w.json (10 preguntas, lección y término).

1. Ejecuta: python3 ${TOOLS}/vecinas_cand.py ${OUT}/${s.id}.w.json 6 — te da, por cada pregunta, las 6 preguntas ya existentes más parecidas de TODO el banco (todas las skills y certificaciones).
2. Para cada pregunta decide si es GEMELA de alguna vecina: misma situación o hecho y misma respuesta clave aunque cambien las palabras. Cuenta como gemela cualquier coincidencia con otra pregunta de track15 o con una pregunta de una certificación (tracks 08, 09, 10, 11, 40-46). Un hecho que reaparece en un track de aprendizaje de otro lenguaje o tema es refuerzo y NO es gemela. Dos preguntas del propio candidato que repiten hecho también son gemelas entre sí. No te fíes de la similitud numérica: lee el sentido (una gemela puede tener 0,15 de similitud).
3. REPÓN cada gemela: escribe una pregunta nueva del mismo tipo y dificultad, sobre OTRO hecho de los fragmentos de ${PACK}/${s.id}/fragmentos.json que no aparezca en las vecinas, con el mismo id, y que cumpla el formato. Mantén el resto del candidato intacto.
${FORMATO}
Guarda el candidato resultante con Write en ${OUT}/${s.id}.j.json (si no hay gemelas es una copia idéntica) y ejecútale ${CHECK(s.id, OUT + '/' + s.id + '.j.json')} hasta OK. Escribe además ${OUT}/${s.id}.gemelas.json con la lista [{id, vecina, motivo}]. Responde solo con el objeto del esquema.`, 'judge ' + s.id)

const reviewPrompt = (s, fichero, nombre) => chk(`Eres el REVISOR ADVERSARIO de contenido de Whetzy, skill ${s.id} (${s.en}). Tu trabajo es ENCONTRAR defectos, no aprobar: contrasta CADA pregunta, la lección y el término de ${fichero} con su fragmento (${PACK}/${s.id}/fragmentos.json, campo fid de cada pregunta).

Comprueba, pregunta por pregunta: (a) la respuesta marcada está respaldada por el fragmento; (b) ningún distractor es también correcto o defendible; (c) no hay redundancia con otra pregunta del candidato; (d) sin relleno, coletillas ni pistas de longitud; (e) sin error técnico: ejecuta tú mismo con Bash los comandos y checks que se puedan comprobar con las herramientas locales (tar, sort, cut, find, bash...) y verifica la salida; (f) ES y EN dicen lo mismo y están bien escritos; (g) la dificultad y el tipo son los que dice; (h) sin dependencia de distribución, root, red o fecha. En la lección: hechos respaldados, ejemplo ejecutado, 150-300 palabras. En el término: definición correcta.
Ejecuta también ${CHECK(s.id, fichero)} y cuenta su salida.

Etiqueta cada defecto: blocker = respuesta falsa o no respaldada, dos respuestas correctas, error técnico que enseñaría algo falso; major = distractor defendible, redundancia, pista de longitud, ES distinto de EN, relleno claro, check que no prueba lo que dice; minor = estilo, matices. No marques como defecto lo que sea correcto; cada defecto con evidencia (cita del fragmento o salida real).
Escribe tu revisión con Write en ${OUT}/${s.id}.${nombre}.json: {"skill":"${s.id}","defectos":[{"id":"q... | lesson | term","etiqueta":"blocker|major|minor","motivo":"","evidencia":"","arreglo":"propuesta concreta"}],"resumen":""}. Responde con el mismo objeto.`, 'review ' + s.id)

const fixPrompt = (s) => chk(`Eres el CORRECTOR de contenido de Whetzy, skill ${s.id} (${s.en}). Candidato: ${OUT}/${s.id}.j.json. Revisión adversaria: ${OUT}/${s.id}.review.json. Fragmentos: ${PACK}/${s.id}/fragmentos.json.

Arregla TODOS los defectos blocker y major (y los minor que cuesten poco) conservando ids y tipos. Si una pregunta no se puede arreglar sin dejar de ser una buena pregunta, SUSTITÚYELA por otra nueva del mismo id, tipo y dificultad sobre otro hecho de los fragmentos que no esté en ${PACK}/${s.id}/vecinas.json ni en el resto del candidato, y anótalo. No rebajes la etiqueta de un defecto para no arreglarlo.
${FORMATO}
Guarda el resultado con Write en ${OUT}/${s.id}.json y ejecuta ${CHECK(s.id, OUT + '/' + s.id + '.json')} hasta OK; ejecuta con Bash lo que cambies. Responde solo con el objeto del esquema (cuántos defectos arreglaste por etiqueta, qué ids sustituiste).`, 'fix ' + s.id)

const WS = { type: 'object', properties: { check_ok: { type: 'boolean' }, intentos: { type: 'number' }, tipos: { type: 'object' } }, required: ['check_ok'] }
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
