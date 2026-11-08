# ruff: noqa  (trabajo del carril 1; no es código del producto)
import json,re,html,subprocess,hashlib,os,sys
G="/tmp/claude-0/-home-user-whetzy/d25f3e4a-26ce-5a95-bcdd-3c2780c2aabe/scratchpad/gcp"
SK={
 "sk230601":["https://cloud.google.com/resource-manager/docs/cloud-platform-resource-hierarchy","https://cloud.google.com/resource-manager/docs/organization-policy/overview","https://cloud.google.com/resource-manager/docs/creating-managing-projects"],
 "sk230602":["https://cloud.google.com/billing/docs/how-to/budgets","https://cloud.google.com/billing/docs/how-to/manage-billing-account","https://cloud.google.com/billing/docs/how-to/export-data-bigquery"],
 "sk230603":["https://cloud.google.com/monitoring/docs/monitoring-overview","https://cloud.google.com/monitoring/alerts","https://cloud.google.com/monitoring/uptime-checks"],
 "sk230604":["https://cloud.google.com/logging/docs/overview","https://cloud.google.com/logging/docs/routing/overview","https://cloud.google.com/logging/docs/buckets"],
 "sk230701":["https://cloud.google.com/run/docs/overview/what-is-cloud-run","https://cloud.google.com/run/docs/deploying","https://cloud.google.com/run/docs/about-concurrency"],
 "sk230702":["https://cloud.google.com/spanner/docs/overview","https://cloud.google.com/spanner/docs/instances","https://cloud.google.com/spanner/docs/schema-and-data-model"],
 "sk230703":["https://cloud.google.com/compute/docs/instance-groups","https://cloud.google.com/compute/docs/instance-templates","https://cloud.google.com/compute/docs/autoscaler"],
 "sk230704":["https://cloud.google.com/compute/docs/disks","https://cloud.google.com/compute/docs/disks/snapshots","https://cloud.google.com/compute/docs/images"],
 "sk230801":["https://cloud.google.com/firewall/docs/firewalls","https://cloud.google.com/firewall/docs/firewall-policies-overview"],
 "sk230802":["https://cloud.google.com/network-connectivity/docs/vpn/concepts/overview","https://cloud.google.com/vpc/docs/vpc-peering","https://cloud.google.com/vpc/docs/shared-vpc"],
 "sk230803":["https://cloud.google.com/docs/terraform/terraform-overview","https://cloud.google.com/config-connector/docs/overview","https://cloud.google.com/infrastructure-manager/docs/overview","https://cloud.google.com/docs/terraform/terraform-overview#terraform-on-google-cloud","https://cloud.google.com/config-connector/docs/concepts/resources","https://cloud.google.com/docs/terraform/resource-management/store-state","https://cloud.google.com/docs/terraform/best-practices/general-style-structure"],
 "sk230804":["https://cloud.google.com/artifact-registry/docs/overview","https://cloud.google.com/artifact-registry/docs/repositories","https://cloud.google.com/artifact-registry/docs/access-control"],
}
os.makedirs(G+"/pages",exist_ok=True)
def page(u):
    fn=G+"/pages/"+hashlib.md5(u.encode()).hexdigest()+".html"
    if not os.path.exists(fn):
        r=subprocess.run(["curl","-sS","-m","60","-L","-o",fn,"-w","%{http_code}",u],capture_output=True,text=True)
        if r.stdout.strip()!="200": print("HTTP",r.stdout,u); os.path.exists(fn) and os.remove(fn); return None
    return open(fn,errors="ignore").read()
def frags(u):
    h=page(u)
    if h is None: return []
    m=re.search(r"<article[^>]*>(.*?)</article>",h,re.S) or re.search(r"<main[^>]*>(.*?)</main>",h,re.S)
    h=m.group(1) if m else h
    h=re.sub(r"<(script|style|nav|svg|button|devsite-[a-z-]+)[^>]*>.*?</\1>","",h,flags=re.S)
    h=re.sub(r"<h([23])[^>]*>(.*?)</h\1>",lambda m:"\n\n@@H "+re.sub(r"<[^>]+>","",m.group(2))+"\n",h,flags=re.S)
    h=re.sub(r"</(p|li|tr|div|dt|dd|pre|table)>","\n",h)
    t=html.unescape(re.sub(r"<[^>]+>","",h))
    parts=re.split(r"\n@@H ",t)
    out=[]
    for i,p in enumerate(parts):
        head,_,body=(p.partition("\n") if i else ("(intro)",None,p))
        body="\n".join(re.sub(r"[ \t]+"," ",l).strip() for l in body.splitlines() if l.strip())
        head=re.sub(r"\s+"," ",head).strip()
        w=len(body.split())
        if 40<=w<=600 and "Send feedback" not in head: out.append(dict(id="gc"+hashlib.md5((u+head).encode()).hexdigest()[:8],url=u,heading=head,text=body))
    return out
tot=0
for sk,us in SK.items():
    pk=[]
    for u in us: pk+=frags(u)
    json.dump(pk,open(f"{G}/pkg_{sk}.json","w"),ensure_ascii=False)
    with open(f"{G}/pkg_{sk}.md","w") as f:
        for p in pk: f.write(f"[{p['id']}] {p['url']} — {p['heading']}\n{p['text']}\n\n")
    print(sk,len(pk),sum(len(p['text'].split()) for p in pk),"palabras")
json.dump(SK,open(G+"/urls.json","w"),indent=1)
