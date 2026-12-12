"""shots.jsonl から、試合ごとの公式の命中数を、種類・距離・閾値ごとの発射数で回帰（係数は非負）し、種類ごとの命中の確率を推定する。bootstrap 200回のSE。判定には使わない。"""
import json, sys
import numpy as np
from scipy.optimize import nnls
R = [json.loads(l) for l in open('shots.jsonl')]
if len(sys.argv) > 1: R = [r for r in R if r['opp'] in sys.argv[1].split(',')]
def cat(s):
    k = s['kind']
    if k == 'none': return 'none'
    r = s['range'] / 1000
    if k == 'escort': return 'esc<40' if r < 40 else ('esc40-60' if r <= 60 else 'esc>60')
    if k == 'high':
        b = '<20' if r < 20 else ('20-30' if r < 30 else ('30-40' if r < 40 else '>40'))
        return 'high' + b + ('_t45' if s['thr'] >= 0.4 else '_t03')
    b = '<15' if r < 15 else ('15-25' if r < 25 else '>25')
    return 'low' + b + ('_t45' if s['thr'] >= 0.4 else '_t03')
cats = sorted({cat(s) for r in R for s in r['shots']})
X = np.array([[sum(cat(s) == c for s in r['shots']) for c in cats] for r in R], float); y = np.array([r['hits'] for r in R], float)
coef, _ = nnls(X, y); tot = X.sum(0)
rng = np.random.default_rng(0); B = []
for _ in range(200):
    idx = rng.integers(0, len(R), len(R)); c, _ = nnls(X[idx], y[idx]); B.append(c)
se = np.array(B).std(0)
for c, n, p, s in sorted(zip(cats, tot, coef, se), key=lambda x: -x[1]): print(f'{c:16s} n={int(n):5d}  p_hit={p:.3f} ± {s:.3f}')
print('matches', len(R), 'rows', int(tot.sum()), 'official launched', sum(r['launched'] for r in R), 'hits', int(y.sum()))
