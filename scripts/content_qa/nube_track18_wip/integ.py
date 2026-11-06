# ruff: noqa  (trabajo en curso del carril 4; no es código del producto)
"""Integra el resultado del Workflow: comprobación a máquina + escritura a content/.
Uso: python3 -I integ.py RESULTS.json TRACKDIR SOURCE_NAME [--write]
RESULTS.json = lista de {skill, fixed:{questions,lesson,term,discarded}}.
"""
import json, re, sys, collections
from pathlib import Path

W = Path(__file__).resolve().parent
REPO = Path('/home/user/whetzy')
res = json.load(open(sys.argv[1]))
write = '--write' in sys.argv
srcname = {'sk18': ('Docker/Kubernetes Documentation',)}[ 'sk18'][0] if False else None

def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[`*_>#\[\]]', '', s)).strip().lower()

def words(s):
    return re.findall(r"\w+", s.lower())

def longest_run(text, corpus_words):
    tw = words(text)
    cw = ' '.join(corpus_words)
    best = 0
    for i in range(len(tw)):
        n = best + 1
        while i + n <= len(tw) and ' '.join(tw[i:i + n]) in cw:
            best = n; n += 1
    return best

FILLER = re.compile(r"\b(by default|per the specification|automatically|según la especificación|por defecto|de forma automática)\s*\.?$", re.I)
report = []
out = {}
for r in res:
    sk = r['skill']
    f = r.get('fixed')
    if not f:
        report.append((sk, 'SIN RESULTADO')); continue
    pkg = {p['id']: p for p in json.load(open(W / f'pkg_{sk}.json'))}
    good = []
    for q in f['questions']:
        p = []
        fr = pkg.get(q['frag_id'])
        if not fr: p.append('frag_id inexistente')
        elif norm(q['quote']) not in norm(fr['text']): p.append('quote no literal')
        for lang in ('es', 'en'):
            o = q[f'options_{lang}']
            if len(o) != 4 or len(set(x.strip().lower() for x in o)) != 4: p.append(f'opciones {lang} != 4 distintas'); continue
            c = o[q['correct_index']]
            if len(c) == max(len(x) for x in o): p.append(f'correcta la más larga {lang}')
            if len(c) == min(len(x) for x in o): p.append(f'correcta la más corta {lang}')
            if any(FILLER.search(x) for x in o): p.append(f'coletilla {lang}')
        if not 0 <= q['correct_index'] <= 3: p.append('correct_index')
        if q['question_es'].strip() == q['question_en'].strip(): p.append('ES==EN')
        if fr:
            corpus = words(fr['text'])
            run = max(longest_run(q['question_en'], corpus), max(longest_run(o, corpus) for o in q['options_en']))
            if run > 8: p.append(f'copia {run} palabras')
        good.append((q, p))
    les = f['lesson']; lp = []
    for lang in ('es', 'en'):
        n = len(les[f'body_{lang}'].split())
        if not 150 <= n <= 300: lp.append(f'lección {lang} {n} palabras')
    report.append((sk, f"{len(f['questions'])} tras corrector, {sum(1 for _, p in good if not p)} limpias; lección {lp or 'ok'}"))
    for q, p in good:
        if p: report.append((sk, f"  n={q['n']}: {p}"))
    out[sk] = dict(questions=[q for q, p in good if not p], dirty=[(q, p) for q, p in good if p], lesson=les, term=f['term'], pkg=pkg, lp=lp)
for line in report: print(*line)
json.dump({k: dict(v, pkg=None) for k, v in out.items()}, open(W / 'integ_preview.json', 'w'), ensure_ascii=False, default=list)

# ---------------- escritura ----------------
if write:
    import shutil
    META = json.load(open(W / 'meta_track.json'))   # {track, qdir, srcname, modules:{mod:{name_es,name_en,order}}, skills:{sk:{name_es,name_en,order}}, glos_prefix}
    OUT = W / 'out'; shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
    tr = json.load(open(REPO / 'content/curriculum/tracks.json'))
    track = next(t for t in tr['tracks'] if t['id'] == META['track'])
    gl = json.load(open(REPO / f"content/glossary/{META['track']}.json"))
    nterm = len(gl['terms'])
    allsk = sorted(out)
    for mod, mm in META['modules'].items():
        if not any(m['id'] == mod for m in track['modules']):
            track['modules'].append(dict(id=mod, name_es=mm['name_es'], name_en=mm['name_en'], order=mm['order'], skills=[]))
    pos_count = collections.Counter()
    for sk in allsk:
        o = out[sk]; mod = 'mod' + sk[2:6]
        m = next(m for m in track['modules'] if m['id'] == mod)
        if not any(s['id'] == sk for s in m['skills']):
            sm = META['skills'][sk]
            m['skills'].append(dict(id=sk, name_es=sm['name_es'], name_en=sm['name_en'], order=sm['order']))
        qs = o['questions']
        if len(qs) < 10: print('FALTAN', sk, len(qs)); continue
        # escoger 10 equilibrando posiciones
        chosen = []; cnt = collections.Counter()
        for q in sorted(qs, key=lambda q: q['n']):
            if cnt[q['correct_index']] < 3: chosen.append(q); cnt[q['correct_index']] += 1
            if len(chosen) == 10: break
        for q in qs:
            if len(chosen) < 10 and q not in chosen: chosen.append(q)
        chosen.sort(key=lambda q: q['n'])
        recs = []
        for i, q in enumerate(chosen, 1):
            fr = o['pkg'][q['frag_id']] if o['pkg'] else None
            recs.append(dict(id=f"q{sk[2:]}{i:03d}", type='multiple_choice', skill_id=sk,
                question_es=q['question_es'], question_en=q['question_en'], options_es=q['options_es'], options_en=q['options_en'],
                correct_index=q['correct_index'], explanation_es=q['explanation_es'], explanation_en=q['explanation_en'],
                source=f"{META['srcname'][q['frag_id'][:2]]} ({fr['url']})"))
            pos_count[q['correct_index']] += 1
        qfile = OUT / 'questions' / f'{mod}.json'; qfile.parent.mkdir(exist_ok=True)
        cur = json.load(open(qfile))['questions'] if qfile.exists() else (json.load(open(REPO / META['qdir'] / f'{mod}.json'))['questions'] if (REPO / META['qdir'] / f'{mod}.json').exists() else [])
        cur = [c for c in cur if c['skill_id'] != sk] + recs
        json.dump({'questions': cur}, open(qfile, 'w'), indent=2, ensure_ascii=False); open(qfile, 'a').write('\n')
        les = o['lesson']; urls = []
        for fid in les['frag_ids']:
            u = o['pkg'][fid]['url'] if fid in o['pkg'] else None
            if u and u not in urls: urls.append(u)
        lrec = dict(id='les' + sk[2:], skill_id=sk, title_es=les['title_es'], title_en=les['title_en'], duration_minutes=les['duration_minutes'],
                    difficulty=les['difficulty'], resources=urls, body_es=les['body_es'], body_en=les['body_en'], source=urls[0])
        (OUT / 'lessons').mkdir(exist_ok=True)
        json.dump(lrec, open(OUT / 'lessons' / f'les{sk[2:]}.json', 'w'), indent=2, ensure_ascii=False); open(OUT / 'lessons' / f'les{sk[2:]}.json', 'a').write('\n')
        t = o['term']; nterm += 1
        gl['terms'].append(dict(id=f"{META['glos_prefix']}{nterm:03d}", term_es=t['term_es'], term_en=t['term_en'], definition_es=t['definition_es'], definition_en=t['definition_en'], category=t['category']))
    json.dump(tr, open(OUT / 'tracks.json', 'w'), indent=2, ensure_ascii=False); open(OUT / 'tracks.json', 'a').write('\n')
    json.dump(gl, open(OUT / 'glossary.json', 'w'), indent=2, ensure_ascii=False); open(OUT / 'glossary.json', 'a').write('\n')
    print('posiciones', dict(pos_count))
