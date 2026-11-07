export const meta = {
  name: 'reservadas-37-24-lote',
  description: '37.24: corregir candidatas del banco reservado (corregir o reescribir si gemela), juez de gemelas, revisor adversario y corrector, con fragmentos de docs.aws.amazon.com',
  phases: [{ title: 'Escribir' }, { title: 'Juez' }, { title: 'Revisar' }, { title: 'Corregir' }],
}
const S = args.dir
const Q = { type: 'object', properties: {
  slot: { type: 'integer' }, fragment_id: { type: 'string' },
  question_es: { type: 'string' }, question_en: { type: 'string' },
  options_es: { type: 'array', items: { type: 'string' }, minItems: 4, maxItems: 4 },
  options_en: { type: 'array', items: { type: 'string' }, minItems: 4, maxItems: 4 },
  correct_index: { type: 'integer', minimum: 0, maximum: 3 },
  explanation_es: { type: 'string' }, explanation_en: { type: 'string' },
  fragment: { type: 'string' }, source_url: { type: 'string' }, mode: { type: 'string', enum: ['corrected', 'new'] } },
  required: ['slot', 'fragment_id', 'question_es', 'question_en', 'options_es', 'options_en', 'correct_index', 'explanation_es', 'explanation_en', 'fragment', 'source_url', 'mode'] }
const W = { type: 'object', properties: { question: Q }, required: ['question'] }
const REVIEW = { type: 'object', properties: { defects: { type: 'array', items: { type: 'object', properties: {
  severity: { type: 'string', enum: ['blocker', 'major', 'minor'] }, issue: { type: 'string' }, fix: { type: 'string' } }, required: ['severity', 'issue', 'fix'] } } }, required: ['defects'] }
const JUDGE = { type: 'object', properties: { verdicts: { type: 'array', items: { type: 'object', properties: {
  idx: { type: 'integer' }, twin: { type: 'boolean' }, twin_of: { type: 'string' }, fact: { type: 'string' } }, required: ['idx', 'twin'] } } }, required: ['verdicts'] }
const RULES = `Reglas (Whetzy, ADR-59, variante «cita» de AWS). Pregunta para el BANCO RESERVADO DEL SIMULACRO de ${args.cert}: ${args.level}
- multiple_choice, 4 opciones, UNA correcta, deducible SOLO del texto de las páginas del paquete.
- REDACCIÓN PROPIA en enunciado, opciones y explicación (ES y EN): prohibido copiar más de 8 palabras consecutivas de las páginas en cualquier campo salvo "fragment" (los nombres de servicios o términos técnicos no cuentan).
- "fragment": cita LITERAL (1-3 frases seguidas) copiada tal cual de una de las páginas del paquete, que nombre su sujeto (no empieces en "It" ni a mitad de frase). "source_url": la URL de esa página. No se publica; es evidencia.
- Distractores plausibles y claramente falsos según el texto. Nada de opciones de una palabra. La correcta NO es la opción más larga ni la más corta (en ES y en EN). Sin coletillas de relleno ("en general", "por defecto", "typically", "by default"...).
- NADA de precios, cuotas, límites numéricos, regiones, tipos de instancia, versiones de modelos o de productos, fechas, preview/GA, ni sintaxis de API o SDK.
- Español neutro con tildes, inglés nativo, no traducción literal. Explicación ES y EN (2-4 frases): por qué la correcta lo es y por qué fallan las otras, sin afirmar nada que las páginas no digan.
- Conserva slot y fragment_id del paquete.`
const idx = Array.from({ length: args.n }, (_, i) => i)
const pk = i => `${S}/pack${String(i).padStart(2, '0')}.json`

phase('Escribir')
const written = await parallel(idx.map(i => () => agent(`Eres el ESCRITOR del hueco ${i}. Lee con Read ${pk(i)}: "question" es el candidato actual (con sus "review_defects" menores), "pages" son las páginas de la fuente oficial (texto), "neighbors" son las 8 preguntas más parecidas de TODO el banco y "same_skill_questions" son las demás de la skill. Decide:
(a) Si el candidato es un hecho NO cubierto ya por ninguna pregunta de "neighbors" ni de "same_skill_questions" (otro enunciado sobre el mismo hecho o la misma situación cuenta como cubierto), CORRÍGELO resolviendo sus defectos y manteniendo su hecho y su correct_index (mode "corrected").
(b) Si es gemelo de alguna, NO lo arregles: escribe una pregunta NUEVA (mode "new") sobre un hecho de "pages" que ninguna de esas preguntas cubra; elige tú el correct_index antes de escribir las opciones, sin patrón.
En ambos casos "fragment" y "source_url" salen de "pages".
${RULES}`, { schema: W, label: `escritor ${i}`, phase: 'Escribir', model: 'claude-sonnet-5-5' })))

