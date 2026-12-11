"""LC の実記録（LC追試の LC の腕の G、LCH探索の LC の腕の G）から、試合ごとの「競争」の時刻を数える。新しい対戦0、判定には使わない。
出力：race.jsonl（1試合1行）。入力は s1_legal の各行（合法の観測だけ）と validation_results.json。
- 突破役（decision['strikers']）の、相手護衛と識別した航跡（s1_reference.is_escort_track）までの3次元距離が 60/40/30km 以下になった最初の時刻。
- こちらの発射（launch_flag）：的の航跡（rc の target 番号 → enemies[target-1]）が相手護衛か、高い（≥10,500m）か、低いか。発射した機体が突破役か。
- 相手の「高く速い航跡」（護衛でない・高度≥10,500m・速さ≥400m/s）の、こちらの護衛までの最短距離が 60/40km 以下になった最初の時刻。
- 機体ごとの最後の行の時刻（落ちた時刻の近似）。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-09_lc-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'LCC': ROOT/'2026-12-09_lc-confirmation', 'LCHX': ROOT/'2026-12-11_lch-exploration'}
ld = lambda x: eval(x) if isinstance(x, str) else x
dist = lambda a, b: math.dist(a, b)


def first(xs, cond):
    return next((t for t, v in xs if v is not None and cond(v)), None)


def match(m):
    vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    sc = d['scores'][own]; res = 'W' if sc > .5 else ('L' if sc < .5 else 'D')
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    last = {}; strk_d = []; enemy_hf = []; launches = []; strikers_seen = []; alt = {}; tmax = 0.0; seen_t = set(); mapping_bad = 0
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; tmax = max(tmax, t); last[me] = t
        fr = ld(i['friends']); en = ld(i['enemies']) or []; esc = ld(i['escort'])
        myp = next(f['p'] for f in fr if f['name'] == me)
        alt.setdefault(me, []).append((t, -myp[2]))
        strikers = r['decision'].get('strikers') or []
        if strikers and (not strikers_seen or strikers_seen[-1][1] != strikers):
            strikers_seen.append((t, list(strikers)))
        if me in strikers:
            ds = [dist(myp, p) for p, v in en if is_escort_track(p, v)]
            strk_d.append((t, min(ds) if ds else None))
        if t not in seen_t and esc is not None:
            seen_t.add(t)
            hf = [dist(p, esc['p']) for p, v in en if not is_escort_track(p, v) and -p[2] >= 10500 and math.sqrt(sum(x*x for x in v)) >= 400]
            enemy_hf.append((t, min(hf) if hf else None))
        if r.get('launch_flag'):
            k = r['applied_action']['target']; kind = None; rng = None
            if 1 <= k <= len(en):
                p, v = en[k-1]
                ra = (r['decision'].get('rc') or {}).get('altitude')
                if ra is not None and abs(ra + p[2]) > 1.0: mapping_bad += 1
                kind = 'escort' if is_escort_track(p, v) else ('high' if -p[2] >= 10500 else 'low'); rng = round(dist(myp, p))
            launches.append(dict(t=t, by=me, striker=me in strikers, kind=kind, range=rng, alt=round(-myp[2])))
    t_end = tmax + 3.0
    dead = {k: v for k, v in last.items() if v + 3.0 < t_end - 1e-6}
    first_strikers = strikers_seen[0][1] if strikers_seen else []
    sa = [a for t, a in alt.get(first_strikers[0], []) if 120 <= t <= 360] if first_strikers else []
    return dict(opp=None, res=res, score=sc, t_end=t_end, end=d['endReason'], alive=d['numAlives'], own=own, mapping_bad=mapping_bad,
                s60=first(strk_d, lambda v: v <= 60000), s40=first(strk_d, lambda v: v <= 40000), s30=first(strk_d, lambda v: v <= 30000),
                e60=first(enemy_hf, lambda v: v <= 60000), e40=first(enemy_hf, lambda v: v <= 40000),
                hf_seen=first(enemy_hf, lambda v: True),
                striker_changes=strikers_seen, dead=dead, striker_alt_med=sorted(sa)[len(sa)//2] if sa else None, launches=launches)


def main(out):
    w = open(out, 'w'); n = 0
    for tag, D in SRC.items():
        for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_*_LC_normal'))):
            name = Path(m).name; p = name.split('_')
            r = match(Path(m)); r.update(src=tag, m=name, opp=p[5], color=p[6]); w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
