export const meta = {
  name: 'nube-track-batch',
  description: 'Escribe 12 skills nuevas de un track (preguntas, lección, término): escritor, juez de gemelas, revisor adversario, corrector (Sonnet 5.5)',
  phases: [
    { title: 'Escritor' },
    { title: 'Juez de gemelas' },
    { title: 'Revisor' },
    { title: 'Corrector' },
  ],
}

const W = args.work
const MODEL = 'claude-sonnet-5-5'
const NQ = args.nq || 12

const QITEM = {
  type: 'object',
  properties: {
    n: { type: 'integer' },
    correct_index: { type: 'integer' },
    scenario: { type: 'boolean' },
    is_code: { type: 'boolean' },
    is_fix: { type: 'boolean' },
    fixed_code: { type: 'string' },
    question_es: { type: 'string' },
    question_en: { type: 'string' },
    options_es: { type: 'array', items: { type: 'string' } },
    options_en: { type: 'array', items: { type: 'string' } },
    explanation_es: { type: 'string' },
    explanation_en: { type: 'string' },
    frag_id: { type: 'string' },
    quote: { type: 'string' },
  },
  required: ['n', 'correct_index', 'question_es', 'question_en', 'options_es', 'options_en', 'explanation_es', 'explanation_en', 'frag_id', 'quote'],
}
const LESSON = {
  type: 'object',
  properties: {
    title_es: { type: 'string' }, title_en: { type: 'string' },
    body_es: { type: 'string' }, body_en: { type: 'string' },
    difficulty: { type: 'string' }, duration_minutes: { type: 'integer' },
    frag_ids: { type: 'array', items: { type: 'string' } },
    language: { type: 'string' }, description_es: { type: 'string' }, description_en: { type: 'string' },
    example_code: { type: 'string' }, example_output: { type: 'string' },
  },
  required: ['title_es', 'title_en', 'body_es', 'body_en', 'difficulty', 'duration_minutes', 'frag_ids', 'language', 'description_es', 'description_en', 'example_code', 'example_output'],
}
const TERM = {
  type: 'object',
  properties: {
    term_es: { type: 'string' }, term_en: { type: 'string' },
    definition_es: { type: 'string' }, definition_en: { type: 'string' },
    category: { type: 'string' }, frag_id: { type: 'string' },
  },
  required: ['term_es', 'term_en', 'definition_es', 'definition_en', 'category', 'frag_id'],
}
const WRITE_SCHEMA = {
  type: 'object',
  properties: { questions: { type: 'array', items: QITEM }, lesson: LESSON, term: TERM },
  required: ['questions', 'lesson', 'term'],
}
const JUDGE_SCHEMA = {
  type: 'object',
  properties: {
    verdicts: { type: 'array', items: { type: 'object', properties: {
      n: { type: 'integer' }, twin: { type: 'boolean' }, twin_of: { type: 'string' }, note: { type: 'string' },
    }, required: ['n', 'twin'] } },
  },
  required: ['verdicts'],
}
const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    items: { type: 'array', items: { type: 'object', properties: {
      ref: { type: 'string' },
      defects: { type: 'array', items: { type: 'object', properties: {
        label: { type: 'string' }, kind: { type: 'string' }, note: { type: 'string' },
      }, required: ['label', 'kind', 'note'] } },
    }, required: ['ref', 'defects'] } },
  },
  required: ['items'],
}
const FIX_SCHEMA = {
  type: 'object',
  properties: {
    questions: { type: 'array', items: QITEM },
    lesson: LESSON,
    term: TERM,
    discarded: { type: 'array', items: { type: 'object', properties: { ref: { type: 'string' }, reason: { type: 'string' } }, required: ['ref', 'reason'] } },
  },
  required: ['questions', 'lesson', 'term', 'discarded'],
}

const RULES = `
REGLAS DE LAS PREGUNTAS (obligatorias):
- Primero decide correct_index (te lo fijo por pregunta) y solo después escribe las opciones. 4 opciones en ES y 4 en EN; la correcta va en la posición indicada en AMBOS idiomas.
- La respuesta correcta debe poder deducirse del fragmento citado, sin saber nada más. "quote" es una frase LITERAL (copiada tal cual, 8–40 palabras, inglés) del fragmento que sostiene la respuesta; "frag_id" es el id entre corchetes del fragmento.
- Al menos 7 de cada 12 preguntas son de escenario o decisión ("Un equipo tiene…, ¿qué debería hacer?", "¿Qué ocurre si…?"). Salvo las preguntas marcadas como de código, no hay código ejecutable en las preguntas, pero sí puede haber un fragmento corto de configuración, comando o registro dentro del enunciado.
- La correcta NO es la más larga ni la más corta de las cuatro (en caracteres, ambos idiomas). Los distractores tienen longitud y forma parecidas a la correcta.
- Distractores plausibles pero INEQUÍVOCAMENTE incorrectos según el fragmento; ninguno defendible. Nada de "todas las anteriores", "ninguna", ni absolutos vacíos (siempre/nunca/solo) como único truco.
- Sin coletillas de relleno al final de las opciones ("por defecto", "según la especificación", "de forma automática"…) y sin sufijos repetidos entre distractores.
- Explicación de 1–3 frases que dice por qué la correcta lo es (y, si ayuda, por qué falla el distractor más tentador). No repitas la pregunta.
- Español y English nativos y naturales, no traducción literal. Siglas y nombres de control (AC-2, MFA, SIEM, ATT&CK, least privilege) se dejan como en la fuente. Los nombres de campos, tipos y valores de protocolo salen del fragmento. Sin datos que caduquen (versiones, fechas, precios, cuotas y límites numéricos, regiones concretas, tipos de máquina concretos).
- Cada pregunta trata un hecho distinto; no dos preguntas de la misma skill con la misma idea ni la misma clave.
- No incluyas nada de memoria: cada hecho sale de un fragmento del paquete.
- NO copies párrafos: formula con tus palabras (el "quote" es solo la evidencia).`

