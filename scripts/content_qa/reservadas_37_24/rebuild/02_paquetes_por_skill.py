import json,glob,re,hashlib,os,collections,sys
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
S="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/mla"
norm=lambda s: re.sub(r"\W+"," ",s.lower()).strip()
allc=json.load(open(S+"/cand_all.json")); pil={c['q']['question_en'] for c in json.load(open(S+"/cand.json"))}
menor=[c for c in allc if c['status']=='menor' and c['q']['question_en'] not in pil]
byk=collections.defaultdict(list)
for c in menor: byk[c['sk']].append(c)
sks=sorted(byk)[:5] if len(sys.argv)<2 else sys.argv[1].split(',')
print({k:len(byk[k]) for k in sorted(byk)})
print("elegidas",sks,sum(len(byk[k]) for k in sks))
urls=json.load(open(S+"/urls.json"))
page=lambda u: open(S+"/pages/"+hashlib.md5(u.encode()).hexdigest()+".txt").read()
allq=[]
for t in("track08_aws_clf_c02","track08_aws_cloud_practitioner","track09_pcep_python","track10_aws_saa_c03","track11_aws_aif_c01","track40_isc2_cc","track41_pcap","track42_security_plus","track43_aws_mla","track44_azure_fundamentals","track45_azure_ai","track46_azure_data"):
    for f in glob.glob(f"/home/user/whetzy/content/questions/{t}/*.json"):
        d=json.load(open(f))
        for q in (d if isinstance(d,list) else d.get('questions',[])):
            if q.get('question_en') and q.get('options_en'): allq.append(q)
txt=lambda q: q['question_en']+" "+" ".join(q['options_en'])+" "+q.get('explanation_en','')
V=TfidfVectorizer(stop_words='english',ngram_range=(1,2),sublinear_tf=True); M=V.fit_transform([txt(q) for q in allq])
os.makedirs(S+"/g",exist_ok=True)
for sk in sks:
    from_pages=[]
    for u in urls.get(sk,[]):
        try: from_pages.append({"url":u,"text":page(u)[:9000]})
        except FileNotFoundError:
            import subprocess,html
            h=subprocess.run(["curl","-sS","-m","40","-L",u.split('#')[0]],capture_output=True,text=True).stdout
            m=re.search(r"<main[^>]*>(.*?)</main>",h,re.S); h=m.group(1) if m else h
            h=re.sub(r"<(script|style|nav|svg)[^>]*>.*?</\1>","",h,flags=re.S); h=re.sub(r"</(p|li|h\d|tr|div|dt|dd)>","\n",h)
            t="\n".join(l.strip() for l in html.unescape(re.sub(r"<[^>]+>","",h)).splitlines() if len(l.strip())>40)
            open(S+"/pages/"+hashlib.md5(u.encode()).hexdigest()+".txt","w").write(t); from_pages.append({"url":u,"text":t[:9000]})
    items=[]
    for k,r in enumerate(byk[sk]):
        co=r['corrected']; q=co['question'] if co and not co.get('discard') else r['q']
        v=V.transform([q['question_en']+" "+" ".join(q['options_en'])+" "+q['explanation_en']]); sim=cosine_similarity(v,M)[0]; top=sim.argsort()[::-1][:6]
        items.append({"k":k,"slot":q['slot'],"fragment_id":q['fragment_id'],"correct_index":q['correct_index'],"question":q,"review_defects":(r['review'] or {}).get('defects',[]),
          "neighbors":[{"id":allq[j]['id'],"sim":round(float(sim[j]),2),"question_en":allq[j]['question_en'],"correct_en":allq[j]['options_en'][allq[j]['correct_index']]} for j in top]})
    same=[{"id":x['id'],"question_en":x['question_en']} for x in allq if x.get('skill_id')==sk]
    json.dump({"sk":sk,"pages":from_pages,"same_skill_questions":same,"items":items},open(f"{S}/g/{sk}.json","w"),ensure_ascii=False)
    print(sk,len(items),sum(len(p['text']) for p in from_pages),"pags",len(from_pages))
json.dump(sks,open(S+"/g/skills.json","w"))
