import json,glob,re,hashlib,os,sys,collections
S="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/mla"
OUT=sys.argv[1]; WRITE="--write" in sys.argv
res=json.load(open(OUT))
norm=lambda s: re.sub(r"\s+"," ",re.sub(r"[*_`#>¶]","",s or "")).strip().lower()
toks=lambda s: re.findall(r"[a-záéíóúñü0-9]+",(s or "").lower())
filler=re.compile(r"(in general|in this context|by default|typically|in practice|as a result|in most cases|en general|en este contexto|por defecto|en la práctica|como resultado|en la mayoría de los casos)\.?\s*$",re.I)
src_by_url={}
for f in glob.glob("/home/user/whetzy/content/questions/track43_aws_mla/*.json"):
    d=json.load(open(f))
    for q in (d if isinstance(d,list) else d['questions']):
        for u in re.findall(r"\((https://docs\.aws[^)]+)\)",q.get('source','')): src_by_url[u]=q['source']
urls=json.load(open(S+"/urls.json"))
import hashlib
def page(u): return open(S+"/pages/"+hashlib.md5(u.encode()).hexdigest()+".txt").read()
ok=[];bad=[]
for r in res:
    i=r.get('src','')+str(r['fin'].get('k',r['fin']['slot'])); q=r['fin']; sk=r['sk']
    pages={u:page(u) for u in urls[sk]}; allsrc=norm(" ".join(pages.values()))
    p=[]
    if not(len(q['options_es'])==len(q['options_en'])==4 and 0<=q['correct_index']<4): p.append("opciones")
    sents=[s for s in re.split(r"(?<=[.!?])\s+",norm(q['fragment'])) if len(s)>25]
    if not sents or any(s.rstrip(".") not in allsrc for s in sents): p.append("cita no literal")
    st=toks(" ".join(pages.values())); grams={" ".join(st[k:k+9]) for k in range(len(st)-8)}
    cp=lambda t:any(" ".join(toks(t)[k:k+9]) in grams for k in range(len(toks(t))-8))
    for k in("question_es","question_en","explanation_es","explanation_en"):
        if cp(q[k]): p.append("copia8 "+k)
    for l in("es","en"):
        if any(cp(o) for o in q[f'options_{l}']): p.append("copia8 opciones "+l)
        L=[len(o) for o in q[f'options_{l}']]; ci=q['correct_index']
        if L[ci]>max(x for j,x in enumerate(L) if j!=ci): p.append("correcta mas larga "+l)
        if L[ci]<min(x for j,x in enumerate(L) if j!=ci): p.append("correcta mas corta "+l)
        if any(filler.search(o) for j,o in enumerate(q[f'options_{l}']) if j!=ci): p.append("coletilla "+l)
        if any(len(o.split())<2 for o in q[f'options_{l}']): p.append("opcion de una palabra "+l)
    (bad if p else ok).append((i,sk,q,p))
print("ok",len(ok),"mal",len(bad))
for i,sk,q,p in bad: print(" ",i,sk,p)
print("posicion correcta",collections.Counter(q['correct_index'] for _,_,q,_ in ok))
if WRITE and not bad or (WRITE and "--partial" in sys.argv):
    # ids siguientes por skill y fichero por módulo
    tr=json.load(open("/home/user/whetzy/content/curriculum/tracks.json")); tr=tr if isinstance(tr,list) else tr.get("tracks",tr); tr=list(tr.values()) if isinstance(tr,dict) else tr
    mod={s["id"]:m["id"] for t in tr for m in t.get("modules",[]) for s in m["skills"]}
    for i,sk,q,p in sorted(ok,key=lambda x:(x[1],x[0])):
        path=f"/home/user/whetzy/content/questions/track43_aws_mla/reservadas_{mod[sk]}.json"
        d=json.load(open(path)); mx=max([int(re.search(r"_r(\d+)$",x['id']).group(1)) for x in d['questions'] if x['skill_id']==sk]+[0])
        url=q['source_url']; s=src_by_url.get(url)
        if not s: print("sin formato de source para",url); sys.exit(1)
        d['questions'].append({"id":f"q{sk[2:]}_r{mx+1:03d}","skill_id":sk,"type":"multiple_choice","pool":"simulacro","question_es":q['question_es'],"question_en":q['question_en'],"options_es":q['options_es'],"options_en":q['options_en'],"correct_index":q['correct_index'],"explanation_es":q['explanation_es'],"explanation_en":q['explanation_en'],"source":s})
        d['questions']=sorted(d['questions'],key=lambda x:hashlib.sha256(x['id'].encode()).hexdigest())
        open(path,"w",encoding="utf-8").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("escrito")
