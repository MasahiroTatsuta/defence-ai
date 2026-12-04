"""相手護衛が近いのに、標的・閾値の乱択で撃たない遅れと、その代償（新しい対戦0、判定に使わない）。
各機体（弾あり・自機MWSなし）が、護衛と識別できる航跡（s1_reference の条件）へ3次元距離 D 以内に初めて入った行（入口）から、
護衛を狙った発射の指令（launch_flag かつ 規則の後の標的が護衛の航跡）までの時間を数える。
入口の行での NN の選択（標的が護衛の航跡か＝Z1、さらに閾値 ≥ その RNorm か＝Z2）はほぼ無作為なので、
腕×役割×航跡数×時刻の層の中で、Z1/Z2 の有無による陣営の勝ち・得点・自機の撃墜を比べる（試合クラスタSE）。
rows_*.csv.gz を1回だけ stream で読む。→ result_escort_ready.json"""
import csv, glob, gzip, json, sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analyze import fe_ols  # noqa: E402  （自作の集計関数）

RTM = Path('/private/tmp/claude-501/s/948434886420/scratchpad/rtm')
ST = [0., .1, .2, .3, .4, .5]
DS = (20000., 30000., 40000.)


def teams():
    out = {}
    for f in glob.glob(str(RTM / 'teams_*.jsonl')):
        for line in open(f):
            j = json.loads(line)
            out[int(j['mid'])] = j
    return out


def iter_matches(path):
    with gzip.open(path, 'rt', newline='') as fh:
        rd = csv.reader(fh)
        H = {k: i for i, k in enumerate(next(rd))}
        cur = None; buf = []
        for r in rd:
            mid = int(r[H['mid']])
            if cur is not None and mid != cur:
                yield cur, buf, H; buf = []
            cur = mid; buf.append(r)
        if buf:
            yield cur, buf, H


def fnum(x):
    return float(x) if x not in ('', 'None', 'nan') else None


def main():
    T = teams()
    per = []
    pat = sys.argv[1] if len(sys.argv) > 1 else 'rows_*.csv.gz'   # 試しに1つだけ読むとき：rows_2026-12-04_g2-confirmation.csv.gz
    outname = 'result_escort_ready.json' if len(sys.argv) == 1 else 'result_escort_ready_test.json'
    for path in sorted(glob.glob(str(RTM / pat))):
        for mid, rows, H in iter_matches(path):
            tm = T.get(mid) or {}
            end_t = float(tm.get('spent') or 0.)
            by = defaultdict(list)
            for r in rows:
                by[r[H['f']]].append(r)
            for f, rs in by.items():
                rs.sort(key=lambda r: float(r[H['t']]))
                t_last = float(rs[-1][H['t']])
                dead_t = t_last + 3. if t_last < end_t - 6. else None
                for D in DS:
                    i0 = None
                    for i, r in enumerate(rs):
                        d = fnum(r[H['eesc_d']])
                        if d is not None and d <= D and int(float(r[H['ammo']])) > 0 and r[H['mws']] not in ('1', 'True'):
                            i0 = i; break
                    if i0 is None:
                        continue
                    r0 = rs[i0]; t0 = float(r0[H['t']])
                    lf = r0[H['lf']] in ('1', 'True'); tge = r0[H['tg_esc']] in ('1', 'True'); nte = r0[H['nt_esc']] in ('1', 'True')
                    if lf and tge:
                        why = 'fired_at_entry'
                    elif r0[H['ovr_tgt']] in ('1', 'True') and r0[H['ap_tgt']] == '0':
                        why = 'rule_zeroed:' + r0[H['ovr_rules']]
                    elif r0[H['nn_tgt']] == '0':
                        why = 'nn_target_none'
                    elif not tge:
                        why = 'nn_target_other_track'
                    else:
                        why = 'escort_targeted_not_fired'
                    j = next((k for k in range(i0, len(rs)) if rs[k][H['lf']] in ('1', 'True') and rs[k][H['tg_esc']] in ('1', 'True')), None)
                    if j is None:
                        outcome = 'died_before' if dead_t is not None else 'never_fired'; delay = None
                    else:
                        outcome = 'fired'; delay = float(rs[j][H['t']]) - t0
                    ntrn = fnum(r0[H['nt_rn']])
                    z2 = bool(nte and ntrn is not None and ST[int(r0[H['nn_st']])] >= ntrn)
                    role = 'striker' if r0[H['strk']] in ('1', 'True') else ('guard' if r0[H['guard']] in ('1', 'True') else 'support')
                    dead120 = None if (dead_t is None and end_t - t0 < 120.) else int(dead_t is not None and dead_t - t0 <= 120.)
                    per.append(dict(D=int(D / 1000), mid=mid, var=r0[H['var']], role=role, ntr=min(int(r0[H['ntr']]), 4), t0=t0,
                                    tb=int(t0 // 120), why=why, outcome=outcome, delay=delay, z1=int(nte), z2=int(z2),
                                    fired0=int(lf and tge), win=tm.get('win'), score=tm.get('score'), hits=tm.get('hits'),
                                    end=end_t, dead120=dead120, rem=end_t - t0))
    P = pd.DataFrame(per)
    res = {}
    for D, g in P.groupby('D'):
        fired = g.loc[g['outcome'] == 'fired', 'delay']
        out = dict(entries=int(len(g)), outcomes=g['outcome'].value_counts().to_dict(), entry_row=g['why'].value_counts().to_dict(),
                   delay_fired=dict(n=int(len(fired)), share_zero=round(float((fired == 0).mean()), 3), median=float(fired.median()),
                                    p75=float(fired.quantile(.75)), p90=float(fired.quantile(.9)), mean=round(float(fired.mean()), 2)),
                   by_role={k: v['outcome'].value_counts().to_dict() for k, v in g.groupby('role')},
                   z1_share=round(float(g['z1'].mean()), 3), z2_share=round(float(g['z2'].mean()), 3))
        g = g.copy()
        g['strat'] = g['var'] + '|' + g['role'] + '|' + g['ntr'].astype(str) + '|' + g['tb'].astype(str)
        g['win'] = g['win'].astype(float); g['score'] = g['score'].astype(float); g['hits'] = g['hits'].astype(float)
        g['end'] = g['end'].astype(float)
        g['fired30'] = ((g['outcome'] == 'fired') & (g['delay'] <= 30)).astype(float)
        for z in ('z1', 'z2'):
            out[f'reduced_form_{z}'] = {y: fe_ols(g, y, [z], 'strat')[z] | dict(mean=round(float(g[y].mean()), 4))
                                        for y in ('fired0', 'fired30', 'win', 'score', 'hits', 'end')}
            gd = g[g['dead120'].notna()].copy(); gd['dead120'] = gd['dead120'].astype(float)
            out[f'reduced_form_{z}']['dead120'] = fe_ols(gd, 'dead120', [z], 'strat')[z] | dict(mean=round(float(gd['dead120'].mean()), 4))
            gs = g[g['role'] == 'striker']
            out[f'striker_{z}'] = {y: fe_ols(gs, y, [z], 'strat')[z] for y in ('fired0', 'win', 'score')}
            out[f'striker_{z}']['n'] = int(len(gs))
        res[f'D{D}km'] = out
    (HERE / outname).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + '\n')
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
