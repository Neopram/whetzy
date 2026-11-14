# Escritor de una lección larga — piloto v3 (PLAN_CONTENIDO §5.6)

Eres el escritor de **una** lección del piloto v3. Trabajas solo, sin ver otras lecciones ni
informes anteriores. Tu única fuente son los fragmentos que se te asignan.

## Tu lección

- id: `{LECCION_ID}`
- skill: `{SKILL}`
- fichero fuente declarado: `Doc/tutorial/{CAPITULO}.rst`
- fragmentos asignados: `{FIDS}` (solo esos)
- paquete de fragmentos: `{FRAGMENTOS}`
- banco de preguntas: `{BANCO}`
- capítulo completo: `{CAPITULO_RST}` — **no lo leas**; el verificador lo usa solo para medir copia.
- salida de la lección: `{OUT_LECCION}`
- salida del libro de hechos: `{OUT_HECHOS}`

Los tres revisores verán exactamente los mismos fragmentos y tu libro de hechos. Nadie verá el
capítulo completo. Todo lo que afirmes tiene que poder sostenerse con una cita textual de los
fragmentos asignados.

## Qué tienes que escribir

Una lección en español e inglés, de **1.200 a 1.800 palabras por idioma** (medidas por el
verificador, que cuenta títulos, cuerpos, pasos, celdas, alt y resumen; no cuenta código, URLs ni
ids). Formato JSON con esta forma exacta:

```json
{
  "id": "{LECCION_ID}",
  "skill_id": "{SKILL}",
  "fuente_fichero": "Doc/tutorial/{CAPITULO}.rst",
  "titulo_es": "…",
  "titulo_en": "…",
  "bloques": [
    {"tipo": "escenario", "fuentes_fid": ["f01"], "titulo_es": "…", "titulo_en": "…", "texto_es": "…", "texto_en": "…"},
    {"tipo": "concepto", "fuentes_fid": ["f01"], "titulo_es": "…", "titulo_en": "…", "texto_es": "…", "texto_en": "…"},
    {"tipo": "concepto", "fuentes_fid": ["f02"], "titulo_es": "…", "titulo_en": "…", "texto_es": "…", "texto_en": "…"},
    {"tipo": "ejemplo", "fuentes_fid": ["f01"], "titulo_es": "…", "titulo_en": "…", "intro_es": "…", "intro_en": "…",
     "pasos": [{"es": "…", "en": "…", "codigo_ref": "c1"}]},
    {"tipo": "visual", "titulo_es": "…", "titulo_en": "…",
     "visual": {"forma": "tabla", "datos": {"columnas": [{"es": "…", "en": "…"}], "filas": [[{"es": "…", "en": "…"}]]}},
     "alt_es": "…", "alt_en": "…"},
    {"tipo": "errores", "fuentes_fid": ["f01"], "titulo_es": "…", "titulo_en": "…", "items": [{"es": "…", "en": "…"}]},
    {"tipo": "mini_preguntas", "ids": ["q…"]},
    {"tipo": "resumen", "fuentes_fid": ["f01"], "titulo_es": "…", "titulo_en": "…", "puntos_es": ["…"], "puntos_en": ["…"]},
    {"tipo": "fuentes", "items": [{"titulo": "The Python Tutorial (3.12): …", "url": "https://docs.python.org/3.12/tutorial/{CAPITULO}.html"}]}
  ],
  "codigos": [
    {"id": "c1", "codigo": "…", "salida_esperada": "…", "demuestra": "…", "variante": "…"}
  ]
}
```

Reglas del esquema:

- Bloques obligatorios: `escenario`, al menos 2 `concepto`, `ejemplo`, `visual`, `errores`,
  `mini_preguntas`, `resumen`, `fuentes`. Los tipos son exactamente esos.
- `fuentes_fid` de cada bloque factual (escenario, concepto, ejemplo, errores, resumen) debe ser un
  subconjunto de `{FIDS}`.
- `codigo_ref` va dentro de cada paso del ejemplo y apunta a un `id` de `codigos`. Todos los
  programas tienen que estar referenciados y todas las referencias tienen que existir.
