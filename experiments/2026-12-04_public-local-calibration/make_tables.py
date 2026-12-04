"""calibration.json・agreement.json から result.md の表（markdown）を作る。出力 tables.md。"""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
C = json.load(open(HERE / 'calibration.json'))
A = json.load(open(HERE / 'agreement.json'))
import agreement as AG   # noqa: E402  pooled() を使う

L = []
L.append('### 表1 公開（v1.2.0期、11/12以降）と手元の段の差（土台との差、探索＋追試を逆分散で合わせた値）')
L.append('')
L.append('| 案（土台） | 公開 record 勝-敗-分（組） | 組の勝率 | 最後の点（組数） | 明細 1秒相手 勝-敗-分（勝率±SE） | 明細 3秒相手 | 明細の平均得点±SE | 手元 M | 手元 G＝(B26+A25)/2 | 手元 H（対土台−.5） |')
L.append('|---|---|---:|---:|---|---|---:|---:|---:|---:|')
order = ['R0', 'S1a', 'P1', 'W1', 'D2', 'W2', 'Q1', 'L2', 'E1', 'S3']
base = {k: v['base'] for k, v in C['local'].items()}
for k in order:
    pub = C['public'][k]
    rec = pub['records'][-1] if k != 'R0' else None
    if k == 'R0':
        rr = pub['records']
        W = sum(r['W'] for r in rr[1:]); Lo = sum(r['L'] for r in rr[1:]); D = sum(r['D'] for r in rr[1:]); n = W + Lo + D
        rs = f"{W}-{Lo}-{D}（2投稿の計）"
        pr = f"{(W + .5 * D) / n:.3f}"
        last = '; '.join(f"{r['rating_last']:.0f}（{r['pairs']}）" for r in rr[1:])
    else:
        rs = f"{rec['W']}-{rec['L']}-{rec['D']}"
        pr = f"{rec['pair_rate']:.3f}±{rec['pair_rate_se']:.3f}"
        last = f"{rec['rating_last']:.0f}（{rec['pairs']}）"
    g = pub['games']
    f1 = f"{g['1s']['win']}-{g['1s']['lose']}-{g['1s']['draw']}（{g['1s']['win_rate']:.3f}±{(g['1s']['win_rate_se'] or 0):.3f}）"
    f3 = f"{g['3s']['win']}-{g['3s']['lose']}-{g['3s']['draw']}（{g['3s']['win_rate']:.3f}）"
    sc = f"{g['all']['score']:.3f}±{(g['all']['score_se'] or 0):.3f}"
    if k in C['local']:
        st = C['local'][k]['stages']
        def fm(key):
            p = AG.pooled(st, key)
            return '—' if p is None else f"{p[0]:+.3f}（t{p[0] / p[1]:+.1f}）"
        m, gg, hh = fm('M'), fm('G'), fm('H')
        nm = f"{k}（{base[k]}）"
    else:
        m = gg = hh = '—'; nm = k
    L.append(f"| {nm} | {rs} | {pr} | {last} | {f1} | {f3} | {sc} | {m} | {gg} | {hh} |")
L.append('')
L.append('### 表2 V1・V2（同じseed・両色、1腕24〜48戦）の腕ごとの平均得点（勝率）')
L.append('')
L.append('| 腕 | V1 BMF | V1 BMR | V1 BMA | V1 計 | V2 HS3 | V2 HK2 | V2 計 | 公開 1秒相手の勝率 |')
L.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for a in ['R0', 'S1a', 'Q1', 'E1', 'S3', 'L1', 'S3G']:
    v1 = C['screens']['V1']['levels']; v2 = C['screens']['V2']['levels']
    def cell(lv, key):
        x = lv.get(key)
        return '—' if not x else f"{x['score']:.3f}（{x['win']:.2f}）"
    pubr = C['public'].get(a, {}).get('games', {}).get('1s') if a in C['public'] else None
    pr = '—' if not pubr else f"{pubr['win_rate']:.3f}（n{pubr['n']}）"
    L.append(f"| {a} | {cell(v1, a + '|BMF')} | {cell(v1, a + '|BMR')} | {cell(v1, a + '|BMA')} | {cell(v1, a + '|ALL')} | {cell(v2, a + '|HS3')} | {cell(v2, a + '|HK2')} | {cell(v2, a + '|ALL')} | {pr} |")
L.append('')
L.append('### 表3 公開の同じ期間の差と、手元の各指標の差（後の案−基準。括弧はz・t）')
L.append('')
L.append('| 比較 | 公開 record（組） | 公開 組の勝率差 | 公開 明細の得点差 | 公開 1秒相手の勝率差 | 手元 G鎖 | 手元 H鎖 | 手元 M鎖 | V1計 | V1 BMR | V2計 |')
L.append('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
fmt = lambda v: '—' if v is None else (f"{v[0]:+.3f}（{v[0] / v[1]:+.1f}）" if v[1] else f"{v[0]:+.3f}")
zz = lambda d: '—' if d['diff'] is None or not d['se'] else f"{d['diff']:+.3f}（{d['diff'] / d['se']:+.1f}）"
for key in ['S1a−R0', 'P1−S1a', 'W1−S1a', 'D2−S1a', 'W2−S1a', 'Q1−S1a', 'L2−Q1', 'E1−Q1', 'S3−Q1']:
    v = A[key]; p = v['public']; lo = v['local']
    L.append(f"| {key} | {p['pairs']['A']} 対 {p['pairs']['B']} | {zz(p['pairs'])} | {zz(p['game_score'])} | {zz(p['one_second'])} | {fmt(lo['G'])} | {fmt(lo['H'])} | {fmt(lo['M'])} | {fmt(lo['V1_ALL'])} | {fmt(lo['V1_BMR'])} | {fmt(lo['V2_ALL'])} |")
L.append('')
(HERE / 'tables.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
