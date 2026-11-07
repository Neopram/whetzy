export const meta = {
  name: 'reservadas-37-24-agrupado',
  description: '37.24 agrupado por skill: escritor, juez de gemelas, reescritor de gemelas, revisor, corrector y re-revisor, un agente por skill y fase; más re-revisión del piloto',
  phases: [{ title: 'Escribir' }, { title: 'Juez' }, { title: 'Revisar' }, { title: 'Corregir' }, { title: 'Re-revisar' }],
}
const S = args.dir
const QP = { slot: { type: 'integer' }, fragment_id: { type: 'string' }, k: { type: 'integer' },
  question_es: { type: 'string' }, question_en: { type: 'string' },
  options_es: { type: 'array', items: { type: 'string' }, minItems: 4, maxItems: 4 },
  options_en: { type: 'array', items: { type: 'string' }, minItems: 4, maxItems: 4 },
  correct_index: { type: 'integer', minimum: 0, maximum: 3 },
  explanation_es: { type: 'string' }, explanation_en: { type: 'string' },
  fragment: { type: 'string' }, source_url: { type: 'string' }, mode: { type: 'string', enum: ['corrected', 'new'] } }
const QREQ = ['slot', 'fragment_id', 'k', 'question_es', 'question_en', 'options_es', 'options_en', 'correct_index', 'explanation_es', 'explanation_en', 'fragment', 'source_url', 'mode']
const WS = { type: 'object', properties: { questions: { type: 'array', items: { type: 'object', properties: QP, required: QREQ } } }, required: ['questions'] }
const RV = { type: 'object', properties: { reviews: { type: 'array', items: { type: 'object', properties: { k: { type: 'integer' }, defects: { type: 'array', items: { type: 'object', properties: {
  severity: { type: 'string', enum: ['blocker', 'major', 'minor'] }, issue: { type: 'string' }, fix: { type: 'string' } }, required: ['severity', 'issue', 'fix'] } } }, required: ['k', 'defects'] } } }, required: ['reviews'] }
const JD = { type: 'object', properties: { verdicts: { type: 'array', items: { type: 'object', properties: {
  k: { type: 'integer' }, twin: { type: 'boolean' }, twin_of: { type: 'string' }, fact: { type: 'string' } }, required: ['k', 'twin'] } } }, required: ['verdicts'] }
const RULES = `Reglas (Whetzy, ADR-59, variante «cita» de AWS). Preguntas para el BANCO RESERVADO DEL SIMULACRO de ${args.cert}: ${args.level}
- multiple_choice, 4 opciones, UNA correcta, deducible SOLO del texto de las páginas del paquete.
- REDACCIÓN PROPIA en enunciado, opciones y explicación (ES y EN): prohibido copiar más de 8 palabras consecutivas de las páginas en cualquier campo salvo "fragment" (los nombres de servicios o términos técnicos no cuentan).
- "fragment": cita LITERAL (1-3 frases seguidas) copiada tal cual de una de las páginas del paquete, que nombre su sujeto (no empieces en "It" ni a mitad de frase). "source_url": la URL de esa página. No se publica; es evidencia.
- Distractores plausibles y claramente falsos según el texto. Nada de opciones de una palabra. La correcta NO es la opción más larga ni la más corta (en ES y en EN). Sin coletillas de relleno.
- NADA de precios, cuotas, límites numéricos, regiones, tipos de instancia, versiones de modelos o de productos, fechas, preview/GA, ni sintaxis de API o SDK.
- Español neutro con tildes, inglés nativo, no traducción literal. Explicación ES y EN (2-4 frases), sin afirmar nada que las páginas no digan.
- Conserva slot, fragment_id y k de cada ítem del paquete; devuelve TODAS las preguntas del paquete, en orden de k.`
const pf = sk => `${S}/g/${sk}.json`

