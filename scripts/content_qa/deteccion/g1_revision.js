export const meta = {
  name: 'g1-deteccion-ciega',
  description: 'Prueba G1: revisores a ciegas (sin etiquetas), lotes de 15 por agente, cada lote guardado a disco',
  phases: [{ title: 'Revisar', detail: 'un agente por lote y revisor; guarda <outDir>/<rol>__lote<n>.json' }],
}

// args: {
//   dir:      carpeta con items/<bid>.json (SIN etiquetas; fuera del repo),
//   outDir:   carpeta del repo donde cada agente guarda su lote,
//   bids:     ids a revisar (positivas y controles),
//   lote:     ítems por agente (15),
//   reviewers:[{ rol: 'revisor-1', model: <id fijo> }, ...]   // el mapeo rol->modelo no va al repo
// }
// Sin clave: el revisor no sabe cuáles son defectos reales ni cuáles controles.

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
    const destino = `${args.outDir}/${rev.rol.replace(/ /g, '-')}__lote${String(n).padStart(3, '0')}.json`
    tareas.push(() => agent(
      `${REGLAS}\n\nTus ítems (lee cada uno): ${lote.map(b => `${args.dir}/items/${b}.json`).join(', ')}\n` +
      `Cuando termines, guarda con Write en ${destino} un JSON con exactamente esta forma: ` +
      `{"reviewer": "${rev.rol}", "lote": ${n}, "bids": ${JSON.stringify(lote)}, "verdicts": [...]} ` +
      `(los mismos veredictos que devuelves). No añadas nada más a ese fichero.`,
      { label: `${rev.rol} lote ${n}`, phase: 'Revisar', model: rev.model, schema: VEREDICTO },
    ).then(r => ({ reviewer: rev.rol, lote: n, destino, ok: !!r })))
  }
}
const res = await parallel(tareas)
const fallidos = res.filter(r => !r || !r.ok).length
if (fallidos) log(`AVISO: ${fallidos} lotes sin veredicto (null); score.py los cuenta como no marcados y lo informa`)
return res.filter(Boolean)
