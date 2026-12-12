"""速攻型の試合（LC・LCR）で、競争の時刻を race2.jsonl に書く。新しい対戦0。
T_them：高く速い航跡（護衛でない・10,500m以上・400m/s以上）が、こちらの護衛（input.escort）の60km以内に初めて入った時刻（どの機の行でも）。
T_us：こちらが相手護衛の航跡へ初めて撃った時刻。高く速い航跡の最後の行の時刻（見えなくなった時刻）も残す。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-12_lcr-confirmation/helpers'))
from s1_reference import is_escort_track
SRC = {'X': ROOT/'2026-12-11_lcr-exploration', 'C': ROOT/'2026-12-12_lcr-confirmation'}
def ld(x):
    if not isinstance(x, str): return x
    try: return eval(x)
    except Exception: return x


def match(m):
    card = json.load(open(m/'card.json')); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; own = vr['own']
    sc = d['scores'][own]; t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    t_them = None; t_us = None; hg_t = None; hf_last = None; min_d = None; hf_first = None
    for r in rows:
        i = r['input']; t = float(i['t']); dec = r['decision']
        hg = ld(dec.get('hg'))
        if isinstance(hg, dict) and hg.get('active') and hg_t is None: hg_t = hg['trigger_time']
        esc = ld(i['escort']); en = ld(i['enemies']) or []
        for p, v in en:
            if is_escort_track(p, v): continue
            if -p[2] >= 10500 and math.sqrt(sum(x*x for x in v)) >= 400:
                hf_last = t
                if hf_first is None: hf_first = t
                if esc is not None:
                    dd = math.dist(p, esc['p']); min_d = dd if min_d is None else min(min_d, dd)
                    if dd <= 60000 and t_them is None: t_them = t
        if t_us is None and r.get('launch_flag'):
            k = r['applied_action']['target']
            if 1 <= k <= len(en) and is_escort_track(*en[k-1]): t_us = t
    return dict(opp=card['opponent'], color=card['color'], seed=card['seed'], arm=card['variant'], score=sc, res='W' if sc > .5 else ('L' if sc < .5 else 'D'),
                hg_trigger=hg_t, t_end=t_end, t_them=t_them, t_us=t_us, hf_first=hf_first, hf_last=hf_last, hf_min_dist_to_own_escort=None if min_d is None else round(min_d))


def main(o):
    w = open(o, 'w')
    for tag, D in SRC.items():
        for opp in ('HS3', 'HK2'):
            for m in sorted(glob.glob(str(D/f'runs/*/job01/recovered/files/*/matches/*_G_S_{opp}_*_normal'))):
                r = match(Path(m)); r['src'] = tag; w.write(json.dumps(r) + '\n')
    w.close()


if __name__ == '__main__':
    main(sys.argv[1])
