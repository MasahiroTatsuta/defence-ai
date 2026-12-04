"""乱択の自然実験の集計（build.py の派生表から result.json を作る。新しい対戦0、判定に使わない）。
SEは試合（陣営試合）単位のクラスタ。命中は試合ごとの公式の命中数しか無いので、区分ごとの命中確率は
「試合の命中数＝その試合の各発射の命中確率の和」として非負・[0,1]の最小二乗で推定し、SEは陣営試合の bootstrap（200回）。"""
import glob, gzip, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear

RTM = Path('/private/tmp/claude-501/s/948434886420/scratchpad/rtm')
DER = RTM / 'derived'
HERE = Path(__file__).resolve().parent
OUT = {}


def load(kind, usecols=None):
    fs = sorted(glob.glob(str(DER / f'*_{kind}.csv.gz')))
    return pd.concat([pd.read_csv(f, usecols=usecols) for f in fs], ignore_index=True)


def teams():
    rows = []
    for f in sorted(glob.glob(str(RTM / 'teams_*.jsonl'))):
        for line in open(f):
            j = json.loads(line)
            if 'error' in j:
                continue
            rows.append(j)
    t = pd.DataFrame(rows)
    ts = {}
    for f in sorted(glob.glob(str(DER / 'teamshots_*.json'))):
        ts.update({int(k): v for k, v in json.load(open(f)).items()})
    t['our_shots'] = t['mid'].map(ts)
    return t


def cluster_ols(y, X, groups, names):
    """OLS（切片は X に含める）＋試合クラスタの頑健SE。"""
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    e = y - X @ beta
    g = pd.Series(range(len(y))).groupby(np.asarray(groups)).indices
    meat = np.zeros((X.shape[1], X.shape[1]))
    for idx in g.values():
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
    G = len(g); n, k = X.shape
    c = G / (G - 1) * (n - 1) / (n - k) if G > 1 and n > k else 1.
    V = c * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(V), 0))
    return {nm: dict(b=round(float(b_), 4), se=round(float(s_), 4), t=round(float(b_ / s_), 2) if s_ > 0 else None)
            for nm, b_, s_ in zip(names, beta, se)}


def fe_ols(df, y, xs, strata, group='mid'):
    """層の固定効果を、層ごとの平均の差し引き（within変換）で吸収したOLS＋試合クラスタの頑健SE。メモリはO(n×k)。"""
    d = df[[y] + xs + [strata, group]].dropna().copy()
    g = d.groupby(strata)
    Y = (d[y] - g[y].transform('mean')).values.astype(float)
    X = np.column_stack([(d[x] - g[x].transform('mean')).values.astype(float) for x in xs])
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ X.T @ Y
    e = Y - X @ beta
    idx = pd.Series(range(len(Y))).groupby(d[group].values).indices
    meat = np.zeros((X.shape[1], X.shape[1]))
    for ii in idx.values():
        sc = X[ii].T @ e[ii]
        meat += np.outer(sc, sc)
    G = len(idx); n = len(Y); k = X.shape[1] + d[strata].nunique()
    c = G / (G - 1) * (n - 1) / max(1, n - k) if G > 1 else 1.
    V = c * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(V), 0))
    out = {x: dict(b=round(float(b_), 4), se=round(float(s_), 4), t=round(float(b_ / s_), 2) if s_ > 0 else None) for x, b_, s_ in zip(xs, beta, se)}
    out['_n'] = int(n); out['_strata'] = int(d[strata].nunique()); out['_mean'] = round(float(d[y].mean()), 4)
    return out


def mean_se_cluster(y, groups):
    y = np.asarray(y, float); groups = np.asarray(groups)
    df = pd.DataFrame(dict(y=y, g=groups))
    m = df['y'].mean(); n = len(df)
    # 比の推定量の線形化：クラスタごとの (y - m) の和
    s = df.assign(r=df['y'] - m).groupby('g')['r'].sum().values
    G = len(s)
    se = math.sqrt(G / (G - 1) * float((s ** 2).sum())) / n if G > 1 else float('nan')
    return m, se, n, G


# ---------------------------------------------------------------- 1. 乱択の確認
def randomization():
    agg = defaultdict(Counter)
    for f in sorted(glob.glob(str(DER / 'rand_*.json'))):
        for k, v in json.load(open(f)).items():
            agg[k].update(v)
    out = {}
    K = dict(turn=11, pitch=9, si=5, st=6)
    for key, cnt in sorted(agg.items()):
        parts = key.split('|'); dim = parts[0]
        n = sum(cnt.values())
        if n < 500:
            continue
        if dim in K:
            k = K[dim]; opts = [str(i) for i in range(k)]
        else:  # tgt_n1: 0..1, tgt_n2: 0..2, tgt_n3: 0..(>=3)
            opts = sorted(cnt.keys(), key=int); k = len(opts)
        freqs = [cnt.get(o, 0) / n for o in opts]
        dev = max(abs(p - 1 / k) for p in freqs)
        out[key] = dict(n=n, k=k, freq=[round(p, 4) for p in freqs], max_abs_dev_from_uniform=round(dev, 4),
                        max_ratio=round(max(freqs) * k, 3), min_ratio=round(min(freqs) * k, 3))
    return out


