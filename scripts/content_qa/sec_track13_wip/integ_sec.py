# ruff: noqa
"""Integra los resultados de los Workflows de track13 (comprobación a máquina + escritura en content/).
Uso: python -I integ_sec.py RESULTS.json [...] [--write]"""
import json,re,sys,collections,subprocess,tempfile,os,hashlib
from pathlib import Path
G=Path("/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/sec"); REPO=Path("/home/user/whetzy")
files=[a for a in sys.argv[1:] if not a.startswith("--")]; write="--write" in sys.argv
res=[]
for f in files:
    d=json.load(open(f)); res+=d.get("result",d) if isinstance(d,dict) else d
names=json.load(open(G/"names.json"))
MODS={"mod1306":("Controles de seguridad NIST","NIST Security Controls",6,"Control de acceso, autenticación, auditoría y gestión de la configuración según NIST SP 800-53.","Access control, authentication, audit and configuration management according to NIST SP 800-53."),
      "mod1307":("Continuidad, protección e integridad","Continuity, Protection and Integrity",7,"Planes de contingencia, protección de medios y física, integridad del sistema y cadena de suministro.","Contingency planning, media and physical protection, system integrity and supply chain."),
      "mod1308":("Evaluación, personas y ATT&CK","Assessment, People and ATT&CK",8,"Evaluación continua, concienciación y personal, y el marco MITRE ATT&CK.","Continuous assessment, awareness and personnel, and the MITRE ATT&CK framework.")}
norm=lambda s: re.sub(r"\s+"," ",re.sub(r"[`*_>#\[\]]","",s)).strip().lower()
words=lambda s: re.findall(r"\w+",s.lower())
def longest_run(text,cw):
    tw=words(text); best=0
    for i in range(len(tw)):
        n=best+1
        while i+n<=len(tw) and " ".join(tw[i:i+n]) in cw: best=n; n+=1
    return best
FILLER=re.compile(r"\b(by default|per the specification|automatically|según la especificación|por defecto|de forma automática)\s*\.?$",re.I)
FENCE=re.compile(r"```[a-zA-Z]*\n?([\s\S]*?)```")
def run(code):
    with tempfile.NamedTemporaryFile("w",suffix=".py",delete=False) as f: f.write(code); p=f.name
    try:
        r=subprocess.run([sys.executable,"-I",p],capture_output=True,text=True,timeout=8)
        return r.returncode,r.stdout.rstrip("\n"),r.stderr[-200:]
    except subprocess.TimeoutExpired: return 1,"","timeout"
    finally: os.unlink(p)
out={}; report=[]
for r in res:
    sk=r["skill"]; f=r.get("fixed")
    if not f: report.append((sk,"SIN RESULTADO")); continue
    pkg={p["id"]:p for p in json.load(open(G/f"pkg_{sk}.json"))}
    allw=" ".join(words(" ".join(p["text"] for p in pkg.values())))
    good=[]
    for q in f["questions"]:
        p=[]; fr=pkg.get(q["frag_id"]); code=q.get("is_code") or bool(FENCE.search(q["question_en"]))
        if not fr: p.append("frag_id inexistente")
        elif norm(q["quote"]) not in norm(fr["text"]): p.append("quote no literal")
        for lang in("es","en"):
            o=q[f"options_{lang}"]
            if len(o)!=4 or len({x.strip().lower() for x in o})!=4: p.append(f"opciones {lang} != 4 distintas"); continue
            c=o[q["correct_index"]]; L=[len(x) for x in o]
            if not code:
                if len(c)==max(L) and L.count(max(L))==1: p.append(f"correcta la más larga {lang}")
                if len(c)==min(L) and L.count(min(L))==1: p.append(f"correcta la más corta {lang}")
                if any(len(x.split())<2 for x in o): p.append(f"opción de una palabra {lang}")
            if any(FILLER.search(x) for x in o): p.append(f"coletilla {lang}")
        if not 0<=q["correct_index"]<=3: p.append("correct_index")
        if q["question_es"].strip()==q["question_en"].strip(): p.append("ES==EN")
        if code:
            m=FENCE.search(q["question_en"]); m2=FENCE.search(q["question_es"])
            if not m or not m2: p.append("is_code sin bloque en ES o EN")
            else:
                if m.group(1).strip()!=m2.group(1).strip(): p.append("código distinto en ES y EN")
                rc,so,er=run(m.group(1))
                if rc!=0: p.append("el código falla: "+er[-80:])
                elif so.strip()!=q["options_en"][q["correct_index"]].strip(): p.append(f"salida {so[:40]!r} != correcta")
                elif q["options_es"][q["correct_index"]].strip()!=so.strip(): p.append("correcta ES != salida")
                elif sum(1 for x in q["options_en"] if x.strip()==so.strip())!=1: p.append("la salida real está en más de una opción")
        qq=q["question_en"] if not code else FENCE.sub("",q["question_en"])
        run_=max(longest_run(qq,allw),max(longest_run(o,allw) for o in q["options_en"]) if not code else 0,longest_run(q["explanation_en"],allw))
        if run_>8: p.append(f"copia {run_} palabras")
        good.append((q,p,code))
    les=f["lesson"]; lp=[]
    for lang in("es","en"):
        n=len(les[f"body_{lang}"].split())
        if not 150<=n<=300: lp.append(f"lección {lang} {n} palabras")
    rc,so,er=run(les.get("example_code","print()"))
    if rc!=0: lp.append("example_code falla: "+er[-80:])
    elif so.strip()!=les.get("example_output","").strip(): lp.append("example_output corregido por ejecución"); les["example_output"]=so
    clean=[q for q,p,c in good if not p]
    report.append((sk,f"{len(f['questions'])} tras corrector, {len(clean)} limpias ({sum(1 for q,p,c in good if c and not p)} con código); lección {lp or 'ok'}"))
    for q,p,c in good:
        if p: report.append((sk,f"  n={q['n']}: {p}"))
    out[sk]=dict(clean=[(q,c) for q,p,c in good if not p],lesson=les,term=f["term"],pkg=pkg)
