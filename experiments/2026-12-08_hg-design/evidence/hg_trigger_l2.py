"""HGの引き金（hg_reference.step）を、L2の実記録（E2L・EVL・RCL探索のGブロックのL2の腕）の各行へ順に当てて数える。新しい対戦0。
出力：1試合1行の hg_trigger_l2.jsonl（引数のパス）と、相手ごとの要約（標準出力）。
- 引き金の時刻、試合の終わりの時刻、得点（勝ち＝.5より上）。
- 引き金の時刻の守り役の候補（l1_reference.guard_of：弾のある支援機で守りの位置に最も近い1機）の守りの位置までの水平距離と高度。
- 引き金の後で、自機が守り役の候補で自機MWSが無い行の数（G2Hの高度保持が当たる行の見込み。軌跡が変わらないと仮定）と、
  そのうち630秒より前の行（L2では守りが働かず、HGで L1 が新しく評価される行）の数。"""
import glob, json, lzma, statistics as st, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'2026-12-08_hg-source/helpers'))
sys.path.insert(0, str(ROOT/'2026-12-06_rc-source/helpers'))
import hg_reference as hg
from s1_reference import is_escort_track
import l1_reference as l1
DIRS = ('2026-12-05_e2-exploration', '2026-12-05_ev1-exploration', '2026-12-06_rc-exploration')


def load(x):
    return eval(x) if isinstance(x, str) else x


def main(out_path):
    files = sorted({f for d in DIRS for f in glob.glob(str(ROOT/d/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal'))})
    out = open(out_path, 'w')
    for m in files:
        name = Path(m).name
        opp = name.split('_')[5]
        vr = json.load(open(Path(m)/'0/validation_results.json'))
        det = vr['details']['0']
        if det.get('error'):
            continue
        score = det['scores'][vr['own']]
        state = hg.initial()
        trig = None; at = None; hold = 0; early = 0; t_end = 0.0; rows = 0
        for line in lzma.open(Path(m)/'s1_legal.jsonl.xz', 'rt'):
            r = json.loads(line)
            i = r['input']
            t = float(i['t']); t_end = max(t_end, t); rows += 1
            enemies = [(tuple(p), tuple(v)) for p, v in load(i['enemies'])]
            state, rec = hg.step(state, t, enemies, is_escort_track)
            friends = [(f['name'], f['p'], f['ammo']) for f in load(i['friends'])]
            escort = load(i['escort'])
            strikers = r['decision'].get('strikers')
            if rec['active'] and strikers is not None and escort is not None:
                guard, s, d, n = l1.guard_of(friends, strikers, escort['p'])
                if trig is None:
                    trig = rec['trigger_time']
                    if guard is not None:
                        me = next(f for f in friends if f[0] == guard)
                        at = dict(distance=round(d), altitude=round(-float(me[1][2])))
                if guard == i['own'] and str(i.get('own_mws')) == 'False':
                    hold += 1
                    early += t < 630.0
        out.write(json.dumps(dict(m=name, opp=opp, score=score, t_end=t_end, rows=rows, trigger=trig, at=at, hold_rows=hold, early_rows=early)) + '\n')
    out.close()


def summary(path):
    rows = [json.loads(x) for x in open(path)]
    by = collections.defaultdict(list)
    for r in rows:
        by[r['opp']].append(r)
    med = lambda x: None if not x else round(st.median(x))
    for o in ('HS3', 'HK2', 'BMR', 'B26', 'A25'):
        v = by[o]
        trig = [r for r in v if r['trigger'] is not None]
        loss = [r for r in v if r['score'] < 0.5]
        lead = [r for r in loss if r['trigger'] is not None and r['t_end'] - r['trigger'] >= 120]
        win_t = sum(r['score'] > 0.5 for r in trig); win_n = sum(r['score'] > 0.5 for r in v if r['trigger'] is None)
        print(f"{o}: n={len(v)} triggered {len(trig)} ({100*len(trig)/len(v):.0f}%), time median {med([r['trigger'] for r in trig])} "
              f"(p10 {sorted(r['trigger'] for r in trig)[len(trig)//10] if trig else None}, p90 {sorted(r['trigger'] for r in trig)[9*len(trig)//10] if trig else None}); "
              f"L2 wins in triggered {win_t}/{len(trig)}, in not triggered {win_n}/{len(v)-len(trig)}; "
              f"losses with trigger >=120s before the end {len(lead)}/{len(loss)}; "
              f"guard at trigger: distance {med([r['at']['distance'] for r in trig if r['at']])} m, altitude {med([r['at']['altitude'] for r in trig if r['at']])} m; "
              f"hold rows per triggered match mean {st.mean([r['hold_rows'] for r in trig]) if trig else 0:.1f} (median {med([r['hold_rows'] for r in trig])}), "
              f"of which before 630 s mean {st.mean([r['early_rows'] for r in trig]) if trig else 0:.1f}")
    allt = [r for r in rows if r['trigger'] is not None]
    print(f"all: matches {len(rows)}, triggered {len(allt)}, hold rows per triggered match mean {st.mean([r['hold_rows'] for r in allt]):.1f}")


if __name__ == '__main__':
    if sys.argv[1] == 'summary':
        summary(sys.argv[2])
    else:
        main(sys.argv[1]); summary(sys.argv[1])
