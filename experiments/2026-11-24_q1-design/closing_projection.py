"""補助診断：Q1案（支援機は接近速度がC m/s未満の航跡へ撃たない）を、W2追試GブロックW2腕240試合の実記録に当てた見込み。判定に使わない。
支援機（S1の突破役でない）の行のうち、適用後のtarget k≥1（maxEnemyNumの範囲）が相手護衛と識別できない航跡を指し、
その航跡の接近速度（自機と航跡の3次元の位置・速度から、距離が縮む速さ）がC未満の行（差し替え行）の数と、
その行の直後に自機の残弾が減った数（Q1で撃たなくなる見込みの弾数、粗い上限）。D2の担当の行も含める（内訳を別に数える）。"""
import glob, json, lzma, math, statistics as st, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '2026-11-23_w2-exploration/helpers'))
from s1_reference import is_escort_track
MAX_ENEMY = 5
Cs = (0, 150, 300, 450)


def closing(own, p, v):
    dx = [p[j] - own['p'][j] for j in range(3)]; rng = math.sqrt(sum(x * x for x in dx))
    return -sum((v[j] - own['v'][j]) * dx[j] for j in range(3)) / rng if rng > 0 else 0.0


res = {c: dict(rows=[], assigned_rows=[], shots=[], shots_assigned=[], escort_kept=[]) for c in Cs}
support_shots = []
dirs = sorted(glob.glob(str(ROOT / '2026-11-23_w2-confirmation/runs/*/job01/recovered/files/*/matches/*_G_*_W2_normal')))
for d in dirs:
    recs = [json.loads(l) for l in lzma.open(Path(d) / 's1_legal.jsonl.xz')]
    acc = {c: dict(rows=0, assigned_rows=0, shots=0, shots_assigned=0, escort_kept=0) for c in Cs}
    last = {}; ss = 0
    for r in recs:
        inp = r['input']; me = r['fighter']; own = next(f for f in inp['friends'] if f['name'] == inp['own']); a = own['ammo']
        strikers = r['decision'].get('strikers')
        support = strikers is not None and inp['own'] not in strikers
        if me in last:
            pa, flag, sup, asg = last[me]
            if a < pa:
                ss += sup * (pa - a)
                for c in Cs:
                    if flag[c]:
                        acc[c]['shots'] += pa - a; acc[c]['shots_assigned'] += asg * (pa - a)
        asg = bool((r['decision'].get('p1') or {}).get('applied'))
        tgt = int(r['applied_action']['target']); en = inp['enemies']
        hit = {c: False for c in Cs}
        if support and 1 <= tgt <= min(len(en), MAX_ENEMY):
            p, v = en[tgt - 1]; cl = closing(own, p, v); esc = is_escort_track(tuple(p), tuple(v))
            for c in Cs:
                if cl < c:
                    if esc:
                        acc[c]['escort_kept'] += 1
                    else:
                        hit[c] = True; acc[c]['rows'] += 1; acc[c]['assigned_rows'] += asg
        last[me] = (a, hit, support, asg)
    for c in Cs:
        for k in acc[c]: res[c][k].append(acc[c][k])
    support_shots.append(ss)
out = dict(matches=len(dirs), support_shots_per_match=round(st.mean(support_shots), 2))
for c in Cs:
    x = res[c]
    out[f'C={c}'] = dict(rows_per_match_mean=round(st.mean(x['rows']), 1), rows_median=st.median(x['rows']), zero_row_matches=sum(v == 0 for v in x['rows']),
                         assigned_rows_mean=round(st.mean(x['assigned_rows']), 1), escort_kept_rows_mean=round(st.mean(x['escort_kept']), 2),
                         shots_after_rows_per_match=round(st.mean(x['shots']), 2), of_which_assigned=round(st.mean(x['shots_assigned']), 2))
(Path(__file__).parent / 'closing_projection.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(out, ensure_ascii=False, indent=1))
