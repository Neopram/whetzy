# ruff: noqa  (trabajo del carril 1; no es código del producto)
"""Integra los resultados de los Workflows de track23 (comprobación a máquina + escritura en content/).
Uso: python -I integ_gcp.py RESULTS.json [RESULTS2.json ...] [--write]
Cada RESULTS = lista de {skill, fixed:{questions,lesson,term,discarded}} (la salida del Workflow)."""
import json,re,sys,collections
from pathlib import Path
G=Path("/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/gcp"); REPO=Path("/home/user/whetzy")
files=[a for a in sys.argv[1:] if not a.startswith("--")]; write="--write" in sys.argv
res=[]
for f in files:
    d=json.load(open(f)); d=d.get("result",d) if isinstance(d,dict) else d
    res+=d
names=json.load(open(G/"names.json"))
MODS={"mod2306":("Gestión de recursos y operaciones","Resource Management and Operations",6),
      "mod2307":("Cómputo, almacenamiento y datos avanzados","Advanced Compute, Storage and Data",7),
      "mod2308":("Redes avanzadas y automatización","Advanced Networking and Automation",8)}
norm=lambda s: re.sub(r"\s+"," ",re.sub(r"[`*_>#\[\]]","",s)).strip().lower()
words=lambda s: re.findall(r"\w+",s.lower())
def longest_run(text,cw):
    tw=words(text); best=0
    for i in range(len(tw)):
        n=best+1
        while i+n<=len(tw) and " ".join(tw[i:i+n]) in cw: best=n; n+=1
    return best
FILLER=re.compile(r"\b(by default|per the specification|automatically|según la especificación|por defecto|de forma automática)\s*\.?$",re.I)
out={}; report=[]
for r in res:
    sk=r["skill"]; f=r.get("fixed")
    if not f: report.append((sk,"SIN RESULTADO")); continue
    pkg={p["id"]:p for p in json.load(open(G/f"pkg_{sk}.json"))}
    allw=" ".join(words(" ".join(p["text"] for p in pkg.values())))
    good=[]
    for q in f["questions"]:
        p=[]; fr=pkg.get(q["frag_id"])
        if not fr: p.append("frag_id inexistente")
        elif norm(q["quote"]) not in norm(fr["text"]): p.append("quote no literal")
        for lang in("es","en"):
            o=q[f"options_{lang}"]
            if len(o)!=4 or len({x.strip().lower() for x in o})!=4: p.append(f"opciones {lang} != 4 distintas"); continue
            c=o[q["correct_index"]]; L=[len(x) for x in o]
            if L[q["correct_index"]]>=max(x for j,x in enumerate(L) if j!=q["correct_index"]) and L.count(max(L))==1 and len(c)==max(L): p.append(f"correcta la más larga {lang}")
            if len(c)==min(L) and L.count(min(L))==1: p.append(f"correcta la más corta {lang}")
            if any(FILLER.search(x) for x in o): p.append(f"coletilla {lang}")
            if any(len(x.split())<2 for x in o): p.append(f"opción de una palabra {lang}")
        if not 0<=q["correct_index"]<=3: p.append("correct_index")
        if q["question_es"].strip()==q["question_en"].strip(): p.append("ES==EN")
        run=max(longest_run(q["question_en"],allw),max(longest_run(o,allw) for o in q["options_en"]),longest_run(q["explanation_en"],allw))
        if run>8: p.append(f"copia {run} palabras")
        good.append((q,p))
    les=f["lesson"]; lp=[]
    for lang in("es","en"):
        n=len(les[f"body_{lang}"].split())
        if not 150<=n<=300: lp.append(f"lección {lang} {n} palabras")
    if not les.get("example_code","").strip() or not les.get("example_output","").strip(): lp.append("sin ejemplo")
    clean=[q for q,p in good if not p]
    report.append((sk,f"{len(f['questions'])} tras corrector, {len(clean)} limpias; lección {lp or 'ok'}"))
    for q,p in good:
        if p: report.append((sk,f"  n={q['n']}: {p}"))
    out[sk]=dict(clean=clean,lesson=les,term=f["term"],pkg=pkg)
for line in report: print(*line)
if not write: sys.exit(0)
tr=json.load(open(REPO/"content/curriculum/tracks.json")); track=next(t for t in tr["tracks"] if t["id"]=="track23")
gl=json.load(open(REPO/"content/glossary/track23.json"))
src="Google Cloud Documentation"
for sk in sorted(out):
    o=out[sk]; mod="mod"+sk[2:6]; qs=o["clean"]
    if len(qs)<10: print("FALTAN",sk,len(qs)); continue
    chosen=[]; cnt=collections.Counter()
    for q in sorted(qs,key=lambda q:q["n"]):
        if cnt[q["correct_index"]]<3 and len(chosen)<10: chosen.append(q); cnt[q["correct_index"]]+=1
    for q in sorted(qs,key=lambda q:q["n"]):
        if len(chosen)<10 and q not in chosen: chosen.append(q)
    chosen.sort(key=lambda q:q["n"])
    if not any(m["id"]==mod for m in track["modules"]):
        a,b,order=MODS[mod]; track["modules"].append(dict(id=mod,name_es=a,name_en=b,order=order,skills=[]))
    m=next(m for m in track["modules"] if m["id"]==mod)
    if not any(s["id"]==sk for s in m["skills"]):
        m["skills"].append(dict(id=sk,name_es=names[sk]["name_es"],name_en=names[sk]["name_en"],order=len(m["skills"])+1,difficulty=o["lesson"].get("difficulty","intermediate")))
    qpath=REPO/"content/questions/track23_gcp"/f"{mod}.json"
    cur=json.load(open(qpath))["questions"] if qpath.exists() else []
    cur=[c for c in cur if c["skill_id"]!=sk]
    for i,q in enumerate(chosen,1):
        fr=o["pkg"][q["frag_id"]]
        cur.append(dict(id=f"q{sk[2:]}{i:03d}",type="multiple_choice",skill_id=sk,question_es=q["question_es"],question_en=q["question_en"],options_es=q["options_es"],options_en=q["options_en"],correct_index=q["correct_index"],explanation_es=q["explanation_es"],explanation_en=q["explanation_en"],source=f"{src} ({fr['url']})"))
    qpath.write_text(json.dumps({"questions":cur},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    les=o["lesson"]; u0=next((o["pkg"][i]["url"] for i in les["frag_ids"] if i in o["pkg"]),None) or next(iter(o["pkg"].values()))["url"]
    lrec=dict(id=f"lesson{sk[2:]}",skill_id=sk,language="shell",executable=False,title_es=les["title_es"],title_en=les["title_en"],body_es=les["body_es"],body_en=les["body_en"],example_code=les["example_code"],example_output=les["example_output"],source=f"Google Cloud — {les['title_en']} ({u0})",description_es=les["description_es"],description_en=les["description_en"],duration_minutes=les["duration_minutes"])
    (REPO/"content/lessons/track23"/f"lesson{sk[2:]}.json").write_text(json.dumps(lrec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    t=o["term"]; gl["terms"].append(dict(term_es=t["term_es"],term_en=t["term_en"],definition_es=t["definition_es"],definition_en=t["definition_en"]))
(REPO/"content/curriculum/tracks.json").write_text(json.dumps(tr,ensure_ascii=False,indent=2),encoding="utf-8")
(REPO/"content/glossary/track23.json").write_text(json.dumps(gl,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("escrito")
