"""公開パッチ原票（recovered/*.txt）の集計。過去の公開パッチ原票との明細重複も数える。"""
import glob, hashlib, json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
earlier = {}
for p in sorted(glob.glob(str(HERE.parent / '*public*' / 'recovered' / '*.txt'))):
    if Path(p).parent.parent == HERE: continue
    for d in json.load(open(p))[1:]:
        earlier.setdefault(json.dumps(d, sort_keys=True), p)
out = {}; seen = set(earlier)
order = ['w1_3', 's1a_3', 'w1_4', 's1a_4', 'w1_5', 's1a_5']
for name in order:
    p = HERE / 'recovered' / f'{name}.txt'; raw = p.read_bytes(); j = json.loads(raw)
    head, rows = j[0], j[1:]
    S = [r['detail']['scores'][r['own']] for r in rows]
    keys = [json.dumps(r, sort_keys=True) for r in rows]
    dup = sum(k in seen for k in keys); seen.update(keys)
    c = lambda res, own=None: sum(r['result'] == res and (own is None or r['own'] == own) for r in rows)
    out[p.name] = dict(sha=hashlib.sha256(raw).hexdigest(), saved=os.stat(p).st_mtime, score=head['score'], record=head['record'],
                       listed=len(rows), listed_w=c('Win'), listed_l=c('Lose'), listed_d=c('Draw'), meanS=sum(S) / len(S),
                       err=sum(bool(r['detail']['error']) for r in rows), dup_with_earlier=dup,
                       red_w=c('Win', 'Red'), red_n=sum(r['own'] == 'Red' for r in rows), blue_w=c('Win', 'Blue'), blue_n=sum(r['own'] == 'Blue' for r in rows))
(HERE / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')
for k, v in out.items():
    r = v['record']; print(k, round(v['score'], 2), f"{r['win']}-{r['loss']}-{r['draw']}", f"listed {v['listed_w']}W{v['listed_l']}L{v['listed_d']}D", round(v['meanS'], 3), 'err', v['err'], 'dup', v['dup_with_earlier'])
print('earlier originals', len(set(earlier.values())))
