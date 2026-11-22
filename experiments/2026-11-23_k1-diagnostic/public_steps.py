"""公開明細（11/12以降の公開パッチ原票、v1.2.0期）の試合の長さと勝敗・生存数。重複は原票の内容で除く。判定に使わない。"""
import json, glob, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
seen = set(); rows = []
for f in sorted(glob.glob(str(ROOT / '2026-11-1[2-9]*public*/recovered/**/*.txt'), recursive=True) + glob.glob(str(ROOT / '2026-11-2*public*/recovered/**/*.txt'), recursive=True)):
    try: data = json.load(open(f))
    except Exception: continue
    if not isinstance(data, list): continue
    for x in data[1:]:
        if not isinstance(x, dict) or 'detail' not in x: continue
        d = x['detail']
        if not isinstance(d.get('numAlives'), dict) or x['own'] not in d['numAlives']: continue
        k = json.dumps(x, sort_keys=True)
        if k in seen: continue
        seen.add(k); rows.append(x)
b = lambda s: 'lt300' if s < 300 else ('300to650' if s < 650 else 'ge650')
tab = collections.defaultdict(collections.Counter); alive = collections.defaultdict(collections.Counter)
for x in rows:
    d = x['detail']; own = x['own']; opp = 'Blue' if own == 'Red' else 'Red'
    tab[b(d['step_count'])][x['result']] += 1
    alive[(b(d['step_count']), x['result'])][f"own{int(d['numAlives'][own])}_opp{int(d['numAlives'][opp])}"] += 1
out = dict(matches=len(rows), by_length={k: dict(v) for k, v in sorted(tab.items())}, alive={f'{k[0]}_{k[1]}': dict(sorted(v.items())) for k, v in sorted(alive.items())})
(Path(__file__).parent / 'public_steps.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(out['by_length']), out['matches'])
