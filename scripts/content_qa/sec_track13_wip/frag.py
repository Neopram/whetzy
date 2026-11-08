# ruff: noqa
import json,re,hashlib
S="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/sec"
nist=json.load(open(S+"/nist.json"))["catalog"]
NU="https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final"
FAM={"sk130601":["ac"],"sk130602":["ia"],"sk130603":["au"],"sk130604":["cm"],"sk130701":["cp"],"sk130702":["mp","pe"],"sk130703":["si"],"sk130704":["sr"],"sk130801":["ca"],"sk130802":["at","ps"]}
def prose(parts,params):
    out=[]
    for p in parts or []:
        t=p.get("prose","")
        t=re.sub(r"\{\{ insert: param, ([^ }]+) \}\}",lambda m:"["+(params.get(m.group(1)) or "organization-defined value")+"]",t)
        if t: out.append(t)
        out+=prose(p.get("parts"),params)
    return out
def ctl_frag(c,fam):
    params={}
    for pr in c.get("params",[]):
        lab=pr.get("label") or ("; ".join(pr.get("select",{}).get("choice",[])) if pr.get("select") else "")
        params[pr["id"]]="organization-defined: "+lab if lab and not pr.get("select") else lab or ""
    st=[p for p in c.get("parts",[]) if p["name"]=="statement"]; gd=[p for p in c.get("parts",[]) if p["name"]=="guidance"]
    s=" ".join(prose(st,params)); g=" ".join(prose(gd,params))
    text=f"{c['title']}. Control statement: {s}".strip()+(f" Discussion: {g}" if g else "")
    return dict(id="ns"+hashlib.md5(c["id"].encode()).hexdigest()[:8],url=NU,heading=f"{c['id'].upper()} {c['title']}",text=re.sub(r"\s+"," ",text))
fr={}
for g in nist["groups"]:
    fam=g["id"]
    def walk(cs):
        for c in cs:
            yield c
            yield from walk(c.get("controls",[]))
    fr[fam]=[ctl_frag(c,fam) for c in walk(g.get("controls",[]))]
pk={}
for sk,fams in FAM.items():
    pk[sk]=[f for fam in fams for f in fr.get(fam,[]) if 40<=len(f["text"].split())<=900]
# ATT&CK
at=json.load(open(S+"/attack.json"))["objects"]
byid={o["id"]:o for o in at}
def ext(o): 
    return next((r for r in o.get("external_references",[]) if r.get("source_name") in("mitre-attack",)),{})
clean=lambda t: re.sub(r"\s+"," ",re.sub(r"\(Citation: [^)]*\)","",re.sub(r"<code>|</code>","",t or ""))).strip()
def atk(o,kind):
    e=ext(o); return dict(id="at"+hashlib.md5(e.get("external_id","").encode()).hexdigest()[:8],url=e.get("url","https://attack.mitre.org"),heading=f"{e.get('external_id','')} {o['name']}",text=clean(o.get("description")) )
tactics=[atk(o,"t") for o in at if o["type"]=="x-mitre-tactic"]
TECH={"T1566","T1078","T1059","T1190","T1486","T1003","T1021","T1055","T1070","T1041","T1110","T1027","T1053","T1547","T1562","T1105"}
techs=[]
for o in at:
    if o["type"]=="attack-pattern" and not o.get("revoked") and not o.get("x_mitre_deprecated") and ext(o).get("external_id") in TECH:
        f=atk(o,"te"); ph=", ".join(p["phase_name"] for p in o.get("kill_chain_phases",[])); f["text"]=f"{o['name']} (tactics: {ph}). {f['text']}"; techs.append(f)
mit=[]
MI={"M1032","M1049","M1051","M1026","M1030","M1018","M1017","M1053","M1047","M1037","M1031","M1038"}
for o in at:
    if o["type"]=="course-of-action" and ext(o).get("external_id") in MI and not o.get("revoked"):
        f=atk(o,"m"); mit.append(f)
ds=[]
for o in at:
    if o["type"] in("x-mitre-data-component",) and not o.get("revoked") and not o.get("x_mitre_deprecated"):
        e=ext(o); ds.append(dict(id="at"+hashlib.md5(o["id"].encode()).hexdigest()[:8],url="https://attack.mitre.org/datasources/",heading=o["name"],text=clean(o.get("description"))))
pk["sk130803"]=[f for f in tactics+techs if 25<=len(f["text"].split())<=900]
pk["sk130804"]=[f for f in mit+ds[:40] if 25<=len(f["text"].split())<=900]
for sk,v in pk.items():
    json.dump(v,open(f"{S}/pkg_{sk}.json","w"),ensure_ascii=False)
    with open(f"{S}/pkg_{sk}.md","w") as fh:
        for p in v: fh.write(f"[{p['id']}] {p['url']} — {p['heading']}\n{p['text']}\n\n")
    print(sk,len(v),sum(len(p['text'].split()) for p in v),"palabras")
