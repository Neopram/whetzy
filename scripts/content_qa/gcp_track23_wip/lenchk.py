# ruff: noqa  (trabajo del carril 1; no es código del producto)
import json,glob
bad=[]
for f in sorted(glob.glob("/home/user/whetzy/content/questions/track23_gcp/mod230[678].json")):
    for q in json.load(open(f))["questions"]:
        for l in("es","en"):
            o=q[f"options_{l}"]; ci=q["correct_index"]; L=[len(x) for x in o]; c=L[ci]; oth=[x for j,x in enumerate(L) if j!=ci]
            if c>max(oth): bad.append((q["id"],l,"MÁS LARGA",L,ci))
            if c<min(oth): bad.append((q["id"],l,"MÁS CORTA",L,ci))
        if len(q["options_es"])!=4 or len(q["options_en"])!=4: bad.append((q["id"],"4 opciones"))
print(len(bad)); [print(b) for b in bad]
