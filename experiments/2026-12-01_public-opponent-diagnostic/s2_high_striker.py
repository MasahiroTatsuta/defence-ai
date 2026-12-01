"""S2探索720（2026-11-17、土台S1a、新しい対戦0）の合法記録 s1_legal の再集計：高く飛ぶ突破役は、相手護衛へどの距離なら当たるか・いつ着くか。
- 発射・狙い・当たりの近似は experiments/2026-11-28_escort-shot-diagnostic/escort_shots.py と同じ（残弾の減り、直前2フレームの applied target、
  当たり＝ほかの護衛への発射が無いまま150秒以内に勝ち、外れ＝発射後150秒以上続いた、ほかは不明）。
- 着く時刻：最初の突破役（t=0の前方順1位）が、相手護衛と識別できる航跡の3次元60/50/40/30km以内に初めて入った時刻とそのときの残弾。
- 発射の使い道：突破役（その時刻の strikers）の発射を、相手護衛（60km超／以内）と護衛でない航跡に分けて1試合あたりで数える。
出力 s2_high_striker.json。"""
import json, lzma, math, statistics, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/2026-11-27_l2-exploration/helpers'))
from s1_reference import is_escort_track
BANDS = [(0, 30), (30, 40), (40, 50), (50, 60), (60, 70), (70, 80), (80, 100), (100, 1000)]


def frames_of(m):
    fr = defaultdict(dict)
    for line in lzma.open(m / 's1_legal.jsonl.xz'):
        r = json.loads(line)
        if r['kind'] == 'deploy' and r.get('S1'):
            fr[round(float(r['input']['t']))][r['input']['own']] = r
    return fr


def one(m):
    card = json.loads((m / 'card.json').read_text()); chk = json.loads((m / 'check.json').read_text())
    fr = frames_of(m); ts = sorted(fr)
    team = next(iter(fr[ts[0]].values()))['team']; score = chk['scores'][team]; T = ts[-1]
    prev, hist, shots = {}, defaultdict(list), []
    striker0 = None; first = {k: None for k in (60, 50, 40, 30)}; ammo_at = {}
    for t in ts:
        rows = fr[t]; inp = next(iter(rows.values()))['input']
        st = set()
        for r in rows.values(): st |= set(r['decision'].get('strikers') or [])
        if striker0 is None and st: striker0 = sorted(st)[0] if len(st) == 1 else None
        for f in inp['friends']:
            if f['name'] == striker0:
                for p, v in inp['enemies']:
                    if is_escort_track(p, v):
                        rng = math.dist(p, f['p'])
                        for k in first:
                            if first[k] is None and rng <= k * 1000: first[k] = t; ammo_at[k] = f['ammo']
            n, a = f['name'], f['ammo']
            if n in prev and a < prev[n]:
                for tp, r, strk in reversed(hist[n][-2:]):
                    k = int(r['applied_action'].get('target', 0)); en = r['input']['enemies']
                    if 1 <= k <= len(en):
                        p, v = en[k - 1]; own = next(x for x in r['input']['friends'] if x['name'] == n)
                        shots.append(dict(t=t, striker=n in strk, escort=is_escort_track(p, v), range_km=math.dist(p, own['p']) / 1000, alt=-own['p'][2]))
                        break
            prev[n] = a
        for n, r in rows.items(): hist[n].append((t, r, r['decision'].get('strikers') or []))
    esc = [s for s in shots if s['escort']]
    for i, s in enumerate(esc):
        later = [x for x in esc[i + 1:] if x['t'] > s['t']]
        s['hit'] = True if (score > 0.5 and not later and T - s['t'] <= 150) else (False if T - s['t'] >= 150 else None)
    return dict(variant=card['variant'], block=card['block'], score=score, T=T, first=first, ammo_at=ammo_at, shots=shots)


def main():
    games = [one(m) for m in sorted((ROOT / 'experiments/2026-11-17_s2-exploration').glob('runs/*/job01/recovered/files/*/matches/*'))]
    out = dict(games=len(games), hit_by_range={}, arrival={}, usage={}, altitude={})
    for v in ('S1a', 'S2a', 'S2b', 'S2c', 'S2d'):
        sh = [s for g in games if g['variant'] == v for s in g['shots'] if s['striker'] and s['escort'] and s.get('hit') is not None]
        out['hit_by_range'][v] = {f'{lo}-{hi}km': [sum(s['hit'] for s in sh if lo <= s['range_km'] < hi), sum(1 for s in sh if lo <= s['range_km'] < hi)] for lo, hi in BANDS}
        alts = [s['alt'] for g in games if g['variant'] == v for s in g['shots'] if s['striker'] and s['escort']]
        out['altitude'][v] = round(statistics.median(alts)) if alts else None
        for b in ('G', 'H'):
            gs = [g for g in games if g['variant'] == v and g['block'] == b]
            if not gs: continue
            arr = {}
            for k in (60, 50, 40, 30):
                tt = [g['first'][k] for g in gs if g['first'][k] is not None]; am = [g['ammo_at'][k] for g in gs if g['first'][k] is not None]
                arr[f'{k}km'] = dict(n=len(tt), t_median=statistics.median(tt) if tt else None, ammo_median=statistics.median(am) if am else None, ammo0=sum(a == 0 for a in am))
            out['arrival'][f'{v}|{b}'] = dict(games=len(gs), wins=sum(g['score'] > 0.5 for g in gs), win_T_median=statistics.median([g['T'] for g in gs if g['score'] > 0.5]), **arr)
            n = len(gs); S = [s for g in gs for s in g['shots'] if s['striker']]
            out['usage'][f'{v}|{b}'] = dict(escort_over60=sum(s['escort'] and s['range_km'] > 60 for s in S) / n,
                                            escort_within60=sum(s['escort'] and s['range_km'] <= 60 for s in S) / n,
                                            non_escort=sum(not s['escort'] for s in S) / n)
    Path(__file__).with_name('s2_high_striker.json').write_text(json.dumps(out, indent=1) + '\n')
    for k in ('hit_by_range', 'altitude', 'arrival', 'usage'):
        for a, b in out[k].items(): print(k, a, b)


if __name__ == '__main__':
    main()
