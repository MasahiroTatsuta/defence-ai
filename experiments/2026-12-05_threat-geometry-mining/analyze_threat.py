"""脅威の幾何の自然実験の集計（build_threat.py の表から result.json を作る。新しい対戦0、判定に使わない）。
処置：NNの turn（機体基準、正は右）を、最寄りの相手戦闘機の方位 β（機体基準、正は右）に対して
  away＝(|wrap(β−δ)|−|β|)/45（正＝相手から機首をそらす向き、負＝相手へ向ける向き）にしたもの。規則が turn を差し替えた行は除く。
層：腕・相手の種別・役割・距離10km・|β|・相手の機首の向き（こちらを向いているか）・自機と相手の高度・時刻。SEは陣営試合のクラスタ。"""
import json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

DER = Path('/private/tmp/claude-501/s/948434886420/scratchpad/thr/derived')
HERE = Path(__file__).resolve().parent
OUT = {}


def fe_ols(d, y, xs, strata, group='tid'):
    d = d[[y] + xs + [strata, group]].dropna()
    g = d.groupby(strata)
    Y = (d[y] - g[y].transform('mean')).values.astype(float)
    X = np.column_stack([(d[x] - g[x].transform('mean')).values.astype(float) for x in xs])
    XtX_inv = np.linalg.pinv(X.T @ X); beta = XtX_inv @ X.T @ Y; e = Y - X @ beta
    idx = pd.Series(range(len(Y))).groupby(d[group].values).indices
    meat = np.zeros((X.shape[1], X.shape[1]))
    for ii in idx.values():
        sc = X[ii].T @ e[ii]; meat += np.outer(sc, sc)
    G = len(idx); n = len(Y); k = X.shape[1] + d[strata].nunique()
    c = G / (G - 1) * (n - 1) / max(1, n - k) if G > 1 else 1.
    se = np.sqrt(np.maximum(np.diag(c * XtX_inv @ meat @ XtX_inv), 0))
    out = {x: dict(b=round(float(b_), 4), se=round(float(s_), 4), t=round(float(b_ / s_), 2) if s_ > 0 else None) for x, b_, s_ in zip(xs, beta, se)}
    out['_n'] = int(n); out['_strata'] = int(d[strata].nunique()); out['_mean'] = round(float(d[y].mean()), 4); out['_clusters'] = int(G)
    return out


def cut(s, edges, labels=None):
    return pd.cut(s, edges, labels=labels, right=False).astype(str)


