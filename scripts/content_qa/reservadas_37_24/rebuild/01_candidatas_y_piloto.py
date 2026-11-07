import json,glob,re,subprocess,html,hashlib,os,collections,sys
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
R="/home/user/whetzy/scripts/content_qa/reservadas_37_24/"; S="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/mla"
TRACK="track43_aws_mla"; PFX="sk43"; NP=int(sys.argv[1]) if len(sys.argv)>1 else 10
norm=lambda s: re.sub(r"\W+"," ",s.lower()).strip()
bank=[]; prac=[]
for f in glob.glob(f"/home/user/whetzy/content/questions/{TRACK}/*.json"):
    d=json.load(open(f)); qs=d if isinstance(d,list) else d['questions']
    (bank if 'reservadas' in f else prac).extend(qs)
bt={norm(q['question_en']) for q in bank}
rows=[]
for g in("G1","G2","G3"): rows+=[r for r in json.load(open(R+f"wip/{g}.json"))["result"] if r['sk'].startswith(PFX)]
cand=[]
for r in rows:
    co=r['corrected']; fin=co['question'] if co and not co.get('discard') else r['q']
    if norm(fin['question_en']) in bt or norm(r['q']['question_en']) in bt: continue
    df=(r['review'] or {}).get('defects',[]); sev={d['severity'] for d in df}
    st='desc' if co and co.get('discard') else 'corr' if co else ('limpia' if not df else 'grave' if sev-{'minor'} else 'menor')
    cand.append({**{k:r[k] for k in('sk','q','review','corrected')},"status":st})
print("wip",len(rows),"banco",len(bank),"candidatas",len(cand),collections.Counter(c['status'] for c in cand))
json.dump(cand,open(S+"/cand_all.json","w"),ensure_ascii=False)
# piloto: solo menores, repartido por skill (round-robin)
menor=[c for c in cand if c['status']=='menor']
byk=collections.defaultdict(list)
for c in menor: byk[c['sk']].append(c)
pil=[]; ks=sorted(byk)
while len(pil)<NP and any(byk.values()):
    for k in ks:
        if byk[k] and len(pil)<NP: pil.append(byk[k].pop(0))
json.dump(pil,open(S+"/cand.json","w"),ensure_ascii=False)
print("piloto",len(pil),collections.Counter(c['sk'] for c in pil))
urls=collections.defaultdict(set)
for q in prac:
    for u in re.findall(r"https://docs\.aws\.amazon\.com/[^\s)\"]+",q.get('source','')): urls[q['skill_id']].add(u.rstrip('.,;'))
json.dump({k:sorted(v) for k,v in urls.items()},open(S+"/urls.json","w"),indent=1)
os.makedirs(S+"/pages",exist_ok=True)
def page(u):
    fn=S+"/pages/"+hashlib.md5(u.encode()).hexdigest()+".txt"
    if os.path.exists(fn): return open(fn).read()
    h=subprocess.run(["curl","-sS","-m","40","-L",u.split('#')[0]],capture_output=True,text=True).stdout
    m=re.search(r"<main[^>]*>(.*?)</main>",h,re.S); h=m.group(1) if m else h
    h=re.sub(r"<(script|style|nav|svg)[^>]*>.*?</\1>","",h,flags=re.S); h=re.sub(r"</(p|li|h\d|tr|div|dt|dd)>","\n",h)
    t="\n".join(l.strip() for l in html.unescape(re.sub(r"<[^>]+>","",h)).splitlines() if len(l.strip())>40)
    open(fn,"w").write(t); return t
allq=[]
for t in("track08_aws_clf_c02","track08_aws_cloud_practitioner","track09_pcep_python","track10_aws_saa_c03","track11_aws_aif_c01","track40_isc2_cc","track41_pcap","track42_security_plus","track43_aws_mla","track44_azure_fundamentals","track45_azure_ai","track46_azure_data"):
    for f in glob.glob(f"/home/user/whetzy/content/questions/{t}/*.json"):
        d=json.load(open(f))
        for q in (d if isinstance(d,list) else d.get('questions',[])):
            if q.get('question_en') and q.get('options_en'): allq.append(q)
txt=lambda q: q['question_en']+" "+" ".join(q['options_en'])+" "+q.get('explanation_en','')
V=TfidfVectorizer(stop_words='english',ngram_range=(1,2),sublinear_tf=True); M=V.fit_transform([txt(q) for q in allq])
thin=[]
for i,r in enumerate(pil):
    co=r['corrected']; q=co['question'] if co and not co.get('discard') else r['q']
    v=V.transform([q['question_en']+" "+" ".join(q['options_en'])+" "+q['explanation_en']]); sim=cosine_similarity(v,M)[0]; top=sim.argsort()[::-1][:8]
    nb=[{"id":allq[j]['id'],"sim":round(float(sim[j]),2),"question_en":allq[j]['question_en'],"correct_en":allq[j]['options_en'][allq[j]['correct_index']]} for j in top]
    same=[{"id":x['id'],"question_en":x['question_en']} for x in allq if x.get('skill_id')==r['sk']]
    pages=[{"url":u,"text":page(u)[:9000]} for u in urls.get(r['sk'],[])]
    if sum(len(p['text']) for p in pages)<1500: thin.append((i,r['sk']))
    json.dump({"i":i,"sk":r['sk'],"status":r['status'],"slot":q['slot'],"fragment_id":q['fragment_id'],"correct_index":q['correct_index'],"question":q,"review_defects":(r['review'] or {}).get('defects',[]),"pages":pages,"neighbors":nb,"same_skill_questions":same},open(f"{S}/pack{i:02d}.json","w"),ensure_ascii=False)
    print(i,r['sk'],r['status'],len(pages),sum(len(p['text']) for p in pages),"maxsim",nb[0]['sim'],nb[0]['id'])
print("paginas finas:",thin)
