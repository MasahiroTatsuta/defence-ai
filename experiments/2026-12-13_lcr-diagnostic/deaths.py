"""速攻型の LC・LCR の試合（LCR探索・追試の G）で、こちらの各機の役（突破役＝最初の strikers、守り役＝l1/g2 が働いた機、その他）・落ちた時刻と高度、
落ちる直前の最も近い相手航跡（護衛以外）の距離・高度・速さ、MWS の有無、突破役の上昇の経過（3km/6km/9km/10km に達した時刻）を deaths.jsonl に書く。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
ld = lambda x: eval(x) if isinstance(x, str) else x
spd = lambda v: math.sqrt(sum(x*x for x in v))


def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    sc = d['scores'][own]; res = 'W' if sc > .5 else ('L' if sc < .5 else 'D'); t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    F = {}; strikers0 = None; hg_t = None
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']
        fr = ld(i['friends']); en = ld(i['enemies']) or []; myp = next(f['p'] for f in fr if f['name'] == me)
        st = ld(dec.get('strikers')) or []
        if strikers0 is None and st: strikers0 = list(st)
        hg = ld(dec.get('hg'))
        if hg and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        f = F.setdefault(me, dict(last=0, guard=False, alt=[], near=None, mws_last=False, mws_any_after_trigger=0))
        f['last'] = t; f['alt'].append((t, -myp[2]))
        l1 = ld(dec.get('l1')) or {}; g2 = ld(dec.get('g2')) or {}
        if l1.get('applied') or g2.get('applied'): f['guard'] = True
        others = [(math.dist(myp, p), -p[2], spd(v)) for p, v in en if not is_escort_track(p, v)]
        f['near'] = min(others) if others else None
        f['mws_last'] = ld(i['own_mws'])
        if hg_t is not None and t >= hg_t and ld(i['own_mws']): f['mws_any_after_trigger'] += 1
    out = []
    for me, f in F.items():
        dead = f['last'] + 3.0 < t_end - 1e-6
        role = 'striker' if strikers0 and me == strikers0[0] else ('guard' if f['guard'] else 'other')
        reach = {}
        for h in (3000, 6000, 9000, 10000, 11500):
            reach[h] = next((t for t, a in f['alt'] if a >= h and (hg_t is None or t >= hg_t)), None)
        a_trig = next((a for t, a in f['alt'] if hg_t is not None and t >= hg_t), None)
        out.append(dict(name=me, role=role, dead=dead, t_dead=f['last'] if dead else None, alt_dead=round(f['alt'][-1][1]) if dead else None,
                        near_dead=[round(x) for x in f['near']] if dead and f['near'] else None, mws_last=f['mws_last'] if dead else None,
                        alt_at_trigger=round(a_trig) if a_trig is not None else None, reach=reach, mws_after_trigger=f['mws_any_after_trigger']))
    return dict(opp=card['opponent'], color=card['color'], arm=card['variant'], seed=card['seed'], res=res, score=sc, t_end=t_end, hg_trigger=hg_t, fighters=out)


def main(out):
    w = open(out, 'w'); n = 0
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
