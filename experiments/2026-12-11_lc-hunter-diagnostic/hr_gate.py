"""HR（速攻型を見たら突破役を高く・遠くから）の引き金と当たる行の見込み（LC の実記録 700試合、新しい対戦0）。
各機体（Agent）の HG の引き金（hg_reference.step、adapter と同じく機体ごとの状態）を行ごとに進め、
HR が働く行＝HG が働いていて trigger_time ≤ 240秒。突破役（decision['strikers']）で S1 が介入している行（STRIKE・SEARCH）を、HR(a)（高度保持）が当たる行の見込みとして数える
（軌跡は変わらないと仮定）。試合ごとに：突破役の行で HR が働き始めた時刻、そのときの突破役の高度、HR(a) の見込みの行数。"""
import glob, json, lzma, sys, statistics as st, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-09_lc-confirmation/helpers')); sys.path.insert(0, str(ROOT/'2026-12-08_hg-source/helpers'))
from s1_reference import is_escort_track
import hg_reference as hg
DEADLINE = 240.0
ld = lambda x: eval(x) if isinstance(x, str) else x
rows_out = []
for D in (ROOT/'2026-12-09_lc-confirmation', ROOT/'2026-12-11_lch-exploration'):
    for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_*_LC_normal'))):
        m = Path(m); opp = m.name.split('_')[5]
        vr = json.load(open(m/'0/validation_results.json')); sc = vr['details']['0']['scores'][vr['own']]
        states = {}; start = None; start_alt = None; hold = 0; any_agent = None
        for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt'):
            r = json.loads(l); i = r['input']; t = float(i['t']); own = i['own']
            en = [(tuple(a), tuple(b)) for a, b in (ld(i['enemies']) or [])]
            s, rec = hg.step(states.get(own, hg.initial()), t, en, is_escort_track); states[own] = s
            on = rec['active'] and rec['trigger_time'] is not None and rec['trigger_time'] <= DEADLINE
            if on and any_agent is None: any_agent = rec['trigger_time']
            d = r['decision']; strikers = d.get('strikers') or []
            if on and own in strikers and d.get('mode') in ('STRIKE', 'SEARCH'):
                me = next(f for f in ld(i['friends']) if f['name'] == own)
                if start is None: start = t; start_alt = -me['p'][2]
                hold += 1
        rows_out.append(dict(opp=opp, res='W' if sc > .5 else 'L', start=start, start_alt=start_alt, hold=hold, any_agent=any_agent))
json.dump(rows_out, open('hr_gate.json', 'w'))
q = lambda xs: [round(v) for v in st.quantiles(xs, n=4)] if len(xs) >= 4 else sorted(round(x) for x in xs)
for o in ('HS3', 'HK2', 'BMR', 'B26', 'A25'):
    v = [r for r in rows_out if r['opp'] == o]; on = [r for r in v if r['start'] is not None]
    print(f"{o}: n {len(v)}  any agent gated {sum(r['any_agent'] is not None for r in v)/len(v):.2f}  striker rows gated {len(on)/len(v):.2f}  "
          f"start {q([r['start'] for r in on])}  striker alt at start {q([r['start_alt'] for r in on])}  HR(a) rows/gated match mean {st.mean([r['hold'] for r in on]) if on else 0:.1f}")