phase('Juez')
const ok = written.map((w, i) => w ? { i, q: w.question } : null).filter(Boolean)
const judged = await agent(`Eres el JUEZ DE GEMELAS. Candidatas (JSON): ${JSON.stringify(ok.map(o => ({ idx: o.i, question_en: o.q.question_en, correct_en: o.q.options_en[o.q.correct_index], options_en: o.q.options_en })))}.
Para cada candidata, lee con Read el paquete ${S}/pack<NN>.json (NN = idx con dos cifras, p. ej. pack03.json) SOLO en los campos "neighbors" y "same_skill_questions", y compara además las candidatas entre sí. Una candidata es GEMELA si evalúa el mismo hecho o la misma situación que alguna pregunta del banco (práctica o reservada, de cualquier certificación) o de otra candidata, aunque cambien las palabras o el servicio de ejemplo; un hecho repetido de un track de aprendizaje NO es gemela. Un veredicto por candidata ("idx"), con "twin_of" (id de la gemela o "candidata N") y "fact" (el hecho evaluado, una frase).`, { schema: JUDGE, label: 'juez gemelas', phase: 'Juez', model: 'claude-sonnet-5-5' })
const verdict = new Map((judged ? judged.verdicts : []).map(v => [v.idx, v]))
log(`gemelas marcadas por el juez: ${[...verdict.values()].filter(v => v.twin).map(v => v.idx).join(', ') || 'ninguna'}`)

phase('Revisar')
const final = await pipeline(ok, async o => {
  let q = o.q, rewrote = false
  const v = verdict.get(o.i)
  if (v && v.twin) {
    const w2 = await agent(`El juez marcó tu pregunta del hueco ${o.i} como GEMELA de ${v.twin_of} (hecho: ${v.fact}). Lee ${pk(o.i)} y escribe una pregunta NUEVA (mode "new") sobre OTRO hecho de "pages" que no cubra ninguna pregunta de "neighbors", "same_skill_questions" ni la tuya anterior (JSON): ${JSON.stringify(q)}. Elige correct_index antes de las opciones.\n${RULES}`, { schema: W, label: `reescritor ${o.i}`, phase: 'Revisar', model: 'claude-sonnet-5-5' })
    if (w2) { q = w2.question; rewrote = true }
  }
  const rev = await agent(`Eres un REVISOR ADVERSARIO: buscas fallos, no apruebas por defecto. Pregunta (JSON): ${JSON.stringify(q)}. Lee ${pk(o.i)} ("pages" = fuente; "neighbors" y "same_skill_questions" = banco). Comprueba: (1) "fragment" aparece LITERAL en una de las páginas y nombra su sujeto; (2) la respuesta correcta se deduce de él; (3) ningún distractor es correcto o defendible; (4) nivel y skill de ${args.cert}; (5) ninguna copia de más de 8 palabras seguidas de las páginas en enunciado/opciones/explicación; (6) no es gemela de nada de "neighbors"/"same_skill_questions"; (7) sin precios/cuotas/versiones/fechas; (8) ES y EN nativos y paralelos; (9) la correcta no es la más larga ni la más corta; (10) sin coletillas de relleno. Severidad: blocker = respuesta incorrecta, dos correctas o no respaldada; major = distractor defendible, cita no literal, copia > 8 palabras, gemela, ambigüedad seria; minor = estilo.\n${RULES}`, { schema: REVIEW, label: `revisor ${o.i}`, phase: 'Revisar', model: 'claude-sonnet-5-5' })
  return { i: o.i, q, rev, rewrote }
}, async ({ i, q, rev, rewrote }) => {
  if (!rev || !rev.defects.length) return { i, q, rev, rewrote, fin: q, corrected: false }
  const c = await agent(`Eres el CORRECTOR. Pregunta (JSON): ${JSON.stringify(q)}. Defectos del revisor: ${JSON.stringify(rev.defects)}. Lee ${pk(i)} para las páginas. Arregla todos los blocker y major y los minor baratos manteniendo slot, fragment_id y correct_index; "fragment" debe seguir literal en las páginas. Si un defecto exige otro hecho, escribe una pregunta nueva sobre un hecho no cubierto.\n${RULES}`, { schema: W, label: `corrector ${i}`, phase: 'Corregir', model: 'claude-sonnet-5-5' })
  return { i, q, rev, rewrote, fin: c ? c.question : q, corrected: !!c }
})
return { n: ok.length, twins: [...verdict.values()].filter(v => v.twin).map(v => v.idx), results: final.filter(Boolean) }
