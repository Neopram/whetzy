# ruff: noqa
import re,json,hashlib
S="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/net"
CAP=9000
PLAN={
"sk170401":[("7042",None),("894",None)],
"sk170402":[("826",None)],
"sk170403":[("791",["3","2"]),("1191",["1","2","3","4"])],
"sk170404":[("792",None)],
"sk170501":[("4632",["1","2","3","5"])],
"sk170502":[("2328",["1","2","3","4"])],
"sk170503":[("4271",["1","3","5","9"])],
"sk170504":[("3022",None),("4787",["4"])],
"sk170601":[("8200",["3","4"]),("4291",["2"])],
"sk170602":[("4861",["3","4","5","7"]),("4862",["1","4","5"])],
"sk170603":[("2131",["1","2","3","4"])],
"sk170604":[("5952",None),("4291",["2"])],
"sk170701":[("1035",["2","3","4"])],
"sk170702":[("4033",None)],
"sk170703":[("9113",["3","4","5"])],
"sk170704":[("9114",["1","2","3","4"]),("9000",["1","2"])],
"sk170801":[("9293",["2","3"])],
"sk170802":[("5681",None)],
"sk170803":[("8446",["1","2","4","5"])],
"sk170804":[("4301",["1","2","3","4"])],
}
def clean(t):
    out=[]
    for ln in t.split("\n"):
        if re.match(r"^(RFC \d+\s+.*\d{4}\s*$)|(.*\[Page \d+\]\s*$)|(^\S.*Standards Track.*)|(^\S.*Proposed Standard.*\d{4}\s*$)",ln): continue
        if ln.startswith("\f"): continue
        out.append(ln)
    return "\n".join(out)
def sections(t):
    t=clean(t); sec=[]; cur=None
    for ln in t.split("\n"):
        m=re.match(r"^(\d+(?:\.\d+)*)\.?\s{1,4}([A-Z][^\n]{2,80})$",ln)
        if m and not ln.startswith(" "):
            cur=[m.group(1),m.group(2).strip(),[]]; sec.append(cur); continue
        if cur is None: cur=["0","Preamble",[]]; sec.append(cur)
        cur[2].append(ln)
    return [(a,b," ".join(" ".join(c).split())) for a,b,c in sec]
def chunks(text,n=380):
    w=text.split(); 
    for i in range(0,len(w),n): yield " ".join(w[i:i+n])
out={}
for sk,srcs in PLAN.items():
    frs=[]
    for num,wl in srcs:
        t=open(f"{S}/rfc/rfc{num}.txt",encoding="utf-8",errors="ignore").read()
        secs=sections(t)
        if len(secs)<=1:
            secs=[("1","Full text"," ".join(clean(t).split()))]; wl=None
        for a,b,x in secs:
            if len(x.split())<30: continue
            top=a.split(".")[0]
            if wl is not None and top not in wl: continue
            if a=="0": continue
            for k,c in enumerate(chunks(x)):
                if len(c.split())<30: continue
                frs.append(dict(id="rf"+hashlib.md5(f"{num}{a}{k}".encode()).hexdigest()[:8],url=f"https://www.rfc-editor.org/rfc/rfc{num}",heading=f"RFC {num} §{a} {b}",text=c))
    tot=sum(len(f["text"].split()) for f in frs)
    if tot>CAP:
        step=tot/CAP; keep=[]; acc=0.0
        for f in frs:
            acc+=1/step
            if acc>=1: keep.append(f); acc-=1
        frs=keep
    out[sk]=frs
    json.dump(frs,open(f"{S}/pkg_{sk}.json","w"),ensure_ascii=False)
    with open(f"{S}/pkg_{sk}.md","w") as fh:
        for p in frs: fh.write(f"[{p['id']}] {p['url']} — {p['heading']}\n{p['text']}\n\n")
    print(sk,len(frs),sum(len(f['text'].split()) for f in frs),"palabras")
