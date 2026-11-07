# ruff: noqa  (trabajo del carril 1; no es código del producto)
import json,glob,os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
G="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/gcp"
tr=json.load(open("/home/user/whetzy/content/curriculum/tracks.json")); tr=tr['tracks'] if isinstance(tr,dict) else tr
cert={t['id'] for t in tr if t.get('is_certification')}
folder2id={}
bank=[]
for f in sorted(glob.glob("/home/user/whetzy/content/questions/*/*.json")):
    tid=f.split("/")[-2].split("_")[0]
    d=json.load(open(f))
    for q in (d if isinstance(d,list) else d['questions']):
        if q.get('question_en') and q.get('options_en') and q.get('correct_index') is not None:
            bank.append((q['id'],tid,q['question_en'],q['options_en'][q['correct_index']],tid in cert or 'reservadas' in f))
print(len(bank),"preguntas; cert:",sum(1 for b in bank if b[4]))
with open(G+"/bank.tsv","w") as f:
    for i,t,q,c,ce in bank: f.write(f"{i}\t{t}{'*CERT' if ce else ''}\t{q.strip()}\t=> {c.strip()}\n")
V=TfidfVectorizer(stop_words='english',ngram_range=(1,2),sublinear_tf=True); M=V.fit_transform([b[2]+" "+b[3] for b in bank])
names=json.load(open(G+"/names.json"))
for sk,n in names.items():
    pk=json.load(open(f"{G}/pkg_{sk}.json")); q=n['name_en']+" "+" ".join(p['text'] for p in pk)[:6000]
    sim=cosine_similarity(V.transform([q]),M)[0]; top=sim.argsort()[::-1][:60]
    json.dump([{"id":bank[j][0],"track":bank[j][1]+("*CERT" if bank[j][4] else ""),"question":bank[j][2],"correct":bank[j][3],"sim":round(float(sim[j]),2)} for j in top],open(f"{G}/prohib_{sk}.json","w"),ensure_ascii=False)
    print(sk,round(float(sim[top[0]]),2),bank[top[0]][1])
