export const meta = {
  name: 'track19-lote',
  description: 'track19 IaC y CI/CD (37.6 nivel B, exento de ejecución): por skill, escritor -> juez de gemelas con reposición -> revisor adversario -> corrector -> re-revisión (todos Sonnet); modo terminos para las 20 skills existentes',
  phases: [{ title: 'Escribir' }, { title: 'Gemelas' }, { title: 'Revisar' }, { title: 'Corregir' }, { title: 'Re-revisar' }, { title: 'Términos' }],
}
// args: { modo: 'skills'|'terminos', skills: [{id, es, en, modulo, lang, leccion}], modulos: [{modulo, skills:[{id,es,en}]}], pack, out }
const REPO = '/home/user/whetzy'
const TOOLS = REPO + '/scripts/content_qa/lote_track19'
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
  {"id":"q<digitos de la skill>001".."010","skill_id":"skXXXXXX","type":"mcq|true_false|fill_blank","difficulty_tier":"easy|medium|hard",
   "question_es":"","question_en":"","options_es":["","","",""],"options_en":["","","",""],"correct_index":0,"correct_answer_es":null,"correct_answer_en":null,
   "explanation_es":"","explanation_en":"","fid":"id del fragmento en el que se apoya (campo fid de fragmentos.json)","quote":"4-25 palabras LITERALES del fragmento que respaldan la respuesta (obligatorio si el fragmento es 'reusar'; en 'cita' puede ir vacío)"}
 ],
 "lesson": {"title_es":"","title_en":"","description_es":"1 frase","description_en":"1 sentence","duration_minutes":30,"language":"text|yaml","body_es":"150-300 palabras, 2-3 párrafos","body_en":"150-300 words","example_code":"configuración ilustrativa","example_output":"el resultado que produce o la salida típica"},
 "term": {"term_es":"","term_en":"","definition_es":"1-2 frases","definition_en":"1-2 sentences","fid":"fragmento","quote":"literal si es reusar"}
}
Reglas del formato:
- Tipos: mcq (4 opciones ES y EN, correct_index 0-3, correct_answer_* null); true_false (options_es ["Verdadero","Falso"], options_en ["True","False"], correct_index 0 si es verdadera y 1 si es falsa); fill_blank (UN hueco ___ en question_es y question_en, options_* null, correct_index null, correct_answer_es/en = el texto que rellena el hueco). Sin campo "code" y sin code_output: este track no se ejecuta en el navegador.
- Mezcla de las 10 preguntas: 5 mcq, 2 true_false (una verdadera y una falsa), 3 fill_blank; dificultad: 4 easy, 4 medium, 2 hard. Enfoque de uso real (qué configuración, bloque o comando resuelve esta situación), no trivia del formato del fragmento.
- Los fragmentos de configuración que pongas en una pregunta (HCL, YAML de workflows) van en bloques de código; el YAML se parsea con PyYAML y tiene que ser válido. No puedes ejecutar terraform ni GitHub Actions: no afirmes ningún comportamiento que el fragmento no diga.
- Primero decide correct_index, DESPUÉS escribe las opciones. La correcta ni es la más larga ni siempre la más corta; los distractores son errores plausibles, no relleno; sin coletillas ("por defecto", "según la especificación", "siempre", "nunca") que delaten la respuesta.
- ES y EN nativos, mismo contenido, con tildes. Identificadores, claves y comandos entre comillas inversas y sin traducir.
- Nada que dependa de una versión concreta sin decirlo, de una cuenta de nube, de secretos reales ni de la fecha de hoy.
- Cada pregunta tiene que poder responderse solo con el fragmento (fid) que citas. Si la fuente es 'cita' (Terraform) redacta con palabras tuyas: nunca más de 8 palabras seguidas iguales a las del fragmento (en inglés), tampoco en la lección ni en el término. Si es 'reusar' (GitHub Docs, Kubernetes) pon en "quote" una cita literal.
- Lección: "language" es "text" para HCL de Terraform y "yaml" para workflows de Actions o manifiestos (el YAML de example_code tiene que parsear). El ejemplo es ilustrativo y coherente con el fragmento; example_output es lo que el fragmento dice que ocurre, sin inventar salida de comandos.`

const writerPrompt = (s) => chk(`Eres el ESCRITOR de contenido de Whetzy, track Infraestructura como Código y CI/CD. Escribes una skill completa: 10 preguntas, 1 lección corta y 1 término, todo desde fragmentos de fuentes del índice.

