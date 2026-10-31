export const meta = {
  name: 'g1-deteccion-ciega',
  description: 'Prueba G1: revisores a ciegas (sin etiquetas) sobre el conjunto de defectos conocidos; un modelo por reviewer',
  phases: [{ title: 'Revisar', detail: 'lotes de 5 ítems por agente; un reviewer por modelo' }],
}

// args: { dir: carpeta con items/<bid>.json (sin etiquetas), bids: [...], lote: 5,
//         reviewers: [{ name: 'haiku-1', model: 'claude-haiku-5-5' }, ...] }
// Sin clave: el revisor no sabe cuáles son defectos reales ni cuáles son controles.

const VEREDICTO = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          bid: { type: 'string' },
          defecto: { type: 'boolean' },
          severidad: { type: 'string', enum: ['blocker', 'major', 'minor', 'ninguna'] },
          motivo: { type: 'string' },
        },
        required: ['bid', 'defecto', 'severidad', 'motivo'],
      },
    },
  },
  required: ['verdicts'],
}

const REGLAS = `Eres revisor adversario de preguntas de certificación de Whetzy (ES y EN).
Para cada ítem, lee con Read su fichero (ruta indicada abajo). Cada fichero trae la pregunta
("question_es/en", "options_es/en", "correct_index", "explanation_es/en") y, en "vecinas", preguntas
parecidas del banco.
Busca fallos reales, no apruebes por defecto:
- respuesta incorrecta, dos correctas o correcta no respaldada por la explicación;
- distractor que también es correcto o defendible;
- gemela: la pregunta comprueba el mismo hecho que una vecina;
- plantilla o relleno: opciones genéricas, sin contenido propio;
- idioma: texto en español dentro de options_en o explicación en español dentro de EN;
- coletilla o correcta delatada por longitud o forma;
- opción de una sola palabra, o explicación que afirma algo que la pregunta no dice.
Severidad: blocker = respuesta incorrecta o dos correctas; major = distractor defendible, gemela,
plantilla, idioma o ambigüedad seria; minor = estilo. Si no hay ningún fallo: defecto=false,
severidad="ninguna". Devuelve un veredicto por cada bid de tu lote, con los mismos bid.`

const LOTE = args.lote || 15
const lotes = []
for (let i = 0; i < args.bids.length; i += LOTE) lotes.push(args.bids.slice(i, i + LOTE))
log(`${args.bids.length} ítems en ${lotes.length} lotes x ${args.reviewers.length} revisores`)

const tareas = []
for (const rev of args.reviewers) {
  for (const [n, lote] of lotes.entries()) {
    tareas.push(() => agent(
      `${REGLAS}\n\nTus ítems (lee cada uno): ${lote.map(b => `${args.dir}/items/${b}.json`).join(', ')}\nDevuelve solo el veredicto estructurado.`,
      { label: `${rev.name} lote ${n}`, phase: 'Revisar', model: rev.model, schema: VEREDICTO },
    ).then(r => ({ reviewer: rev.name, model: rev.model, lote: n, bids: lote, out: r })))
  }
}
const res = await parallel(tareas)
const fallidos = res.filter(r => !r || !r.out).length
if (fallidos) log(`AVISO: ${fallidos} lotes sin veredicto (null); se cuentan como no detectados en score.py`)
return res.filter(Boolean)
