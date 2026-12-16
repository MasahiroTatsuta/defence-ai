"""公開の相手の種類別（1秒／3秒ごと）の通算（掲載明細、重複を除く、診断のみ）。12/01の分類関数をそのまま使う。出力 cumulative_by_interval.json。"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '2026-12-01_public-opponent-diagnostic'))
from public_opponents import load_rows, seconds_per_step
rows = load_rows(); by = defaultdict(Counter); unknown = 0
for g, p, r in rows.values():
    u = seconds_per_step(r['detail'])
    if u is None: unknown += 1; continue
    by[(g, u)][r['result']] += 1
out = dict(matches=len(rows), unknown=unknown, by={f'{g}|{u}s': dict(c) for (g, u), c in sorted(by.items())})
(HERE / 'cumulative_by_interval.json').write_text(json.dumps(out, indent=1) + '\n')
print(len(rows), 'unknown', unknown)
for g in ['r0', 's1a', 'w1', 'w2', 'q1', 'l2', 'e1', 's3', 'g2h', 'lc', 'lcr', 'spr', 'lcd']:
    s = []
    for u in (1, 3):
        c = by[(g, u)]; n = c['Win'] + c['Lose'] + c['Draw']
        s.append(f"{c['Win']}-{c['Lose']}-{c['Draw']} ({c['Win']/n:.3f})" if n else '-')
    print(g, *s)