# ---------------------------------------------------------------- 2. 発射と命中（RNorm）
RN_EDGES = [-1e9, 0., .1, .2, .3, .4, .5, 1e9]
RN_LAB = ['<=0', '0-.1', '.1-.2', '.2-.3', '.3-.4', '.4-.5', '>.5']


def rn_bin(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return 'unknown'
    for i in range(len(RN_EDGES) - 1):
        if RN_EDGES[i] < x <= RN_EDGES[i + 1]:
            return RN_LAB[i]
    return RN_LAB[-1]


def nnls_fit(A, b):
    res = lsq_linear(A, b, bounds=(0, 1), method='bvls')
    return res.x


def pk_fit(T, S, catfun, labels, boot=200, seed=0):
    """T: team rows (mid, hits). S: shots with mid. catfun(row)->label"""
    lab_idx = {l: i for i, l in enumerate(labels)}
    S = S.copy(); S['cat'] = S.apply(catfun, axis=1)
    S = S[S['cat'].isin(lab_idx)]
    C = S.groupby(['mid', 'cat']).size().unstack(fill_value=0).reindex(columns=labels, fill_value=0)
    C = C.reindex(T['mid'].values, fill_value=0)
    A = C.values.astype(float); b = T['hits'].values.astype(float)
    x = nnls_fit(A, b)
    rng = np.random.default_rng(seed); xs = []
    for _ in range(boot):
        idx = rng.integers(0, len(b), len(b))
        xs.append(nnls_fit(A[idx], b[idx]))
    se = np.std(xs, axis=0)
    return {l: dict(shots=int(A[:, j].sum()), per_match=round(float(A[:, j].sum() / len(b)), 3), p_hit=round(float(x[j]), 3), se=round(float(se[j]), 3))
            for j, l in enumerate(labels)}


def shots_analysis(T):
    S = load('shots')
    S['tg_rn'] = pd.to_numeric(S['tg_rn'], errors='coerce')
    # 公式の発射数より残弾の減りで数えた発射が少ない陣営（撃った直後に撃墜・試合終了で次の行が無い）は、差を「未観測」の発射として足す。
    # 多い陣営（数え過ぎ）は除く。
    T = T[(T['our_shots'] <= T['launched']) & T['hits'].notna() & T['our_shots'].notna()].copy()
    S = S[S['mid'].isin(T['mid'])]
    miss = T[T['launched'] > T['our_shots']]
    extra = []
    for r in miss.itertuples():
        for _ in range(int(r.launched - r.our_shots)):
            extra.append(dict(mid=r.mid, var=r.var, role='unobserved', tg_esc=-1, tg_rn=float('nan'), st=-1, unobs=1))
    if extra:
        S = pd.concat([S.assign(unobs=0), pd.DataFrame(extra)], ignore_index=True)
    else:
        S = S.assign(unobs=0)
    out = dict(team_matches=int(len(T)), shots=int(len(S)), unobserved_shots=int(S['unobs'].sum()), hits=int(T['hits'].sum()),
               hit_rate=round(float(T['hits'].sum() / max(1, len(S))), 4),
               shots_with_rnorm=int(S['tg_rn'].notna().sum()))
    S['rb'] = S['tg_rn'].apply(rn_bin)
    S['esc'] = S['tg_esc'].fillna(0).astype(int)
    S['rb'] = S.apply(lambda s: 'unobserved' if s['unobs'] == 1 else s['rb'], axis=1)
    # 種別（相手護衛・相手戦闘機）× RNorm
    labs = [f'{e}|{r}' for e in ('fighter', 'escort') for r in RN_LAB + ['unknown']] + ['unobserved']
    tcat = lambda s: 'unobserved' if s['unobs'] == 1 else f"{'escort' if s['esc'] == 1 else 'fighter'}|{s['rb']}"
    out['by_type_rnorm'] = pk_fit(T, S, tcat, labs)
    # 役割 × 種別 × RNorm（粗い3区分）
    def coarse(x):
        if x is None or (isinstance(x, float) and math.isnan(x)):
            return 'unknown'
        return '<=.1' if x <= .1 else ('.1-.3' if x <= .3 else '>.3')
    labs2 = [f'{ro}|{e}|{c}' for ro in ('striker', 'support', 'guard') for e in ('fighter', 'escort') for c in ('<=.1', '.1-.3', '>.3', 'unknown')] + ['unobserved']
    out['by_role_type_rnorm3'] = pk_fit(T, S, lambda s: 'unobserved' if s['unobs'] == 1 else f"{s['role']}|{'escort' if s['esc'] == 1 else 'fighter'}|{coarse(s['tg_rn'])}", labs2)
    # 発射時の閾値の値ごと（意味の確認：閾値≥RNorm）
    out['rnorm_by_threshold'] = {str(k): dict(n=int(len(g)), rn_median=round(float(g['tg_rn'].median()), 3) if g['tg_rn'].notna().any() else None,
                                              rn_max=round(float(g['tg_rn'].max()), 3) if g['tg_rn'].notna().any() else None)
                                 for k, g in S[S['unobs'] == 0].groupby('st')}
    # 腕ごとの RNorm 区分の割合
    out['rnorm_share_by_var'] = {v: {k: round(float(c), 3) for k, c in g['rb'].value_counts(normalize=True).sort_index().items()}
                                 for v, g in S.groupby('var') if len(g) > 2000}
    # 反実仮想：戦闘機（護衛でない）への RNorm > r* の発射をやめた場合（後で別の弾を撃つ効果・相手の回避の変化は無視）
    fit = out['by_type_rnorm']
    cf = {}
    nmatch = len(T)
    for rstar_i, rstar in enumerate(('.1', '.2', '.3', '.4')):
        cut = RN_LAB.index({'.1': '0-.1', '.2': '.1-.2', '.3': '.2-.3', '.4': '.3-.4'}[rstar])
        removed = [f'fighter|{l}' for l in RN_LAB[cut + 1:]]
        rem_shots = sum(fit[k]['shots'] for k in removed)
        rem_hits = sum(fit[k]['shots'] * fit[k]['p_hit'] for k in removed)
        tot_shots = out['shots']; tot_hits = out['hits']
        cf[f'fighter_rnorm_gt_{rstar}'] = dict(removed_shots_per_match=round(rem_shots / nmatch, 3), lost_hits_per_match=round(rem_hits / nmatch, 4),
                                               hit_rate_before=round(tot_hits / tot_shots, 4),
                                               hit_rate_after=round((tot_hits - rem_hits) / max(1, tot_shots - rem_shots), 4))
    out['counterfactual_fighter_threshold'] = cf
    return out, S, T


def winner_rate_effect(T, S):
    """勝った試合の命中率（得点に入るのは勝者の命中率だけ：winner 0.6 + 0.3×winner_hit_rate + time_bonus、敗者は1−勝者）。"""
    W = T[T['win'] == 1]
    return dict(won_matches=int(len(W)), won_hit_rate=round(float(W['hits'].sum() / max(1, W['launched'].sum())), 4),
                won_shots_per_match=round(float(W['launched'].mean()), 3), all_win_rate=round(float((T['win'] == 1).mean()), 4))


# ---------------------------------------------------------------- 3. 射撃の機会（閾値の働き）
def opp_analysis():
    O = load('opp')
    out = {}
    O['rb'] = O['tg_rn'].apply(rn_bin)
    g = O.groupby(['rb', 'eligible'])
    tab = g.agg(n=('lf', 'size'), lf=('lf', 'mean'), shot_next=('shot_next', 'mean')).reset_index()
    out['by_rnorm_eligible'] = {f"{r.rb}|elig{r.eligible}": dict(n=int(r.n), command=round(float(r.lf), 3), shot_next=round(float(r.shot_next), 3))
                                for r in tab.itertuples()}
    return out


# ---------------------------------------------------------------- 4. 回避（自機MWS区間）
def mws_analysis():
    M = load('mws')
    M = M[(M['censored60'] == 0)].copy()
    out = dict(episodes=int(len(M)), dead60=round(float(M['dead60'].mean()), 4))
    # 区間の最初の行の旋回（誘導弾を背にした方位からの角度）と pitch。指令の方位の、自機の機首からの角度＝rel+180+turn
    M['rel'] = pd.to_numeric(M['rel0'], errors='coerce')
    M = M[M['turn1'].notna() & M['pitch1'].notna()]
    M['asp'] = pd.cut(M['rel'].abs(), [-1, 60, 120, 181], labels=['front', 'side', 'rear']).astype(str)
    M['altb'] = pd.cut(M['alt0'], [-1e9, 4000, 8000, 1e9], labels=['<4km', '4-8km', '>=8km']).astype(str)
    M['cmd'] = ((M['rel'] + 180 + M['turn1'] + 180) % 360 - 180).abs()
    out['n_with_choice'] = int(len(M))
    for col, lab in (('turn1', 'first_turn'), ('pitch1', 'first_pitch')):
        tab = {}
        for v, g in M.groupby(col):
            m, se, n, G = mean_se_cluster(g['dead60'], g['mid'])
            tab[str(int(v))] = dict(n=n, dead60=round(m, 4), se=round(se, 4))
        out[lab] = tab
    # 層別：向き（前・横・後ろ）× |turn|、高度 × pitch
    tab = {}
    for (a, v), g in M.groupby(['asp', M['turn1'].abs()]):
        m, se, n, G = mean_se_cluster(g['dead60'], g['mid'])
        tab[f'{a}|abs_turn{int(v)}'] = dict(n=n, dead60=round(m, 4), se=round(se, 4))
    out['aspect_x_absturn'] = tab
    tab = {}
    for (a, v), g in M.groupby(['altb', 'pitch1']):
        m, se, n, G = mean_se_cluster(g['dead60'], g['mid'])
        tab[f'{a}|pitch{int(v)}'] = dict(n=n, dead60=round(m, 4), se=round(se, 4))
    out['alt_x_pitch'] = tab
    # 線形確率モデル：dead60 ~ |turn|/45 + pitch/45（＋最初の3行の平均）＋層（向き×高度×誘導弾数×役割×時刻）の固定効果
    M['np'] = M['nmws0'].clip(upper=2)
    M['tb'] = (M['t0'] // 150).clip(upper=5)
    M['strat'] = M['asp'] + '|' + M['altb'] + '|' + M['np'].astype(str) + '|' + M['role0'] + '|' + M['tb'].astype(str)
    M['absturn'] = M['turn1'].abs() / 45.
    M['pitchs'] = M['pitch1'] / 45.
    M['cmd90'] = M['cmd'] / 90.
    out['lpm_first_row'] = fe_ols(M, 'dead60', ['absturn', 'pitchs'], 'strat')
    out['lpm_cmd_heading_coarse_aspect'] = fe_ols(M, 'dead60', ['cmd90', 'pitchs'], 'strat')
    # 3行以上の区間：最初の3行の平均
    M3 = M[(M['len_rows'] >= 3) & M['turn3'].notna() & M['pitch3'].notna()].copy()
    M3['absturn3'] = (M3[['turn1', 'turn2', 'turn3']].abs().mean(axis=1)) / 45.
    M3['pitch3m'] = M3[['pitch1', 'pitch2', 'pitch3']].mean(axis=1) / 45.
    out['lpm_first3_rows'] = fe_ols(M3, 'dead60', ['absturn3', 'pitch3m'], 'strat')
    out['lpm_pitch_by_alt'] = {a: fe_ols(g, 'dead60', ['absturn', 'pitchs'], 'strat') for a, g in M.groupby('altb')}
    out['lpm_by_aspect'] = {a: fe_ols(g, 'dead60', ['absturn', 'pitchs'], 'strat') for a, g in M.groupby('asp')}
    # 区間の長さ・開始高度など（記述）
    out['by_len'] = {str(k): dict(n=int(len(g)), dead60=round(float(g['dead60'].mean()), 4)) for k, g in M.groupby(M['len_rows'].clip(upper=6))}
    out['by_alt'] = {k: dict(n=int(len(g)), dead60=round(float(g['dead60'].mean()), 4)) for k, g in M.groupby('altb')}
    out['by_aspect'] = {k: dict(n=int(len(g)), dead60=round(float(g['dead60'].mean()), 4)) for k, g in M.groupby('asp')}
    return out


# ---------------------------------------------------------------- 5. 待機中の支援機
def idle_analysis():
    I = load('idle')
    I = I[I['cens120'] == 0].copy()
    out = dict(rows=int(len(I)), dead120=round(float(I['dead120'].mean()), 4))
    I['dalt'] = I['alt'] - I['alt_before']
    I['dx'] = I['x'] - I['x_before']
    I['psum100'] = I['pitch_sum'] / 100.
    I['tabs100'] = I['turn_abs_sum'] / 100.
    I['tb'] = (I['t'] // 150).clip(upper=5)
    I['ab'] = pd.cut(I['alt_before'], [-1e9, 3000, 6000, 1e9], labels=['<3km', '3-6km', '>=6km']).astype(str)
    I['strat'] = I['var'] + '|' + I['tb'].astype(str) + '|' + I['ab']
    I['dist_esc_change'] = I['own_esc_d'] - I['esc_d_before']
    for y, lab in (('dalt', 'first_stage_alt_change_m'), ('dx', 'x_change_m'), ('dist_esc_change', 'own_escort_distance_change_m'),
                   ('dead60', 'dead60'), ('dead120', 'dead120'), ('shots_next60', 'shots_next60')):
        out[lab] = fe_ols(I, y, ['psum100', 'tabs100'], 'strat')
    out['by_alt'] = {a: dict(dead120=fe_ols(g, 'dead120', ['psum100', 'tabs100'], 'strat'), dalt=fe_ols(g, 'dalt', ['psum100', 'tabs100'], 'strat'),
                             shots_next60=fe_ols(g, 'shots_next60', ['psum100', 'tabs100'], 'strat'))
                     for a, g in I.groupby('ab')}
    return out


# ---------------------------------------------------------------- 6. 最初の射撃の機会での「撃てる／撃てない」の無作為な割付
def firstopp_analysis(T):
    """各機体の、相手戦闘機（護衛でない航跡）への最初の射撃の機会（NNの標的のまま、RNormが区間内）で、
    閾値の乱択が「閾値≥RNorm（撃てる）」になったかどうかで比べる。閾値はNNの乱択（ほぼ一様）なので、撃てる／撃てないは無作為に近い。
    結果：陣営の命中数・発射数・勝ち・得点、勝った試合の命中率、その機体の120秒以内の撃墜、その機体の60秒以内の発射。"""
    O = load('opp')
    Fi = load('fighters')
    S = load('shots', usecols=['mid', 'f', 't', 'n'])
    T = T.set_index('mid')
    out = {}
    fdeath = {(r.mid, r.f): (r.death_t, r.end_t) for r in Fi.itertuples()}
    for lab, lo, hi in (('fighter_rn_0-.1', -1e9, .1), ('fighter_rn_.1-.2', .1, .2), ('fighter_rn_.2-.3', .2, .3), ('fighter_rn_.3-.5', .3, .5),
                        ('escort_rn_<=.1', -1e9, .1)):
        esc = 1 if lab.startswith('escort') else 0
        X = O[(O['tg_esc'] == esc) & (O['tg_rn'] > lo) & (O['tg_rn'] <= hi)].sort_values(['mid', 'f', 't'])
        X = X.groupby(['mid', 'f'], as_index=False).first()
        X = X[X['mid'].isin(T.index)]
        X['hits'] = X['mid'].map(T['hits']); X['launched'] = X['mid'].map(T['launched']); X['win'] = X['mid'].map(T['win'])
        X['score'] = X['mid'].map(T['score'])
        dd = [fdeath.get((r.mid, r.f), (None, None)) for r in X.itertuples()]
        X['dead120'] = [int(isinstance(d, float) and not math.isnan(d) and d <= t + 120) for (d, e), t in zip(dd, X['t'])]
        X['cens120'] = [int((d is None or (isinstance(d, float) and math.isnan(d))) and e is not None and e < t + 120) for (d, e), t in zip(dd, X['t'])]
        # その機体の、この行から60秒以内の発射
        sh = S.groupby(['mid', 'f'])
        def shots60(r):
            try:
                g = sh.get_group((r.mid, r.f))
            except KeyError:
                return 0
            return int(g[(g['t'] >= r.t) & (g['t'] < r.t + 60)]['n'].sum())
        X['shots60'] = [shots60(r) for r in X.itertuples()]
        res = dict(n=int(len(X)), eligible_share=round(float(X['eligible'].mean()), 3), command_if_eligible=round(float(X[X['eligible'] == 1]['lf'].mean()), 3))
        # RNorm の細かい区間（.05刻み）の固定効果＋腕の固定効果のもとで、eligible の効果
        X['strat'] = (X['tg_rn'] // .05).astype(int).astype(str) + '|' + X['var'] + '|' + X['role']
        X['eligible'] = X['eligible'].astype(float)
        for y in ('lf', 'shots60', 'hits', 'launched', 'win', 'score', 'dead120'):
            Xy = X.copy(); Xy[y] = Xy[y].astype(float)
            if y == 'dead120':
                Xy = Xy[Xy['cens120'] == 0]
            r = fe_ols(Xy, y, ['eligible'], 'strat')
            res[y] = dict(**r['eligible'], mean=r['_mean'], n=r['_n'])
        W = X[X['win'] == 1].copy()
        W['hr'] = W['hits'] / W['launched'].where(W['launched'] > 0)
        r = fe_ols(W, 'hr', ['eligible'], 'strat')
        res['won_hit_rate'] = dict(**r['eligible'], mean=r['_mean'], n=r['_n'])
        # 相手の射程の内外で分ける（tg_rne：標的の航跡から自機への RNormE。1以下なら相手の RHead の内側）
        if not lab.startswith('escort') and 'tg_rne' in X.columns:
            res['by_threat'] = {}
            for th, g in (('their_rne<=.5', X[X['tg_rne'] <= .5]), ('their_rne_.5-1', X[(X['tg_rne'] > .5) & (X['tg_rne'] <= 1.)]),
                          ('their_rne>1', X[X['tg_rne'] > 1.])):
                if len(g) < 200:
                    continue
                sub = dict(n=int(len(g)))
                for y in ('dead120', 'win', 'score', 'hits'):
                    gy = g.copy(); gy[y] = gy[y].astype(float)
                    if y == 'dead120':
                        gy = gy[gy['cens120'] == 0]
                    rr = fe_ols(gy, y, ['eligible'], 'strat')
                    sub[y] = dict(**rr['eligible'], mean=rr['_mean'])
                Wg = g[g['win'] == 1].copy(); Wg['hr'] = Wg['hits'] / Wg['launched'].where(Wg['launched'] > 0)
                rr = fe_ols(Wg, 'hr', ['eligible'], 'strat')
                sub['won_hit_rate'] = dict(**rr['eligible'], mean=rr['_mean'])
                res['by_threat'][th] = sub
        out[lab] = res
    return out


# ---------------------------------------------------------------- 7. 回避：機首からの指令の角度（狭い向きの層の中で無作為）
def mws2_analysis():
    M = load('mws')
    M = M[(M['censored60'] == 0)].copy()
    M['rel'] = pd.to_numeric(M['rel0'], errors='coerce')
    M = M[M['turn1'].notna() & M['pitch1'].notna() & M['rel'].notna()].copy()
    wrap = lambda a: (a + 180.) % 360. - 180.
    M['away'] = wrap(M['rel'] + 180.)            # 誘導弾を背にする方位（機首から、右が正）
    M['cmd1'] = wrap(M['away'] + M['turn1'])     # 最初の行の指令の方位（機首から）
    M['abs_cmd1'] = M['cmd1'].abs()
    sgn = np.sign(M['away']).replace(0, 1)
    M['toward_nose'] = -sgn * M['turn1'] / 45.   # 正：機首側へ寄せる（曲がる角度が減る）
    M['awayb'] = (M['away'] // 30).astype(int).astype(str)
    M['altb'] = pd.cut(M['alt0'], [-1e9, 4000, 8000, 1e9], labels=['<4km', '4-8km', '>=8km']).astype(str)
    M['np'] = M['nmws0'].clip(upper=2).astype(str)
    M['tb'] = (M['t0'] // 150).clip(upper=5).astype(str)
    M['strat'] = M['awayb'] + '|' + M['altb'] + '|' + M['np'] + '|' + M['role0'] + '|' + M['tb']
    out = dict(episodes=int(len(M)))
    M['absturn'] = M['turn1'].abs() / 45.
    M['pitchs'] = M['pitch1'] / 45.
    for y in ('dead30', 'dead60', 'dead120'):
        out[f'lpm_{y}'] = fe_ols(M, y, ['toward_nose', 'absturn', 'pitchs'], 'strat')
    # 頑健性：より細かい層（away 15°、高度2km、速さ50m/s、誘導弾数、役割、時刻、腕）
    M['awayf'] = (M['away'] // 15).astype(int).astype(str)
    M['altf'] = (M['alt0'] // 2000).clip(upper=7).astype(int).astype(str)
    M['spdf'] = (M['spd0'] // 50).clip(lower=4, upper=12).astype(int).astype(str)
    M['stratf'] = M['awayf'] + '|' + M['altf'] + '|' + M['spdf'] + '|' + M['np'] + '|' + M['role0'] + '|' + M['tb'] + '|' + M['var']
    out['lpm_dead60_fine_strata'] = fe_ols(M, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'stratf')
    # 向き（awayの大きさ）の層ごとに：機首側へ寄せた（toward>0）・真後ろ（0）・外側（<0）の撃墜率
    tab = {}
    M['abs_away_b'] = pd.cut(M['away'].abs(), [-1, 45, 90, 135, 181], labels=['0-45', '45-90', '90-135', '135-180']).astype(str)
    M['tn_b'] = np.where(M['toward_nose'] > 0.01, 'toward', np.where(M['toward_nose'] < -0.01, 'outward', 'straight'))
    for (a, tnb), g in M.groupby(['abs_away_b', 'tn_b']):
        m, se, n, G = mean_se_cluster(g['dead60'], g['mid'])
        tab[f'away{a}|{tnb}'] = dict(n=n, dead60=round(m, 4), se=round(se, 4))
    out['by_away_x_side'] = tab
    # 最初の3行（3行以上の区間）
    M3 = M[(M['len_rows'] >= 3) & M['turn2'].notna() & M['turn3'].notna()].copy()
    M3['tn3'] = (-np.sign(M3['away']).replace(0, 1) * M3[['turn1', 'turn2', 'turn3']].mean(axis=1)) / 45.
    M3['p3'] = M3[['pitch1', 'pitch2', 'pitch3']].mean(axis=1) / 45.
    out['lpm_first3'] = fe_ols(M3, 'dead60', ['tn3', 'p3'], 'strat')
    out['by_alt'] = {a: fe_ols(g, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat') for a, g in M.groupby('altb')}
    out['by_abs_away'] = {a: fe_ols(g, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat') for a, g in M.groupby('abs_away_b')}
    out['by_role'] = {a: fe_ols(g, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat') for a, g in M.groupby('role0')}
    out['by_var'] = {a: fe_ols(g, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat') for a, g in M.groupby('var') if len(g) > 2000}
    # 前方から来た区間（|away|≥135°＝誘導弾が機首の±45°）の詳細：候補規則ET1の根拠
    F = M[M['away'].abs() >= 135].copy()
    fr = dict(n=int(len(F)), share_of_episodes=round(len(F) / len(M), 3), dead60=round(float(F['dead60'].mean()), 4),
              mean_toward_nose_under_nn=round(float(F['toward_nose'].mean()), 4),
              lpm_dead30=fe_ols(F, 'dead30', ['toward_nose', 'absturn', 'pitchs'], 'strat'),
              lpm_dead60=fe_ols(F, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat'),
              lpm_dead120=fe_ols(F, 'dead120', ['toward_nose', 'absturn', 'pitchs'], 'strat'),
              lpm_dead60_fine=fe_ols(F, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'stratf'))
    F3 = M3[M3['away'].abs() >= 135]
    fr['lpm_first3'] = fe_ols(F3, 'dead60', ['tn3', 'p3'], 'strat')
    # 指令の機首からの角度（=|cmd1|）ごとの撃墜率（偏りを見るための素の表）
    F['tn_val'] = F['toward_nose'].round(3)
    fr['dead60_by_toward'] = {str(k): dict(n=int(len(g)), dead60=round(float(g['dead60'].mean()), 4)) for k, g in F.groupby('tn_val')}
    fr['by_alt'] = {a: fe_ols(g, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat') for a, g in F.groupby('altb')}
    fr['by_role'] = {a: fe_ols(g, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat') for a, g in F.groupby('role0')}
    F['dir'] = (F['mid'] // 100000).astype(int)
    per_dir = {int(a): fe_ols(g, 'dead60', ['toward_nose'], 'strat')['toward_nose'] for a, g in F.groupby('dir') if len(g) > 300}
    fr['by_experiment'] = per_dir
    fr['experiments_negative'] = f"{sum(v['b'] < 0 for v in per_dir.values())}/{len(per_dir)}"
    out['front'] = fr
    # 側方・後方（|away|<135°）
    O = M[M['away'].abs() < 135]
    out['side_rear'] = dict(n=int(len(O)), dead60=round(float(O['dead60'].mean()), 4), mean_toward_nose_under_nn=round(float(O['toward_nose'].mean()), 4),
                            lpm_dead60=fe_ols(O, 'dead60', ['toward_nose', 'absturn', 'pitchs'], 'strat'))
    # pitch：高度8km以上と、側方（|away| 90〜135°）での pitch の値ごとの撃墜率
    pt = {}
    for lab, g in (('alt>=8km', M[M['alt0'] >= 8000]), ('away90-135', M[(M['away'].abs() >= 90) & (M['away'].abs() < 135)]), ('all', M)):
        pt[lab] = {str(int(k)): dict(n=int(len(gg)), dead60=round(float(gg['dead60'].mean()), 4)) for k, gg in g.groupby('pitch1')}
        pt[lab]['lpm_dive'] = fe_ols(g.assign(dive=(g['pitch1'] <= -30).astype(float)), 'dead60', ['dive', 'toward_nose'], 'strat')
    out['pitch_detail'] = pt
    return out


# ---------------------------------------------------------------- 8. 割付の独立性（NNの選択が、比べる層の中で状況に依らないか）
def randcheck():
    from scipy.stats import chi2_contingency
    out = {}
    O = load('opp', usecols=['mid', 'tg_esc', 'tg_rn', 'st'])
    O['rb'] = (O['tg_rn'].clip(-.1, .6) // .1).astype(int)
    tab = pd.crosstab(O['rb'], O['st'])
    chi2, pv, dof, _ = chi2_contingency(tab.values)
    n = tab.values.sum()
    out['threshold_vs_rnorm_bin'] = dict(n=int(n), chi2=round(float(chi2), 1), dof=int(dof), p=float(pv),
                                         cramers_v=round(float(math.sqrt(chi2 / (n * (min(tab.shape) - 1)))), 4),
                                         rows={str(k): [round(float(x), 3) for x in (r / r.sum()).values] for k, r in tab.iterrows()})
    M = load('mws', usecols=['mid', 'rel0', 'turn1', 'pitch1', 'alt0', 'censored60'])
    M = M[M['turn1'].notna() & pd.to_numeric(M['rel0'], errors='coerce').notna()].copy()
    M['away'] = (pd.to_numeric(M['rel0']) + 360.) % 360. - 180.
    M['awayb'] = (M['away'] // 45).astype(int)
    tab = pd.crosstab(M['awayb'], M['turn1'])
    chi2, pv, dof, _ = chi2_contingency(tab.values); n = tab.values.sum()
    out['evasion_turn_vs_away_bin'] = dict(n=int(n), chi2=round(float(chi2), 1), dof=int(dof), p=float(pv),
                                           cramers_v=round(float(math.sqrt(chi2 / (n * (min(tab.shape) - 1)))), 4),
                                           turn_freq_overall={str(k): round(float(v), 3) for k, v in (tab.sum(axis=0) / n).items()})
    M['altb'] = pd.cut(M['alt0'], [-1e9, 4000, 8000, 1e9], labels=['<4km', '4-8km', '>=8km']).astype(str)
    tab = pd.crosstab(M['altb'], M['pitch1'])
    chi2, pv, dof, _ = chi2_contingency(tab.values); n = tab.values.sum()
    out['evasion_pitch_vs_alt'] = dict(n=int(n), chi2=round(float(chi2), 1), dof=int(dof), p=float(pv),
                                       cramers_v=round(float(math.sqrt(chi2 / (n * (min(tab.shape) - 1)))), 4))
    return out


# ---------------------------------------------------------------- 9. 回避の向きと陣営の結果（各機体の最初のMWS区間の、最初の行の選択の合計）
def mws_team(T):
    """各機体の最初のMWS区間（その機体の回避の選択より前に決まる）の、最初の行の選択を陣営試合ごとに合計し、陣営の結果と比べる。
    前方から来た区間（|away|≥135°）とそれ以外、高度8km以上の区間の pitch を分けて合計する。"""
    M = load('mws', usecols=['mid', 'f', 't0', 'rel0', 'alt0', 'turn1', 'pitch1', 'var'])
    M = M[M['turn1'].notna() & pd.to_numeric(M['rel0'], errors='coerce').notna()].copy()
    M = M.sort_values(['mid', 'f', 't0']).groupby(['mid', 'f'], as_index=False).first()
    away = (pd.to_numeric(M['rel0']) + 360.) % 360. - 180.
    tn = -np.sign(away).replace(0, 1) * M['turn1'] / 45.
    front = away.abs() >= 135
    high = M['alt0'] >= 8000
    M['tn_front'] = tn.where(front, 0.); M['tn_other'] = tn.where(~front, 0.)
    M['p_high'] = (M['pitch1'] / 45.).where(high, 0.); M['p_low'] = (M['pitch1'] / 45.).where(~high, 0.)
    M['front'] = front.astype(float); M['high'] = high.astype(float)
    A = M.groupby('mid').agg(n_eps=('tn_front', 'size'), n_front=('front', 'sum'), n_high=('high', 'sum'),
                             tn_front=('tn_front', 'sum'), tn_other=('tn_other', 'sum'), p_high=('p_high', 'sum'), p_low=('p_low', 'sum')).reset_index()
    X = T.merge(A, on='mid', how='inner')
    X['alive'] = X['alive'].astype(float)
    X['strat'] = X['var'] + '|' + X['opp'] + '|' + X['n_eps'].astype(str) + '|' + X['n_front'].astype(int).astype(str) + '|' + X['n_high'].astype(int).astype(str)
    out = dict(team_matches=int(len(X)), mean_first_episodes=round(float(X['n_eps'].mean()), 3), mean_front=round(float(X['n_front'].mean()), 3),
               mean_high=round(float(X['n_high'].mean()), 3))
    for y in ('win', 'score', 'alive'):
        out[y] = fe_ols(X, y, ['tn_front', 'tn_other', 'p_high', 'p_low'], 'strat')
    return out

if __name__ == '__main__':
    T = teams()
    OUT['teams'] = dict(team_matches=int(len(T)), with_hits=int(T['hits'].notna().sum()),
                        shots_match_official=int((T['our_shots'] == T['launched']).sum()),
                        join_ok_rows=int(T['join_ok'].sum()), rows=int(T['rows'].sum()),
                        by_var={v: int(n) for v, n in T['var'].value_counts().items()})
    which = sys.argv[1:] or ['rand', 'randcheck', 'shots', 'opp', 'mws', 'idle', 'firstopp', 'mws2', 'mwsteam']
    if 'rand' in which:
        OUT['randomization'] = randomization()
    if 'shots' in which:
        res, S, T2 = shots_analysis(T)
        OUT['shots'] = res
        OUT['winner'] = winner_rate_effect(T2, S)
    if 'opp' in which:
        OUT['opportunities'] = opp_analysis()
    if 'mws' in which:
        OUT['evasion'] = mws_analysis()
    if 'idle' in which:
        OUT['idle_support'] = idle_analysis()
    if 'firstopp' in which:
        OUT['first_opportunity'] = firstopp_analysis(T)
    if 'mws2' in which:
        OUT['evasion2'] = mws2_analysis()
    if 'randcheck' in which:
        OUT['randcheck'] = randcheck()
    if 'mwsteam' in which:
        OUT['evasion_team'] = mws_team(T)
    name = 'result_' + '_'.join(which) + '.json' if sys.argv[1:] else 'result.json'
    (HERE / name).write_text(json.dumps(OUT, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(OUT, ensure_ascii=False, indent=1)[:20000])
