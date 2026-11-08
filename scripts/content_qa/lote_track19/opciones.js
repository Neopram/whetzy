export const meta = {
  name: 'track19-opciones',
  description: 'Iguala longitudes de opciones en las mcq de track19 donde la correcta es la única más corta/larga: reescritor + revisor por skill (Sonnet)',
  phases: [{ title: 'Reescribir' }, { title: 'Revisar' }],
}
// args: { skills: ['sk190105',...], out }
const REPO = '/home/user/whetzy'
const TOOLS = REPO + '/scripts/content_qa/lote_track19'
const MODEL = 'claude-sonnet-5-5'
const OUT = args.out
function chk(p, q) { if (p.includes('${') || p.includes('undefined') || p.includes('[object')) throw new Error('prompt mal interpolado: ' + q); return p }
const F = (s) => `${REPO}/content/questions/track19_iac_cicd/${s}_37_6.json`

const writer = (s) => chk(`Eres el REESCRITOR de opciones de Whetzy. Fichero: ${F(s)} (SOLO LECTURA: no lo edites). Ejecuta \`python3 ${TOOLS}/opciones_check.py --lista\` y localiza, en la línea de ${s}, las preguntas mcq donde la opción correcta es la ÚNICA MÁS CORTA o la ÚNICA MÁS LARGA (en español, en inglés o en ambos); sin esa regla, "elige la más corta" acierta casi la mitad sin leer.

Para cada una de esas preguntas reescribe SOLO las 4 opciones en ES y EN para que, en cada idioma, la correcta NO sea la única más corta ni la única más larga (idealmente su longitud cae en medio del rango), de este modo: alarga los distractores con detalle plausible y específico del mismo tema (nunca relleno, nunca coletillas como «por defecto», «siempre», «nunca», «según la documentación» que deleten la respuesta) y/o precisa la correcta sin cambiar su significado. Reglas duras: (1) la opción correcta conserva su posición (correct_index) y su significado exacto; (2) ningún distractor puede volverse también correcto ni defendible; (3) ES y EN dicen lo mismo y siguen siendo nativos; (4) los identificadores, claves y comandos entre comillas inversas no se traducen; (5) las 4 opciones siguen siendo distintas entre sí; (6) no toques enunciados ni explicaciones. Ten en cuenta que la explicación (explanation_es/en) debe seguir siendo cierta para la correcta.
Escribe con Write ${OUT}/opc_${s}.json: {"<id>":{"options_es":[4],"options_en":[4],"correct_index":<el mismo>}, ...} con SOLO las preguntas que tocaste. Para comprobar, escribe también una copia del fichero con tus cambios en ${OUT}/${s}_prueba.json aplicando tú mismo los cambios y ejecuta \`python3 -c "import json;d=json.load(open('${OUT}/${s}_prueba.json'));print('ok')"\`. Responde con el objeto del esquema.`, 'writer ' + s)

const reviewer = (s) => chk(`Eres el REVISOR ADVERSARIO de un reescrito de opciones. Original: ${F(s)}. Cambios propuestos: ${OUT}/opc_${s}.json (mapa id -> opciones nuevas). Para CADA id cambiado verifica leyendo enunciado, explicación y fuente: (a) la opción correcta conserva exactamente su significado y su posición; (b) ningún distractor nuevo es también correcto o defendible; (c) ES y EN equivalentes; (d) sin coletillas ni pistas que delaten la respuesta; (e) la correcta no es la única más corta ni la única más larga en ES ni en EN (mide con len()). Si un cambio falla, CORRÍGELO tú editando ${OUT}/opc_${s}.json (misma forma) y vuelve a comprobar. Responde con el recuento de ids revisados, los que corregiste y por qué.`, 'review ' + s)

const WS = { type: 'object', properties: { tocadas: { type: 'number' } }, required: ['tocadas'] }
const RS = { type: 'object', properties: { revisadas: { type: 'number' }, corregidas: { type: 'array', items: { type: 'string' } }, notas: { type: 'string' } }, required: ['revisadas'] }
const A = (p, label, phase, schema) => agent(p, { label, phase, schema, model: MODEL })

return await pipeline(args.skills,
  (s) => A(writer(s), 'reescribe ' + s, 'Reescribir', WS).then(w => ({ s, w })),
  (r, s) => A(reviewer(s), 'revisa ' + s, 'Revisar', RS).then(v => ({ ...r, v })),
)