def add_strata(d, T):
    d = d.merge(T[['tid', 'var', 'otype']], on='tid', how='left')
    d['rbin'] = (d['R'] // 10000).astype(int).astype(str)
    d['bbin'] = cut(d['beta'].abs(), [0, 15, 30, 60, 90, 135, 181])
    d['abin'] = cut(d['e_aspect'], [0, 30, 60, 120, 181]).where(d['e_aspect'].notna(), 'na')
    d['altb'] = cut(d['alt'], [-1e9, 3000, 6000, 1e9])
    d['ealtb'] = cut(d['e_alt'], [-1e9, 3000, 6000, 9000, 1e9])
    d['tb'] = cut(d['t'], [0, 200, 400, 1e9])
    d['S'] = d[['var', 'otype', 'role', 'rbin', 'bbin', 'abin', 'altb', 'ealtb', 'tb']].astype(str).agg('|'.join, axis=1)
    return d


def rows_analysis(T):
    use = ['tid', 'f', 't', 'role', 'ovr_turn', 'turn', 'pitch', 'beta', 'away', 'R', 'alt', 'e_alt', 'e_aspect', 'closing', 'dead60', 'dead120', 'mws30', 'mws60', 'fire30']
    d = pd.read_csv(DER / 'rows60.csv.gz', usecols=use)
    d = d[d['ovr_turn'] == 0].copy()
    d = add_strata(d, T)
    d['pitch45'] = d['pitch'] / 45.
    res = {'_rows_nn_turn': int(len(d))}
    for y in ('dead60', 'dead120', 'mws30', 'mws60', 'fire30'):
        res[y] = fe_ols(d, y, ['away', 'pitch45'], 'S')
    # 相手の機首の向き・距離・|β|・役割・相手の種別ごとの away の効果（撃墜60秒、MWS30秒、発射30秒）
    het = {}
    for col in ('abin', 'rbin', 'bbin', 'role', 'otype', 'altb', 'ealtb'):
        het[col] = {}
        for v, g in d.groupby(col):
            if len(g) < 5000: continue
            het[col][str(v)] = {y: fe_ols(g, y, ['away'], 'S') for y in ('dead60', 'mws30', 'fire30')}
    res['het'] = het
    # away の値ごとの平均（層の補正なし、目安）
    d['awb'] = cut(d['away'], [-4.1, -1.5, -.75, -.25, .25, .75, 1.5, 4.1])
    res['by_away_raw'] = {str(k): dict(n=int(len(g)), dead60=round(float(g['dead60'].mean()), 4), mws30=round(float(g['mws30'].mean()), 4),
                                       fire30=round(float(g['fire30'].mean()), 4)) for k, g in d.groupby('awb')}
    return res


def episodes_analysis(T):
    e = pd.read_csv(DER / 'episodes.csv.gz')
    e = e.merge(T[['tid', 'var', 'otype', 'win', 'score']], on='tid', how='left')
    res = {}
    for D, g0 in e.groupby('D'):
        g = g0[(g0['ovr0'] == 0)].copy()
        g['away0'] = ((g['beta'] - g['turn0'] + 180) % 360 - 180).abs().sub(g['beta'].abs()).div(45.)
        # 3行の和（3行ともNNの turn のとき）
        g3 = g[(g['ovr1'] == 0) & (g['ovr2'] == 0) & g['turn1'].notna() & g['turn2'].notna()].copy()
        g3['away3'] = ((g3['beta'] - (g3['turn0'] + g3['turn1'] + g3['turn2']) + 180) % 360 - 180).abs().sub(g3['beta'].abs()).div(45.)
        for gg in (g, g3):
            gg['otype'] = gg['otype'].astype(str)
            gg['bbin'] = cut(gg['beta'].abs(), [0, 15, 30, 60, 90, 135, 181])
            gg['abin'] = cut(gg['e_aspect'], [0, 30, 60, 120, 181]).where(gg['e_aspect'].notna(), 'na')
            gg['altb'] = cut(gg['alt'], [-1e9, 3000, 6000, 1e9]); gg['ealtb'] = cut(gg['e_alt'], [-1e9, 3000, 6000, 9000, 1e9])
            gg['tb'] = cut(gg['t'], [0, 200, 400, 1e9])
            gg['S'] = gg[['var', 'otype', 'role', 'bbin', 'abin', 'altb', 'ealtb', 'tb']].astype(str).agg('|'.join, axis=1)
        r = {'n_first_row': int(len(g)), 'n_three_rows': int(len(g3))}
        for y in ('dead60', 'dead120', 'mws30', 'mws60'):
            r[y + '_away0'] = fe_ols(g, y, ['away0'], 'S')
            r[y + '_away3'] = fe_ols(g3, y, ['away3'], 'S')
        # 相手がこちらを向いている入口（e_aspect<30）だけ
        hot = g3[g3['e_aspect'] < 30]
        r['hot_away3'] = {y: fe_ols(hot, y, ['away3'], 'S') for y in ('dead60', 'dead120', 'mws30')}
        res[str(D)] = r
        # 陣営試合：入口（3行の和）の away の和 → 勝ち・得点
        if D == 40:
            s = g3.groupby('tid')['away3'].agg(['sum', 'count']).reset_index()
            tt = T.merge(s, on='tid', how='inner')
            tt['S'] = tt[['var', 'otype', 'col']].astype(str).agg('|'.join, axis=1) + '|' + tt['count'].astype(str)
            res['team_40'] = {y: fe_ols(tt.rename(columns={'sum': 'away_sum'}), y, ['away_sum'], 'S') for y in ('win', 'score', 'alive', 'opp_alive', 'hits')}
            res['team_40']['_mean_count'] = round(float(tt['count'].mean()), 3)
    return res


def main():
    T = pd.read_csv(DER / 'teams.csv.gz')
    OUT['teams'] = dict(n=int(len(T)), by_otype=T['otype'].value_counts().to_dict())
    OUT['rows'] = rows_analysis(T)
    OUT['episodes'] = episodes_analysis(T)
    (HERE / 'result.json').write_text(json.dumps(OUT, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({k: OUT['rows'][k] for k in ('dead60', 'dead120', 'mws30', 'fire30')}, ensure_ascii=False))
    print(json.dumps(OUT['episodes'], ensure_ascii=False)[:3000])


if __name__ == '__main__':
    main()