const out = await pipeline(args.skills, async sk => {
  const w = await agent(`Eres el ESCRITOR de la skill ${sk}. Lee con Read ${pf(sk)}: "pages" son las páginas de la fuente oficial, "same_skill_questions" las preguntas ya en el banco de esta skill y "items" los candidatos (cada uno con "question", sus "review_defects" menores y sus "neighbors": las preguntas más parecidas de TODO el banco). Para CADA item decide:
(a) si su hecho NO está cubierto por ninguna pregunta de sus "neighbors" ni de "same_skill_questions" (otro enunciado del mismo hecho o la misma situación cuenta como cubierto), CORRÍGELO resolviendo sus defectos, manteniendo hecho y correct_index (mode "corrected");
(b) si es gemelo de alguna, escribe una pregunta NUEVA (mode "new") sobre un hecho de "pages" que ninguna de esas preguntas ni las de tus otros items cubra, eligiendo tú el correct_index antes de escribir las opciones (repártelos sin patrón entre los items).
Los items de una skill deben evaluar hechos DISTINTOS entre sí.
${RULES}`, { schema: WS, label: `escritor ${sk}`, phase: 'Escribir', model: 'claude-sonnet-5-5' })
  if (!w) return null
  const j = await agent(`Eres el JUEZ DE GEMELAS de la skill ${sk}. Preguntas candidatas (JSON): ${JSON.stringify(w.questions.map(q => ({ k: q.k, question_en: q.question_en, correct_en: q.options_en[q.correct_index], options_en: q.options_en })))}.
Lee con Read ${pf(sk)} SOLO los campos "same_skill_questions" y, por cada item, sus "neighbors" (items[k].neighbors; ojo: los neighbors son de la pregunta ORIGINAL del item, no de la reescrita; juzga por el hecho). Una candidata es GEMELA si evalúa el mismo hecho o la misma situación que alguna pregunta del banco (práctica o reservada, de cualquier certificación) o de otra candidata de este lote, aunque cambien las palabras o el servicio de ejemplo. Un hecho repetido de un track de aprendizaje NO es gemela. Un veredicto por k con "twin_of" y "fact".`, { schema: JD, label: `juez ${sk}`, phase: 'Juez', model: 'claude-sonnet-5-5' })
  const twins = (j ? j.verdicts : []).filter(v => v.twin)
  let qs = w.questions
  if (twins.length) {
    const w2 = await agent(`El juez marcó estas preguntas de la skill ${sk} como GEMELAS (JSON): ${JSON.stringify(twins)}. Preguntas actuales del lote (JSON): ${JSON.stringify(qs)}. Lee ${pf(sk)} y, SOLO para los k marcados, escribe una pregunta NUEVA (mode "new") sobre OTRO hecho de "pages" que no cubra ninguna pregunta de "same_skill_questions", de los "neighbors" ni de las demás del lote. Devuelve SOLO esas preguntas.\n${RULES.replace('devuelve TODAS las preguntas del paquete, en orden de k', 'devuelve solo las pedidas')}`, { schema: WS, label: `reescritor ${sk}`, phase: 'Juez', model: 'claude-sonnet-5-5' })
    if (w2) qs = qs.map(q => w2.questions.find(n => n.k === q.k) || q)
  }
  const r = await agent(`Eres un REVISOR ADVERSARIO de la skill ${sk}: buscas fallos, no apruebas por defecto. Preguntas (JSON): ${JSON.stringify(qs)}. Lee ${pf(sk)} ("pages" = fuente; "same_skill_questions" y "neighbors" = banco). Para CADA pregunta comprueba: (1) "fragment" LITERAL en una de las páginas y nombra su sujeto; (2) la respuesta correcta se deduce de él; (3) ningún distractor correcto o defendible; (4) nivel y skill de ${args.cert}; (5) ninguna copia de más de 8 palabras seguidas de las páginas fuera de "fragment"; (6) no gemela de nada del banco ni de otra del lote; (7) sin precios/cuotas/versiones/fechas; (8) ES y EN nativos y paralelos; (9) la correcta no es la más larga ni la más corta; (10) sin coletillas. Severidad: blocker = respuesta incorrecta, dos correctas o no respaldada; major = distractor defendible, cita no literal, copia > 8 palabras, gemela, ambigüedad seria; minor = estilo. Un elemento por k (con defects vacío si está limpia).\n${RULES}`, { schema: RV, label: `revisor ${sk}`, phase: 'Revisar', model: 'claude-sonnet-5-5' })
  const bad = r ? r.reviews.filter(x => x.defects.length) : []
  let fin = qs, corr = false
  if (bad.length) {
    const c = await agent(`Eres el CORRECTOR de la skill ${sk}. Preguntas (JSON): ${JSON.stringify(qs)}. Defectos del revisor (JSON): ${JSON.stringify(bad)}. Lee ${pf(sk)} para las páginas. Arregla todos los blocker y major y los minor baratos de las preguntas con defectos (las demás, cópialas sin cambios) manteniendo slot, fragment_id, k y correct_index; "fragment" literal en las páginas. Si un defecto exige otro hecho, escribe una pregunta nueva sobre un hecho no cubierto. Devuelve TODAS.\n${RULES}`, { schema: WS, label: `corrector ${sk}`, phase: 'Corregir', model: 'claude-sonnet-5-5' })
    if (c) { fin = c.questions; corr = true }
  }
  const rr = await agent(`Eres el RE-REVISOR ADVERSARIO de la skill ${sk}, sobre la versión FINAL. Preguntas (JSON): ${JSON.stringify(fin)}. Lee ${pf(sk)}. Mismas 10 comprobaciones que un revisor (cita literal y con sujeto, respuesta deducible, sin distractor defendible, nivel, copia > 8 palabras, gemela, datos caducos, ES/EN, correcta ni la más larga ni la más corta, sin coletillas). Un elemento por k.\n${RULES}`, { schema: RV, label: `re-revisor ${sk}`, phase: 'Re-revisar', model: 'claude-sonnet-5-5' })
  return { sk, written: w.questions, twins, review1: r, final: fin, corrected: corr, review2: rr }
})

// Re-revisión del piloto (9 corregidas sin re-revisar): dos revisores sobre 5 preguntas cada uno
const pilot = JSON.parse(args.pilotJson)
const prr = await parallel([pilot.slice(0, 5), pilot.slice(5)].map((grp, n) => () => agent(`Eres un RE-REVISOR ADVERSARIO. Preguntas (JSON, cada una con su "pack": ruta del paquete con sus páginas fuente): ${JSON.stringify(grp)}. Para cada una lee con Read su paquete (campos "pages", "same_skill_questions", "neighbors") y comprueba las 10 cosas habituales: cita literal y con sujeto, respuesta deducible, sin distractor defendible, nivel de ${args.cert}, copia > 8 palabras fuera de "fragment", gemela, datos caducos, ES/EN, correcta ni la más larga ni la más corta, sin coletillas. Un elemento por k (k = campo "k").\n${RULES}`, { schema: RV, label: `re-revisor piloto ${n}`, phase: 'Re-revisar', model: 'claude-sonnet-5-5' })))
return { groups: out.filter(Boolean), pilotRereview: prr }
