# ruff: noqa
"""Integra los resultados de los Workflows de track17 (comprobación a máquina + escritura en content/).
Uso: python -I integ_sec.py RESULTS.json [...] [--write]"""
import json,re,sys,collections,subprocess,tempfile,os,hashlib
from pathlib import Path
G=Path("/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/net"); REPO=Path("/home/user/whetzy")
files=[a for a in sys.argv[1:] if not a.startswith("--")]; write="--write" in sys.argv
res=[]
for f in files:
    d=json.load(open(f)); res+=d.get("result",d) if isinstance(d,dict) else d
names=json.load(open(G/"names.json"))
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
            if q.get("is_fix"):
                if "BUG" in q["question_en"].upper() and "# BUG" in q["question_en"]: p.append("comentario BUG")
                fc=q.get("fixed_code","")
                rc2,so2,er2=run(fc) if fc else (1,"","sin fixed_code")
                if rc2!=0: p.append("fixed_code falla: "+er2[-80:])
                elif so2.strip()!=q["options_en"][q["correct_index"]].strip(): p.append(f"fixed_code imprime {so2[:40]!r} != correcta")
                if rc==0 and so.strip()==so2.strip(): p.append("el código roto ya imprime lo correcto")
        if q.get('is_fix') and not code: p.append('is_fix sin código')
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
SIDE=REPO/"backend/tests/content/exec_reference_solutions.json"; side=json.load(open(SIDE)); side_nl=SIDE.read_text().endswith("\n")
gp=REPO/"content/glossary/track17.json"; gl=json.load(open(gp))
def src(fr): return f"{fr['heading']} ({fr['url']})"
order=max(int(json.load(open(p))["order"]) for p in (REPO/"content/lessons/track17").glob("l17*.json"))
for sk in sorted(out):
    o=out[sk]; mod="mod"+sk[2:6]; qs=o["clean"]
    if len(qs)<10: print("FALTAN",sk,len(qs)); continue
    chosen=[]; cnt=collections.Counter()
    for q,c in sorted(qs,key=lambda x:(not x[0].get("is_fix"),not x[1],x[0]["n"])):
        if c: chosen.append((q,c))
    chosen=chosen[:4]
    for q,c in sorted(qs,key=lambda x:x[0]["n"]):
        if not c and len(chosen)<10 and cnt[q["correct_index"]]<3: chosen.append((q,c)); cnt[q["correct_index"]]+=1
    for q,c in sorted(qs,key=lambda x:x[0]["n"]):
        if len(chosen)<10 and (q,c) not in chosen: chosen.append((q,c))
    chosen=chosen[:10]; chosen.sort(key=lambda x:x[0]["n"])
    qpath=REPO/"content/questions/track17_redes"/f"{mod}.json"
    cur=json.load(open(qpath))["questions"] if qpath.exists() else []
    cur=[c for c in cur if c["skill_id"]!=sk]
    for i,(q,c) in enumerate(chosen,1):
        fr=o["pkg"][q["frag_id"]]; qid=f"q{sk[2:]}{i:03d}"
        base=dict(id=qid,skill_id=sk,question_es=q["question_es"],question_en=q["question_en"],explanation_es=q["explanation_es"],explanation_en=q["explanation_en"],source=src(fr))
        if q.get("is_fix"):
            ans=q["options_en"][q["correct_index"]].strip()
            rec=dict(id=qid,type="fix_bug",skill_id=sk,difficulty_tier="medium",question_es=q["question_es"],question_en=q["question_en"],options_es=None,options_en=None,correct_index=None,correct_answer_es=ans,correct_answer_en=ans,explanation_es=q["explanation_es"],explanation_en=q["explanation_en"],source=src(fr),expected_time_ms=30000)
            side[qid]={"fixed":q["fixed_code"]}
        else:
            rec=dict(id=qid,type="code_output" if c else "multiple_choice",skill_id=sk,question_es=q["question_es"],question_en=q["question_en"],options_es=q["options_es"],options_en=q["options_en"],correct_index=q["correct_index"],explanation_es=q["explanation_es"],explanation_en=q["explanation_en"],source=src(fr))
        cur.append(rec)
    qpath.write_text(json.dumps({"questions":cur},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    les=o["lesson"]; u0=next((o["pkg"][i] for i in les["frag_ids"] if i in o["pkg"]),next(iter(o["pkg"].values()))); order+=1
    lrec=dict(id=f"l{sk[2:]}",skill_id=sk,title_es=les["title_es"],title_en=les["title_en"],body_es=les["body_es"],body_en=les["body_en"],example_code=les["example_code"],source=src(u0),order=order,executable=True,example_output=les["example_output"],language="python",example_code_en=les["example_code"])
    (REPO/"content/lessons/track17"/f"l{sk[2:]}.json").write_text(json.dumps(lrec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    t=o["term"]; gl["terms"]=[x for x in gl["terms"] if x.get("skill_id")!=sk]; n=len(gl["terms"])+1
    gl["terms"].append(dict(id=f"gl17_{n:02d}",term_es=t["term_es"],term_en=t["term_en"],definition_es=t["definition_es"],definition_en=t["definition_en"],skill_id=sk,track_id="track17"))
gp.write_text(json.dumps(gl,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
SIDE.write_text(json.dumps(side,ensure_ascii=False,indent=2)+("\n" if side_nl else ""),encoding="utf-8")
print("escrito")
