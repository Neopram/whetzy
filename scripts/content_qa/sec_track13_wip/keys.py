# ruff: noqa
import json,glob,collections
qs=[]
for f in sorted(glob.glob("/home/user/whetzy/content/questions/track13_cybersecurity/mod130[678].json")):
    qs+=json.load(open(f))["questions"]
qs.sort(key=lambda q:q["id"]); c=[q["correct_index"] for q in qs]; n=len(c)
print("n",n,"posiciones",dict(sorted(collections.Counter(c).items())))
print("coincidencia c[i]==c[i-k]:",{k:round(sum(c[i]==c[i-k] for i in range(k,n))/(n-k),2) for k in range(1,13)})
bysk=collections.defaultdict(list)
for q in qs: bysk[q["skill_id"]].append(q["correct_index"])
seqs=collections.Counter(tuple(v) for v in bysk.values()); print("secuencias repetidas entre skills:",[ (s,m) for s,m in seqs.items() if m>1])
