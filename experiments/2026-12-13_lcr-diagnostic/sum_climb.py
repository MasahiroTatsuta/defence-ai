import json, statistics as st, collections
rows = [json.loads(l) for l in open('climb.jsonl')]
def q(xs):
    xs = sorted(x for x in xs if x is not None)
    return [xs[int(len(xs)*f)] for f in (.25, .5, .75)] if xs else None
died = [r for r in rows if r['striker_dead'] is not None and r['hg_trigger'] is not None]
early = [r for r in died if r['striker_dead'] <= r['hg_trigger'] + 150]
print('LCR hunter matches', len(rows), 'striker died', len(died), 'died within 150s of trigger', len(early))
# 死ぬ30秒前〜死の間の、高く速い航跡の距離・前方か・接近速度
dd = []; ah = []; cl = []; alts = []; nohf = 0
for r in early:
    w = [s for s in r['seq'] if r['striker_dead'] - 30 <= s[0] <= r['striker_dead']]
    ds = [s for s in w if s[2] is not None]
    if not ds: nohf += 1; continue
    m = min(ds, key=lambda s: s[2]); dd.append(m[2]); cl.append(m[3]); ah.append(m[4]); alts.append(w[-1][1])
print('  early deaths: min hf dist in last 30s q', q(dd), 'closing q', q(cl), 'ahead(cos) q', q(ah), 'alt at death q', q(alts), 'no hf seen', nohf)
# 生き残って10kmに達した突破役：上昇中（引き金〜10km到達）の高く速い航跡の最短距離
surv = [r for r in rows if r['hg_trigger'] is not None and (r['striker_dead'] is None or r['striker_dead'] > r['hg_trigger'] + 150)]
md = []; never = 0
for r in surv:
    reach = next((s[0] for s in r['seq'] if s[0] >= r['hg_trigger'] and s[1] >= 10000), None)
    w = [s for s in r['seq'] if r['hg_trigger'] <= s[0] <= (reach or r['hg_trigger'] + 200) and s[2] is not None]
    if w: md.append(min(s[2] for s in w))
    else: never += 1
print('  survivors (>150s after trigger):', len(surv), 'min hf dist during climb q', q(md), 'no hf during climb', never)
# 引き金の時点で、高く速い航跡の距離と前方か
tr = collections.defaultdict(list)
for r in rows:
    if r['hg_trigger'] is None: continue
    s = next((s for s in r['seq'] if s[0] >= r['hg_trigger']), None)
    if s: tr['early_death' if r in early else 'other'].append(s)
for k, v in tr.items():
    print(f'  at trigger [{k}] n={len(v)}: hf dist q', q([s[2] for s in v]), 'ahead q', q([s[4] for s in v]), 'alt q', q([s[1] for s in v]))
# hf が後ろ（ahead<0）に回る、または 60km より遠い時刻（引き金からの秒）
for k, grp in (('early_death', early), ('survivor', surv)):
    dt = []
    for r in grp:
        t0 = r['hg_trigger']
        x = next((s[0] - t0 for s in r['seq'] if s[0] >= t0 and (s[2] is None or s[4] is None or s[4] < 0 or s[2] > 60000)), None)
        dt.append(x)
    print(f'  [{k}] seconds from trigger until hf behind/far: q', q(dt), 'never', sum(x is None for x in dt))
