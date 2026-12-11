"""LC の突破役の動き（速攻型・BMR・B26・A25、Gブロック）。新しい対戦0。試合ごとに：最初の突破役の行で、モード別の時間、速さ・高度の中央値、
相手護衛の航跡までの距離（見えている行）の 240/300/360/420 秒の値、突破役が見える相手護衛の航跡を初めて見た時刻、最初の突破役が落ちた時刻。"""
import glob, json, lzma, math, sys, statistics as st, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-09_lc-confirmation/helpers'))
from s1_reference import is_escort_track
ld = lambda x: eval(x) if isinstance(x, str) else x
out = open(sys.argv[1], 'w')
for D in (ROOT/'2026-12-09_lc-confirmation', ROOT/'2026-12-11_lch-exploration'):
    for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_*_LC_normal'))):
        m = Path(m); p = m.name.split('_'); opp = p[5]
        vr = json.load(open(m/'0/validation_results.json')); sc = vr['details']['0']['scores'][vr['own']]
        rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
        first = None; modes = collections.Counter(); spd = []; alt = []; dd = {}; seen = None; last_t = 0; tmax = 0
        for r in rows:
            i = r['input']; t = float(i['t']); tmax = max(tmax, t)
            st_ = r['decision'].get('strikers') or []
            if first is None and st_: first = st_[0]
            if i['own'] != first: continue
            last_t = t
            fr = ld(i['friends']); me = next(f for f in fr if f['name'] == first)
            modes[r['decision']['mode']] += 1
            if 120 <= t <= 420: spd.append(math.hypot(*me['v'])); alt.append(-me['p'][2])
            en = ld(i['enemies']) or []
            ds = [math.dist(me['p'], q) for q, v in en if is_escort_track(q, v)]
            if ds:
                if seen is None: seen = t
                for T in (240, 300, 360, 420):
                    if T - 3 < t <= T: dd[T] = round(min(ds))
        out.write(json.dumps(dict(opp=opp, res='W' if sc > .5 else ('L' if sc < .5 else 'D'), t_end=tmax + 3, first=first, died=last_t if last_t + 3 < tmax + 3 - 1e-6 else None,
                                  modes=dict(modes), spd=st.median(spd) if spd else None, alt=st.median(alt) if alt else None, dd=dd, seen=seen)) + '\n')
out.close()