Skill: ${s.id} — ${s.es} / ${s.en} (módulo ${s.modulo}; lección ${s.leccion}; lenguaje de la lección: ${s.lang}).
Fragmentos de fuente (tu ÚNICA fuente de hechos; cada uno lleva fid, fuente, mark reusar|cita y url): ${PACK}/${s.id}/fragmentos.json
Lista PROHIBIDA: las 60 preguntas que ya existen en el banco más parecidas a este tema: ${PACK}/${s.id}/vecinas.json. No repitas ninguna de esas situaciones, hechos ni claves, ni reescritas con otras palabras; busca otro ángulo del fragmento.

${FORMATO}

Escribe el candidato con Write en ${OUT}/${s.id}.w.json y ejecuta la comprobación local
  ${CHECK(s.id, OUT + '/' + s.id + '.w.json')}
hasta que imprima OK (máximo 8 intentos; no edites ni copies los scripts). Responde solo con el objeto del esquema.`, 'writer ' + s.id)

const judgePrompt = (s) => chk(`Eres el JUEZ DE GEMELAS de contenido de Whetzy, skill ${s.id} (${s.en}). Un escritor produjo ${OUT}/${s.id}.w.json (10 preguntas, lección y término).

1. Ejecuta: python3 ${TOOLS}/vecinas_cand.py ${OUT}/${s.id}.w.json 6 — te da, por cada pregunta, las 6 preguntas ya existentes más parecidas de TODO el banco.
2. Para cada pregunta decide si es GEMELA de alguna vecina: misma situación o hecho y misma respuesta clave aunque cambien las palabras. Cuenta como gemela cualquier coincidencia con otra pregunta de track19 o de una certificación (tracks 08, 09, 10, 11, 40-46). Un hecho que reaparece en un track de aprendizaje de otro tema es refuerzo y NO es gemela. Dos preguntas del propio candidato que repiten hecho también son gemelas entre sí. No te fíes de la similitud numérica: lee el sentido.
3. REPÓN cada gemela: escribe una pregunta nueva del mismo tipo y dificultad, sobre OTRO hecho de los fragmentos de ${PACK}/${s.id}/fragmentos.json que no aparezca en las vecinas, con el mismo id, y que cumpla el formato. Mantén el resto del candidato intacto.
${FORMATO}
Guarda el candidato resultante con Write en ${OUT}/${s.id}.j.json (si no hay gemelas es una copia idéntica) y ejecútale ${CHECK(s.id, OUT + '/' + s.id + '.j.json')} hasta OK. Escribe además ${OUT}/${s.id}.gemelas.json con la lista [{id, vecina, motivo}]. Responde solo con el objeto del esquema.`, 'judge ' + s.id)

const reviewPrompt = (s, fichero, nombre) => chk(`Eres el REVISOR ADVERSARIO de contenido de Whetzy, skill ${s.id} (${s.en}). Tu trabajo es ENCONTRAR defectos, no aprobar: contrasta CADA pregunta, la lección y el término de ${fichero} con su fragmento (${PACK}/${s.id}/fragmentos.json, campo fid de cada pregunta).

Comprueba, pregunta por pregunta: (a) la respuesta marcada está respaldada por el fragmento; (b) ningún distractor es también correcto o defendible; (c) no hay redundancia con otra pregunta del candidato; (d) sin relleno, coletillas ni pistas de longitud; (e) sin error técnico: no se puede ejecutar terraform ni Actions, así que cualquier afirmación que el fragmento no respalde es defecto; el YAML de las preguntas y de la lección parsea con PyYAML (compruébalo con Bash: python3 -c "import yaml..."); (f) ES y EN dicen lo mismo y están bien escritos; (g) la dificultad y el tipo son los que dice; (h) sin dependencia de versión, cuenta de nube o fecha sin decirlo. En la lección: hechos respaldados, ejemplo coherente con el fragmento, 150-300 palabras, sin salida inventada. En el término: definición correcta.
Ejecuta también ${CHECK(s.id, fichero)} y cuenta su salida.

