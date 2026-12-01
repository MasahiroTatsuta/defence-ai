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
order = ['q1_6', 'e1_6']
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
# 補助（診断のみ）：掲載明細を相手の行動間隔（1秒／3秒、2026-12-01の診断の分類）で分けた勝敗と、終わった時刻（秒）
import sys
sys.path.insert(0, str(HERE.parent / '2026-12-01_public-opponent-diagnostic'))
from public_opponents import seconds_per_step
aux = {}
for name in order:
    rows = json.load(open(HERE / 'recovered' / f'{name}.txt'))[1:]
    sp = {k: dict(W=0, L=0, D=0, win_s=[], loss_s=[]) for k in ('1s', '3s', 'unknown')}
    for r in rows:
        u = seconds_per_step(r['detail']); k = {1: '1s', 3: '3s'}.get(u, 'unknown')
        sp[k]['WLD'[('Win', 'Lose', 'Draw').index(r['result'])]] += 1
        if u and r['result'] in ('Win', 'Lose'):sp[k]['win_s' if r['result'] == 'Win' else 'loss_s'].append(r['detail']['step_count'] * u)
    for v in sp.values():v['win_s'].sort();v['loss_s'].sort()
    aux[name] = sp
    print(name, {k: (f"{v['W']}-{v['L']}-{v['D']}", v['win_s'], v['loss_s']) for k, v in sp.items()})
(HERE / 'summary_by_opponent_interval.json').write_text(json.dumps(aux, indent=1) + '\n')
# 補助（診断のみ）：E1投稿後の掲載明細 *_1〜*_6 の累計を相手の行動間隔で分ける（重複は除く）
cum = {}
for arm in ('e1', 'q1'):
    seen_rows = set(); sp = {k: dict(W=0, L=0, D=0) for k in ('1s', '3s', 'unknown')}
    for p in sorted(glob.glob(str(HERE.parent / '*public-compare-e1-patch*' / 'recovered' / f'{arm}_*.txt'))):
        for r in json.load(open(p))[1:]:
            key = json.dumps(r, sort_keys=True)
            if key in seen_rows: continue
            seen_rows.add(key); u = seconds_per_step(r['detail'])
            sp[{1: '1s', 3: '3s'}.get(u, 'unknown')]['WLD'[('Win', 'Lose', 'Draw').index(r['result'])]] += 1
    cum[arm] = dict(rows=len(seen_rows), **sp)
    print('cumulative', arm, cum[arm])
(HERE / 'summary_cumulative_by_opponent_interval.json').write_text(json.dumps(cum, indent=1) + '\n')