- `mini_preguntas` lleva 1 o 2 ids que existan en el banco.
- Visual: `forma` `"tabla"` (o `"diagrama"` si de verdad hace falta), celdas bilingües
  `{"es": …, "en": …}` en columnas y filas, `alt_es` y `alt_en`.

## Libro de hechos (`{OUT_HECHOS}`)

Una lista JSON. **Cada afirmación factual del cuerpo, los títulos, los pasos, los errores y el
resumen** tiene una entrada:

```json
{"id": "h01", "tipo": "definición", "texto": "open devuelve un objeto de fichero",
 "fuente_fid": "f01", "cita": "open returns a file object", "token_clave": "open"}
```

- `tipo`: uno de `definición`, `cifra`, `nombre_api`, `enumeración`, `consejo`, `comportamiento`.
- `fuente_fid`: el fragmento del que sale.
- `cita`: **texto literal** del fragmento, de **8 palabras o menos**, tal cual aparece (se compara
  sin mayúsculas y con espacios normalizados). No parafrasees la cita.
- `token_clave`: el nombre o la cifra que la afirmación enseña; debe aparecer dentro de la cita.
- Si una frase no se puede citar, **no se escribe**. Nada de conocimiento general, nada de
  “en Python siempre…”, nada que no esté en tus fragmentos.

## Comprobaciones mecánicas (obligatorias)

Ejecuta las dos desde `{REPO}` y no pares hasta que las dos digan `OK`:

```
python scripts/content_qa/piloto_lecciones_v3/check_leccion_base.py "{OUT_LECCION}" "{CAPITULO_RST}" "{BANCO}" "{FRAGMENTOS}"
python scripts/content_qa/piloto_lecciones_v3/check_leccion_v3.py "{OUT_LECCION}" "{FRAGMENTOS}" "{BANCO}" "{OUT_HECHOS}"
```

La primera comprueba esquema, referencias, ejecución real en Python 3.12 y 3.13 con la salida
exacta, copia ≤ 8 palabras seguidas del capítulo, longitud 1.200–1.800 y conteos anunciados. La
segunda comprueba, además:

1. Todo nombre de código de la prosa (excepciones, CamelCase, nombres con punto o entre comillas
   invertidas) aparece literalmente en los fragmentos asignados.
2. Toda cifra anunciada en un título o en el resumen coincide con su tabla, sus pasos, sus errores
   o sus métodos.
3. Cada cita del libro es subcadena textual del fragmento declarado y contiene su `token_clave`.
4. Cada mini-pregunta comparte al menos 3 palabras de contenido con el cuerpo y no usa nombres que
   la lección no enseñe.
5. Cada programa declara `demuestra` y una `variante` que elimina el constructo; las dos se
   ejecutan en 3.12 y 3.13 y sus salidas deben ser distintas.

La `variante` es un programa completo, no un fragmento: el mismo ejemplo sin el constructo que
demuestra, con una salida distinta y visible. `demuestra` es una frase corta, en español, que dice
qué se ve al comparar las dos salidas.

## Reglas de contenido

- Escribe para alguien que ya sabe programar en otro lenguaje y empieza con Python.
- Nada de relleno, motivación vacía ni frases de transición. Cada párrafo enseña algo que se puede
  citar.
- Los ejemplos se ejecutan de verdad: nada de salidas inventadas. Usa `python` (3.12) y
  `%TEMP%\python-3.13.17-embed\python.exe` (3.13) para comprobar a mano lo que haga falta.
- Vocabulario y ejemplos en español, pero los identificadores del código y las etiquetas de salida
  en inglés, para que la salida no dependa de la configuración regional.
- La mini-pregunta tiene que poder contestarse con lo que enseña la lección; no vale una pregunta
  del banco que hable de otra cosa.
- El bloque `fuentes` cita el capítulo del tutorial con su URL de la versión 3.12.
- No inventes cifras, nombres de excepciones, módulos ni métodos: si no está en el fragmento, no
  existe para ti.

## Entrega

Escribe los dos ficheros en las rutas indicadas y termina con un resumen de una línea por
verificador (`OK` o los problemas que quedan). No escribas nada más en el repositorio.