Etiqueta cada defecto: blocker = respuesta falsa o no respaldada, dos respuestas correctas, error técnico que enseñaría algo falso; major = distractor defendible, redundancia, pista de longitud, ES distinto de EN, relleno claro; minor = estilo, matices. No marques como defecto lo que sea correcto; cada defecto con evidencia (cita del fragmento).
Escribe tu revisión con Write en ${OUT}/${s.id}.${nombre}.json: {"skill":"${s.id}","defectos":[{"id":"q... | lesson | term","etiqueta":"blocker|major|minor","motivo":"","evidencia":"","arreglo":"propuesta concreta"}],"resumen":""}. Responde con el mismo objeto.`, 'review ' + s.id)

const fixPrompt = (s) => chk(`Eres el CORRECTOR de contenido de Whetzy, skill ${s.id} (${s.en}). Candidato: ${OUT}/${s.id}.j.json. Revisión adversaria: ${OUT}/${s.id}.review.json. Fragmentos: ${PACK}/${s.id}/fragmentos.json.

Arregla TODOS los defectos blocker y major (y los minor que cuesten poco) conservando ids y tipos. Si una pregunta no se puede arreglar sin dejar de ser una buena pregunta, SUSTITÚYELA por otra nueva del mismo id, tipo y dificultad sobre otro hecho de los fragmentos que no esté en ${PACK}/${s.id}/vecinas.json ni en el resto del candidato, y anótalo. No rebajes la etiqueta de un defecto para no arreglarlo.
${FORMATO}
Guarda el resultado con Write en ${OUT}/${s.id}.json y ejecuta ${CHECK(s.id, OUT + '/' + s.id + '.json')} hasta OK. Responde solo con el objeto del esquema (cuántos defectos arreglaste por etiqueta, qué ids sustituiste).`, 'fix ' + s.id)

const termPrompt = (m) => chk(`Eres el ESCRITOR Y AUTOCRÍTICO de términos de glosario de Whetzy, track Infraestructura como Código y CI/CD, módulo ${m.modulo}. Para CADA skill de la lista escribe UN término de glosario (término en ES y EN, definición de 1-2 frases en ES y EN) apoyado en un fragmento de su paquete ${PACK}/<skill>/fragmentos.json.

Skills: ${m.skills.map(x => x.id + ' (' + x.en + ')').join('; ')}

Reglas: el término es un concepto central de la skill, no el nombre de la skill; definición correcta y respaldada por el fragmento (campo "fid"); si la fuente es 'cita' (Terraform) con palabras tuyas, nunca más de 8 palabras seguidas iguales al fragmento (en inglés); si es 'reusar' pon en "quote" 4-25 palabras literales del fragmento. ES y EN nativos con tildes; mismo significado. No repitas un término ya existente en content/glossary/track19.json (si existe) ni en los de otras skills de la lista.
Escribe con Write ${OUT}/terminos_${m.modulo}.json: {"terms":[{"skill_id":"","term_es":"","term_en":"","definition_es":"","definition_en":"","fid":"","quote":""}]} y ejecuta python3 ${TOOLS}/check_lote.py ${OUT}/terminos_${m.modulo}.json ${PACK} --terminos hasta OK. Luego relee cada término contra su fragmento como un revisor adversario y corrige lo que falle (vuelve a ejecutar la comprobación). Responde con el objeto del esquema.`, 'terms ' + m.modulo)

const WS = { type: 'object', properties: { check_ok: { type: 'boolean' }, intentos: { type: 'number' } }, required: ['check_ok'] }
const JS = { type: 'object', properties: { check_ok: { type: 'boolean' }, gemelas: { type: 'array', items: { type: 'string' } } }, required: ['check_ok', 'gemelas'] }
const RS = { type: 'object', properties: { skill: { type: 'string' }, defectos: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, etiqueta: { type: 'string' }, motivo: { type: 'string' }, evidencia: { type: 'string' }, arreglo: { type: 'string' } }, required: ['id', 'etiqueta', 'motivo'] } }, resumen: { type: 'string' } }, required: ['skill', 'defectos'] }
const FS = { type: 'object', properties: { check_ok: { type: 'boolean' }, arreglados: { type: 'object' }, sustituidas: { type: 'array', items: { type: 'string' } } }, required: ['check_ok'] }
const TS = { type: 'object', properties: { check_ok: { type: 'boolean' }, terminos: { type: 'number' }, cambios: { type: 'string' } }, required: ['check_ok'] }
const A = (p, label, phase, schema) => agent(p, { label, phase, schema, model: MODEL })

if (args.modo === 'terminos') {
  return await parallel(args.modulos.map(m => () => A(termPrompt(m), 'terminos ' + m.modulo, 'Términos', TS).then(r => ({ modulo: m.modulo, r }))))
}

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
