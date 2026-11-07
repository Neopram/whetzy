import json,re,subprocess,tempfile,os,collections,sys
OUT='/home/user/whetzy/scripts/content_qa/piloto_lecciones/out'
FUENTE='/home/user/whetzy/corpus/cpython-docs/raw/Doc/tutorial'
def norm(t): return re.findall(r"[a-záéíóúñü0-9_]+", t.lower())
def ejecuta(codigo, esperado):
    with tempfile.TemporaryDirectory() as d:
        try:
            r=subprocess.run(['python3','-I','-c',codigo],cwd=d,capture_output=True,text=True,timeout=5)
            sal=r.stdout.strip(); ok=r.returncode==0
        except subprocess.TimeoutExpired:
            return False,'TIMEOUT'
    return (ok and sal==esperado.strip()), (r.stderr[-120:] if not ok else sal[:120])
res={}
for i in range(1,11):
    lid=f'pl{i:02d}'
    L=json.load(open(f'{OUT}/{lid}.json'))
    ok,info=ejecuta(L.get('codigo',''), L.get('salida_esperada',''))
    campos=[k for k in L if k.endswith(('_es','_en')) and isinstance(L[k],str)]
    texto=' '.join(L[k] for k in campos)
    fuente_txt=' '.join(open(os.path.join(FUENTE,f)).read() for f in [ (json.load(open(f'{OUT}/{lid}.json')).get('fuentes') or [{}])[0].get('ruta','') ] if f) if False else ''
    # fuente: el fichero asignado en el workflow (mismo orden que el script)
    fich={'pl01':'introduction.rst','pl02':'controlflow.rst','pl03':'datastructures.rst','pl04':'modules.rst','pl05':'inputoutput.rst','pl06':'errors.rst','pl07':'classes.rst','pl08':'stdlib.rst','pl09':'stdlib2.rst','pl10':'floatingpoint.rst'}[lid]
    src=norm(open(os.path.join(FUENTE,fich),encoding='utf-8',errors='ignore').read())
    les=norm(texto)
    S=set(); best=0
    srcs=' '.join(src)
    # máxima racha de palabras consecutivas de la lección que aparece en la fuente
    n=len(les); maxrun=0
    for a in range(n):
        for b in range(a+maxrun+1, min(n,a+200)+1):
            frag=' '.join(les[a:b])
            if (' '+frag+' ') in (' '+srcs+' '): maxrun=b-a
            else: break
    rev=collections.Counter()
    graves={}
    for r in ['revisor-1','revisor-2','revisor-3']:
        V=json.load(open(f'{OUT}/{lid}.revision-{r}.json'))
        for d in V.get('defectos',[]):
            if d['severidad'] in ('blocker','major'):
                graves.setdefault(d['nota'][:60],set()).add(r)
    confirmados=[k for k,v in graves.items() if len(v)>=2]
    res[lid]=dict(codigo_ok=ok, codigo=info if not ok else 'OK', copia_max_palabras=maxrun,
                  graves_totales=len(graves), graves_confirmados=len(confirmados), ejemplo_confirmado=confirmados[:2])
    print(lid, res[lid]['codigo_ok'], 'copia', maxrun, 'graves', len(graves), 'confirm', len(confirmados))
apto=[k for k,v in res.items() if v['codigo_ok'] and v['graves_confirmados']==0 and v['copia_max_palabras']<=8]
print('APTAS (código ok, 0 graves confirmados, copia<=8):', len(apto), apto)
json.dump(res,open('/tmp/piloto_medir/resultado.json','w'),ensure_ascii=False,indent=1)
