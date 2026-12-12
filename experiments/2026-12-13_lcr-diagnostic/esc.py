"""速攻型の試合（LC・LCR）で、突破役（最初の strikers）の行ごとに：時刻・高度・相手護衛の航跡までの最短距離（見えていれば）・自機MWS・HR(a)・発射（種類）を esc.jsonl に書く。
新しい対戦0、判定には使わない。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
ld = lambda x: eval(x) if isinstance(x, str) else x


def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    sc = d['scores'][own]; t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    s0 = None; seq = []; hg_t = None; last = None; team_esc = []
    for r in rows:
        i = r['input']; t = float(i['t']); me = i['own']; dec = r['decision']
        hg = ld(dec.get('hg'))
        if hg and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        st = ld(dec.get('strikers')) or []
        if s0 is None and st: s0 = st[0]
        en = ld(i['enemies']) or []; fr = ld(i['friends'])
        f = next(x for x in fr if x['name'] == me)
        ed = [math.dist(f['p'], p) for p, v in en if is_escort_track(p, v)]
        if ed: team_esc.append([t, me, round(min(ed))])
        if me != s0: continue
        last = t
        kind = None
        if r.get('launch_flag'):
            k = r['applied_action']['target']
            if 1 <= k <= len(en):
                p, v = en[k-1]; kind = 'escort' if is_escort_track(p, v) else ('high' if -p[2] >= 10500 else 'low')
        hh = ld(dec.get('hr_hold')) or {}
        seq.append([t, round(-f['p'][2]), round(min(ed)) if ed else None, ld(i['own_mws']), bool(hh.get('applied')), kind, round(math.sqrt(sum(x*x for x in f['v'])))])
    dead = last is not None and last + 3.0 < t_end - 1e-6
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], arm=card['variant'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'),
                hg_trigger=hg_t, t_end=t_end, striker=s0, striker_dead=last if dead else None, seq=seq)


def main(out):
    w = open(out, 'w'); n = 0
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n'); n += 1
    w.close(); print('matches', n)


if __name__ == '__main__':
    main(sys.argv[1])
