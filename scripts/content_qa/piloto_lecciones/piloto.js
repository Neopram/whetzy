export const meta = {
  name: 'piloto-leccion-larga',
  description: 'Piloto de 10 lecciones largas (track01) con Haiku escribe y revisa; cada agente guarda a disco',
  phases: [{ title: 'Escribir', detail: 'un agente por lección desde su fragmento de fuente' }, { title: 'Revisar', detail: 'voto de 3 revisores Haiku por lección' }],
}

// args: { fuente: ruta raíz del corpus, outDir, lecciones: [{id, fichero, titulo_es, titulo_en}], revisores: [rol...], modelo }

const ESQUEMA = `Devuelve un JSON con: {"id","titulo_es","titulo_en","escenario_es","escenario_en","concepto_es","concepto_en","ejemplo_es","ejemplo_en","codigo","salida_esperada","errores_es","errores_en","resumen_es","resumen_en","fuentes":[{"ruta","seccion"}]}.`

const REGLAS = `Eres autor de lecciones de Whetzy (Python básico). Escribe desde tu fichero de fuente, que puedes leer con Read.
- Español neutro con tildes (sin voseo) y inglés nativo, no traducción literal. Longitud orientativa 1.000–1.500 palabras por idioma.
- Bloques: escenario real, concepto, ejemplo resuelto con pasos, errores típicos, resumen y fuente.
- El campo "codigo" es Python autocontenido de 5–15 líneas, y "salida_esperada" es exactamente su salida (no la imagines: ejecútalo con Bash, python3 -I -c, antes de devolverlo).
- PROHIBIDO copiar más de 8 palabras consecutivas de la fuente, salvo nombres de funciones o términos técnicos.
- No inventes funciones ni versiones: solo lo que dice la fuente.
- Guarda el JSON con Write en la ruta indicada y devuelve el mismo JSON.`

const REVISION = {
  type: 'object',
  properties: {
    defectos: { type: 'array', items: { type: 'object', properties: {
      severidad: { type: 'string', enum: ['blocker', 'major', 'minor'] },
      tipo: { type: 'string', enum: ['tecnico', 'fuente', 'copia', 'idioma', 'relleno', 'otro'] },
      nota: { type: 'string' } }, required: ['severidad', 'tipo', 'nota'] } },
    codigo_ejecuta_y_coincide: { type: 'boolean' },
  },
  required: ['defectos', 'codigo_ejecuta_y_coincide'],
}

const lecciones = args.lecciones
log(`${lecciones.length} lecciones; revisores: ${args.revisores.join(', ')}`)

phase('Escribir')
const escritas = await parallel(lecciones.map(l => () => agent(
  `${REGLAS}\nFuente: ${args.fuente}/${l.fichero}\nSalida: ${args.outDir}/${l.id}.json\nTítulo: ${l.titulo_es} / ${l.titulo_en}\n${ESQUEMA}`,
  { label: `escribe ${l.id}`, phase: 'Escribir', model: args.modelo },
).then(r => ({ id: l.id, ok: !!r }))))

phase('Revisar')
const tareas = []
for (const l of lecciones) for (const rol of args.revisores) {
  tareas.push(() => agent(
    `Eres revisor adversario. Lee con Read la lección ${args.outDir}/${l.id}.json y su fuente ${args.fuente}/${l.fichero}.\n` +
    `Busca: errores técnicos, afirmaciones que la fuente no respalda, copia de más de 8 palabras consecutivas, idioma mal usado, relleno.\n` +
    `Ejecuta el código con Bash (python3 -I) y dime si coincide con salida_esperada.\n` +
    `No apruebes por defecto. Devuelve el veredicto estructurado y guárdalo con Write en ${args.outDir}/${l.id}.revision-${rol}.json.`,
    { label: `revisa ${l.id} ${rol}`, phase: 'Revisar', model: args.modelo, schema: REVISION },
  ).then(r => ({ id: l.id, rol, out: r })))
}
const revisadas = await parallel(tareas)
return { escritas: escritas.filter(Boolean), revisadas: revisadas.filter(Boolean) }
