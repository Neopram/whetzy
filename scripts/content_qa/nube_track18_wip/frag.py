# ruff: noqa  (trabajo en curso del carril 4; no es código del producto)
import json,re,sys,hashlib
from pathlib import Path
C=Path('/home/user/whetzy/corpus')
def url(name,f):
    if name=='docker-docs':
        p=re.sub(r'^content/manuals/','',f); p=re.sub(r'(_index|index)\.md$','',p); p=re.sub(r'\.md$','/',p)
        return 'https://docs.docker.com/'+p
    p=re.sub(r'^content/en/docs/','',f); p=re.sub(r'(_index|index)\.md$','',p); p=re.sub(r'\.md$','/',p)
    return 'https://kubernetes.io/docs/'+p
def frags(name):
    man=json.load(open(C/name/'clean'/'manifest.json'))
    out=[]
    for e in man:
        t=(C/name/'clean'/(e.get('clean') or e['sha256'][:16]+'.txt'))
        if not t.exists():
            cands=list((C/name/'clean').glob(e['sha256'][:16]+'*'))
            if not cands: continue
            t=cands[0]
        txt=t.read_text(errors='replace')
        txt=re.sub(r'\A---.*?\n---\n','',txt,flags=re.S)
        parts=re.split(r'(?m)^(#{2,3} .*)$',txt)
        title=re.search(r'(?m)^title:\s*(.+)$',t.read_text(errors='replace'))
        head='(intro)'; buf=parts[0]
        secs=[(head,parts[0])]
        for i in range(1,len(parts),2): secs.append((parts[i].strip('# ').strip(),parts[i+1]))
        for h,b in secs:
            w=len(b.split())
            if 40<=w<=600:
                out.append(dict(id=name[:2]+hashlib.md5((e['file']+h).encode()).hexdigest()[:8],repo=name,file=e['file'],url=url(name,e['file']),heading=h,text=b.strip()))
    return out
if __name__=='__main__':
    allf=[]
    for n in sys.argv[1:]: allf+=frags(n)
    json.dump(allf,open('frags_'+'_'.join(sys.argv[1:])+'.json','w'),ensure_ascii=False)
    print(len(allf))
