import json,glob,re,hashlib,collections,sys
S="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/mla"
TR="/home/user/whetzy/content/questions/track43_aws_mla"
items=json.load(open(S+"/out_patched.json"))
tr=json.load(open("/home/user/whetzy/content/curriculum/tracks.json")); tr=tr if isinstance(tr,list) else tr.get("tracks",tr); tr=list(tr.values()) if isinstance(tr,dict) else tr
mod={s["id"]:m["id"] for t in tr for m in t.get("modules",[]) for s in m["skills"]}
src={}
for f in glob.glob(TR+"/*.json"):
    d=json.load(open(f))
    for q in (d if isinstance(d,list) else d['questions']):
        for u in re.findall(r"\((https://docs\.aws[^)]+)\)",q.get('source','')): src[u]=q['source']
files={}; nxt=collections.Counter()
def load(path):
    try: d=json.load(open(path))
    except FileNotFoundError: d={"questions":[]}
    return d
for sk in sorted({i['sk'] for i in items}):
    path=f"{TR}/reservadas_{mod[sk]}.json"; files.setdefault(path,load(path))
    for x in files[path]['questions']:
        if x['skill_id']==sk: nxt[sk]=max(nxt[sk],int(re.search(r"_r(\d+)$",x['id']).group(1)))
added=0
for it in sorted(items,key=lambda i:(i['sk'],i.get('src',''),i['fin']['slot'])):
    sk=it['sk']; q=it['fin']; nxt[sk]+=1; qid=f"q{sk[2:]}_r{nxt[sk]:03d}"
    url=q['source_url']
    if url not in src:
        import subprocess,html
        h=subprocess.run(["curl","-sS","-m","40","-L",url],capture_output=True,text=True).stdout
        m=re.search(r"<title>(.*?)</title>",h,re.S)
        if not m: sys.exit(f"sin titulo para {url}")
        title=html.unescape(m.group(1)).strip(); title=re.sub(r"\s*[-–|]\s*(Amazon|AWS)[^-–|]*$","",title).strip()
        src[url]=f"AWS — {title} ({url})"; print("titulo nuevo:",src[url])
    oe,oen,ci=list(q['options_es']),list(q['options_en']),q['correct_index']
    t=int(hashlib.sha256(qid.encode()).hexdigest()[:8],16)%4
    if t!=ci:
        for L in (oe,oen): L[ci],L[t]=L[t],L[ci]
        ci=t
    path=f"{TR}/reservadas_{mod[sk]}.json"
    files[path]['questions'].append({"id":qid,"skill_id":sk,"type":"multiple_choice","pool":"simulacro","question_es":q['question_es'],"question_en":q['question_en'],"options_es":oe,"options_en":oen,"correct_index":ci,"explanation_es":q['explanation_es'],"explanation_en":q['explanation_en'],"source":src[url]})
    added+=1
for p,d in files.items():
    d['questions']=sorted(d['questions'],key=lambda x:hashlib.sha256(x['id'].encode()).hexdigest())
    open(p,"w",encoding="utf-8").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("añadidas",added,"ficheros",len(files),"posiciones",collections.Counter(q['correct_index'] for d in files.values() for q in d['questions']))