function targets(i) {
  const base = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
  const sh = i % 4
  return base.map((_, k) => (base[(k + sh) % 12] + (k % 3 === 0 ? 0 : 0)) % 4)
}

function execBlock(sk) {
  if (!sk.exec_n) return 'En esta skill NINGUNA pregunta lleva código (is_code=false en todas): es conceptual y no se inventa ningún ejercicio.'
  const k = sk.exec_n
  return `PREGUNTAS CON CÓDIGO: las últimas ${k} (n=${NQ - k + 1}..${NQ}) llevan un bloque \`\`\`python de 4–12 líneas en el enunciado (ES y EN), SOLO biblioteca estándar (ipaddress, struct, binascii, base64, urllib.parse, hashlib, hmac, collections están permitidas), determinista (sin sockets, red, ficheros, hora ni azar), que modela de forma HONESTA ${sk.exec_hint}. is_code=true en todas.
  - Las primeras ${k - 1} de ellas son «¿Qué imprime este código?»: la correcta es EXACTAMENTE lo que imprime el programa (cadena idéntica en ES y EN); los tres distractores son salidas plausibles de variantes del programa.
  - La ÚLTIMA (n=${NQ}) es de tipo ARREGLA EL FALLO (is_fix=true): el código del enunciado tiene un fallo real y concreto (p. ej. orden de bytes, desplazamiento mal calculado, máscara equivocada) y NO lleva ningún comentario que lo delate (nada de «# BUG»). El enunciado explica el síntoma («devuelve X pero debería ser Y» o «lanza un error») y pregunta qué imprime la versión corregida. fixed_code = el programa corregido completo (se ejecutará: debe imprimir EXACTAMENTE la opción correcta). Las otras tres opciones son lo que imprimirían arreglos equivocados o el programa roto.
  Nada de ejercicios postizos: el código debe ser lo que alguien escribiría de verdad para analizar o construir ese protocolo. Sin código en el resto (is_code=false). Para las de código no rige la regla de longitud ni la de opciones de una palabra.`
}

