"""LC の実記録（G、700試合）の各行の合法の航跡から、速攻型の見分け方の候補を数える（新しい対戦0）。時刻ごとに、その時刻の全機の行の航跡の和集合（位置の近いものは1つ）を使う近似。
試合ごとに：高く速い航跡（護衛でない・≥10,500m・≥400m/s）を初めて見た時刻、低い航跡（護衛でない・<6,000m）が同時に k 個以上見えた最初の時刻（k=1,2,3）、
高く速い航跡が同時に見えた最大の数（時刻ごと、300秒まで）、HG の引き金（hg_reference.step を自機の行に順に当てる、行ごとの正確な規則）の時刻（全機で最も早いもの）。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-09_lc-confirmation/helpers')); sys.path.insert(0, str(ROOT/'2026-12-08_hg-source/helpers'))
from s1_reference import is_escort_track
import hg_reference as hg
ld = lambda x: eval(x) if isinstance(x, str) else x
out = open(sys.argv[1], 'w')
for D in (ROOT/'2026-12-09_lc-confirmation', ROOT/'2026-12-11_lch-exploration'):
    for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_*_LC_normal'))):
        m = Path(m); p = m.name.split('_'); opp = p[5]
        vr = json.load(open(m/'0/validation_results.json')); sc = vr['details']['0']['scores'][vr['own']]
        bytime = {}; states = {}; trig = None
        for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt'):
            r = json.loads(l); i = r['input']; t = float(i['t']); en = [(tuple(a), tuple(b)) for a, b in (ld(i['enemies']) or [])]
            s, rec = hg.step(states.get(i['own'], hg.initial()), t, en, is_escort_track); states[i['own']] = s
            if rec['active'] and (trig is None or rec['trigger_time'] < trig): trig = rec['trigger_time']
            u = bytime.setdefault(t, [])
            for a, b in en:
                if is_escort_track(a, b): continue
                if all(math.dist(a, q) > 2000 for q, _ in u): u.append((a, b))
        th = None; tl = {1: None, 2: None, 3: None}; maxhf = 0; nlow_at_th = None
        for t in sorted(bytime):
            u = bytime[t]
            hf = sum(1 for a, b in u if -a[2] >= 10500 and math.sqrt(sum(x*x for x in b)) >= 400); lo = sum(1 for a, b in u if -a[2] < 6000)
            if hf and th is None: th = t; nlow_at_th = lo
            if t <= 300: maxhf = max(maxhf, hf)
            for k in tl:
                if tl[k] is None and lo >= k: tl[k] = t
        out.write(json.dumps(dict(opp=opp, res='W' if sc > .5 else ('L' if sc < .5 else 'D'), th=th, tl1=tl[1], tl2=tl[2], tl3=tl[3], maxhf300=maxhf, nlow_at_th=nlow_at_th, hg=trig)) + '\n')
out.close()