for line in report: print(*line)
if not write: sys.exit(0)
tr=json.load(open(REPO/"content/curriculum/tracks.json")); track=next(t for t in tr["tracks"] if t["id"]=="track13")
gl=json.load(open(REPO/"content/glossary/track13.json"))
def src(fr):
    if fr["id"].startswith("ns"): return f"NIST SP 800-53 Rev. 5 — {fr['heading']} ({fr['url']})"
    return f"MITRE ATT&CK® — {fr['heading']} ({fr['url']}) — © The MITRE Corporation, used under the ATT&CK Terms of Use"
order=max(int(json.load(open(p))["order"]) for p in (REPO/"content/lessons/track13").glob("l13*.json"))
for sk in sorted(out):
    o=out[sk]; mod="mod"+sk[2:6]; qs=o["clean"]
    if len(qs)<10: print("FALTAN",sk,len(qs)); continue
    chosen=[]; cnt=collections.Counter()
    for q,c in sorted(qs,key=lambda x:(not x[1],x[0]["n"])):   # primero las de código
        if c: chosen.append((q,c))
    for q,c in sorted(qs,key=lambda x:x[0]["n"]):
        if not c and len(chosen)<10 and cnt[q["correct_index"]]<3: chosen.append((q,c)); cnt[q["correct_index"]]+=1
    for q,c in sorted(qs,key=lambda x:x[0]["n"]):
        if len(chosen)<10 and (q,c) not in chosen: chosen.append((q,c))
    chosen=chosen[:10]; chosen.sort(key=lambda x:x[0]["n"])
    if not any(m["id"]==mod for m in track["modules"]):
        a,b,od,da,db=MODS[mod]; track["modules"].append(dict(id=mod,name_es=a,name_en=b,order=od,level=3,description_es=da,description_en=db,min_mastery_to_unlock=0.7,skills=[]))
    m=next(m for m in track["modules"] if m["id"]==mod)
    if not any(s["id"]==sk for s in m["skills"]): m["skills"].append(dict(id=sk,name_es=names[sk]["name_es"],name_en=names[sk]["name_en"]))
    qpath=REPO/"content/questions/track13_cybersecurity"/f"{mod}.json"
    cur=json.load(open(qpath))["questions"] if qpath.exists() else []
    cur=[c for c in cur if c["skill_id"]!=sk]
    for i,(q,c) in enumerate(chosen,1):
        fr=o["pkg"][q["frag_id"]]
        cur.append(dict(id=f"q{sk[2:]}{i:03d}",type="code_output" if c else "multiple_choice",skill_id=sk,question_es=q["question_es"],question_en=q["question_en"],options_es=q["options_es"],options_en=q["options_en"],correct_index=q["correct_index"],explanation_es=q["explanation_es"],explanation_en=q["explanation_en"],source=src(fr)))
    qpath.write_text(json.dumps({"questions":cur},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    les=o["lesson"]; u0=next((o["pkg"][i]["url"] for i in les["frag_ids"] if i in o["pkg"]),next(iter(o["pkg"].values()))["url"]); order+=1
    lrec=dict(id=f"l{sk[2:]}",skill_id=sk,title_es=les["title_es"],title_en=les["title_en"],language="python",body_es=les["body_es"],body_en=les["body_en"],example_code=les["example_code"],example_output=les["example_output"],source=u0,order=order)
    (REPO/"content/lessons/track13"/f"l{sk[2:]}.json").write_text(json.dumps(lrec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    t=o["term"]; n=len(gl)+1; fr=o["pkg"].get(t["frag_id"]) or next(iter(o["pkg"].values()))
    gl.append(dict(id=f"g13_{n:03d}",track_id="track13",label=re.sub(r"[^a-z0-9]+","_",t["term_en"].lower()).strip("_"),term_es=t["term_es"],term_en=t["term_en"],definition_es=t["definition_es"],definition_en=t["definition_en"],source=fr["url"]))
(REPO/"content/curriculum/tracks.json").write_text(json.dumps(tr,ensure_ascii=False,indent=2),encoding="utf-8")
(REPO/"content/glossary/track13.json").write_text("[\n"+",\n".join("  "+json.dumps(e,ensure_ascii=False) for e in gl)+"\n]\n",encoding="utf-8")
print("escrito")