const results = await pipeline(
  args.skills,
  async (sk, i) => {
    const pos = targets(i).slice(0, NQ)
    const prompt = `Eres el escritor de contenido de Whetzy. Skill: ${sk.id} «${sk.name_es}» / «${sk.name_en}» (track ${args.track}, módulo ${sk.module}). Alcance: ${sk.scope}

LEE el paquete de fragmentos de la fuente (tu única fuente): ${W}/pkg_${sk.id}.md
LEE las preguntas YA existentes más parecidas (están PROHIBIDAS: no repitas su hecho ni su situación, ni con otras palabras): ${W}/prohib_${sk.id}.json

Escribe ${NQ} preguntas de opción múltiple (n=1..${NQ}) con estas posiciones de la correcta (correct_index, base 0): ${JSON.stringify(pos)}.
Escribe también 1 lección corta y 1 término de glosario para la skill.
${execBlock(sk)}
${RULES}

LECCIÓN: body_es y body_en de 190–260 palabras CADA UNO (el límite duro es 150–300), explican el concepto con un ejemplo concreto de uso (puede incluir un comando o un registro de ejemplo en línea), con tus palabras, sin relleno, sin repetir pregunta-respuesta. Cada hecho sale de los fragmentos; frag_ids lista los fragmentos usados. difficulty: beginner|intermediate|advanced. duration_minutes: 20–45. Además: language='python'; description_es y description_en (1 frase cada una); example_code = 4–12 líneas de Python SOLO de biblioteca estándar, determinista (sin red, ficheros, hora ni azar), que modele de forma honesta el concepto de la skill (p. ej. un pequeño inventario, un registro, una comprobación de hash, una validación con re) y que imprima 2–5 líneas; example_output = lo que imprime EXACTAMENTE (se ejecutará y se comprobará; si no coincide se corrige a mano).
TÉRMINO: term_es/term_en (el concepto central de la skill), definición de 1–2 frases en ES y EN, category corta en inglés (p. ej. "Access Control"), frag_id del fragmento que la sostiene.`
    const w = await agent(prompt, { label: 'escribe ' + sk.id, phase: 'Escritor', schema: WRITE_SCHEMA, model: MODEL })
    if (!w) throw new Error('writer null ' + sk.id)
    const jprompt = `Eres el juez de gemelas de Whetzy. Recibes ${w.questions.length} preguntas nuevas de la skill ${sk.id} («${sk.name_en}») y debes decidir, una por una, si es GEMELA de alguna pregunta existente del banco.

Criterio (ADR-85 #5): una pregunta es gemela si plantea la misma situación y tiene la misma clave que otra del MISMO track (track17, las del banco con id q17…) o que cualquier pregunta de una CERTIFICACIÓN (las filas marcadas *CERT en el banco), aunque con otras palabras. Repetir un hecho de otro track de aprendizaje (sin *CERT, y que no sea track17) es refuerzo y NO es gemela. También marca twin=true si dos preguntas NUEVAS de este mismo lote tienen la misma idea/clave (marca la segunda) y pon twin_of="nuevaN".

El banco entero está en ${W}/bank.tsv (id, track, pregunta, "=> respuesta correcta"; ~12.000 líneas). Búscalo con Bash/grep por palabras clave de cada pregunta (varias búsquedas por pregunta, en inglés). Además tienes las 60 más parecidas por TF-IDF en ${W}/prohib_${sk.id}.json (no basta con mirarlas).

PREGUNTAS NUEVAS:
${JSON.stringify(w.questions.map(q => ({ n: q.n, q: q.question_en, correct: q.options_en[q.correct_index], options: q.options_en })))}

Devuelve un veredicto por cada n. En duda razonable de gemela con track17 o con una certificación, marca twin=true y di cuál (twin_of=id) y por qué en note.`
    const j = await agent(jprompt, { label: 'juez ' + sk.id, phase: 'Juez de gemelas', schema: JUDGE_SCHEMA, model: MODEL })
    const twins = new Set((j ? j.verdicts : []).filter(v => v.twin).map(v => v.n))
    const keep = w.questions.filter(q => !twins.has(q.n))
    const rprompt = `Eres el revisor ADVERSARIO de Whetzy (revisión completa, no por muestreo). Skill ${sk.id} «${sk.name_en}». Tu trabajo es encontrar defectos, no confirmar.

Fuente: ${W}/pkg_${sk.id}.md (fragmentos con su id entre corchetes). Contrasta CADA pregunta, la lección y el término con su fragmento.

Defectos y etiquetas:
- blocker: respuesta correcta no respaldada por el fragmento o falsa; dos opciones correctas; clave en posición distinta de la declarada en un idioma; ES y EN no dicen lo mismo.
- major: pregunta con código (is_code=true) cuyo programa no modela de forma honesta el concepto (ejercicio postizo) o cuya salida real no coincide con la correcta; distractor defendible como correcto; error técnico; "quote" no literal o ausente del fragmento; pregunta que se responde sin leer nada (trivial) o ambigua; redundancia con otra pregunta de la lista; correcta claramente la más larga o la más corta en ES o EN; coletilla de relleno en una opción; copia de más de 8 palabras seguidas del fragmento en preguntas/opciones/lección; dato que caduca (versión, fecha); lección con menos de 150 o más de 300 palabras en algún idioma; lección con hechos que ningún fragmento respalda.
- minor: estilo, naturalidad, explicación floja.
Para cada elemento devuelve ref = "q<n>", "lesson" o "term" y la lista de defectos (vacía si ninguno). Verifica los quotes buscándolos literalmente en el fichero. Cuenta las palabras de la lección en ambos idiomas.

CONTENIDO A REVISAR:
${JSON.stringify({ questions: keep, lesson: w.lesson, term: w.term })}`
    const r = await agent(rprompt, { label: 'revisa ' + sk.id, phase: 'Revisor', schema: REVIEW_SCHEMA, model: MODEL })
    const fprompt = `Eres el corrector de Whetzy. Skill ${sk.id} «${sk.name_en}». Arregla TODOS los defectos marcados por el revisor (blocker, major y minor) sin cambiar lo que está bien. Lo que no se pueda arreglar se descarta (lista "discarded"): no se rebaja la etiqueta. Conserva n y correct_index de cada pregunta (si arreglar exige moverla, mueve la correcta en AMBOS idiomas y actualiza correct_index). Las reglas siguen vigentes:
${RULES}

Fuente: ${W}/pkg_${sk.id}.md. La lección mantiene 150–300 palabras en ES y EN. Devuelve el conjunto completo corregido (questions sin las descartadas, lesson, term, discarded).

REVISIÓN:
${JSON.stringify(r)}

CONTENIDO ACTUAL:
${JSON.stringify({ questions: keep, lesson: w.lesson, term: w.term })}`
    const f = await agent(fprompt, { label: 'corrige ' + sk.id, phase: 'Corrector', schema: FIX_SCHEMA, model: MODEL })
    return { skill: sk.id, written: w.questions.length, twins: [...twins], verdicts: j ? j.verdicts : null, review: r, fixed: f }
  },
)
return results
