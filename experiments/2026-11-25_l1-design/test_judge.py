"""judge.py の検査（stdlibのみ）：t臨界値の独立再計算、判定の各分岐、欠損・重複・不正値の拒否。"""
import math
import random
import judge


def t_cdf(t, df):
    """Student tの累積分布（正則化不完全ベータ関数、連分数）。judgeの定数の照合専用。"""
    x = df / (df + t * t)
    a, b = df / 2.0, 0.5

    def betacf(a, b, x):
        qab, qap, qam = a + b, a + 1.0, a - 1.0
        c, d = 1.0, 1.0 - qab * x / qap
        d = 1.0 / d
        h = d
        for m in range(1, 300):
            m2 = 2 * m
            aa = m * (b - m) * x / ((qam + m2) * (a + m2))
            d = 1.0 + aa * d; c = 1.0 + aa / c; d = 1.0 / d; h *= d * c
            aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
            d = 1.0 + aa * d; c = 1.0 + aa / c; d = 1.0 / d; de = d * c; h *= de
            if abs(de - 1.0) < 1e-15:
                break
        return h
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1.0 - x))
    ib = front * betacf(a, b, x) / a if x < (a + 1.0) / (a + b + 2.0) else 1.0 - front * betacf(b, a, 1.0 - x) / b
    return 1.0 - 0.5 * ib if t > 0 else 0.5 * ib


def t_ppf(p, df):
    lo, hi = 0.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < p else (lo, mid)
    return (lo + hi) / 2


def records(n, effect=0.0, hr_effect=0.1, noise=0.06, seed=1, drop=None, sub_shift=None):
    rng = random.Random(seed)
    out = []
    for u in range(n):
        s, w = 1000 + u, 5000 + u
        base = rng.gauss(0.6, 0.1)
        for o in judge.G_OPPONENTS:
            for c in judge.COLORS:
                shift = (sub_shift or {}).get(o, 0.0) + (sub_shift or {}).get(c, 0.0)
                e = rng.gauss(0, noise)
                out.append(dict(block='G', unit=u, slot='S', seed=s, opponent=o, color=c, variant='Q1', score=base, hit_rate=0.25))
                out.append(dict(block='G', unit=u, slot='S', seed=s, opponent=o, color=c, variant='L1', score=base + effect + shift + e,
                                hit_rate=0.25 + hr_effect + rng.gauss(0, 0.05)))
        for slot, seed_value in (('S', s), ('U', w)):
            for c in judge.COLORS:
                shift = (sub_shift or {}).get('H', 0.0) + (sub_shift or {}).get(c, 0.0)
                out.append(dict(block='H', unit=u, slot=slot, seed=seed_value, opponent='Q1', color=c, variant='L1',
                                score=0.5 + effect + shift + rng.gauss(0, noise), hit_rate=0.3 + hr_effect, opponent_hit_rate=0.3))
    if drop is not None:
        out.pop(drop)
    return out


def exact(n, mean, spread):
    """unitごとの8値をすべて m_u にする（m_u は mean±spread を交互）。部分群も同じ分布になる。"""
    out = []
    for u in range(n):
        m = mean + (spread if u % 2 == 0 else -spread) if u < n - (n % 2) else mean
        s, w = 1000 + u, 5000 + u
        for o in judge.G_OPPONENTS:
            for c in judge.COLORS:
                out.append(dict(block='G', unit=u, slot='S', seed=s, opponent=o, color=c, variant='Q1', score=0.6, hit_rate=0.25))
                out.append(dict(block='G', unit=u, slot='S', seed=s, opponent=o, color=c, variant='L1', score=0.6 + m, hit_rate=0.35 + 0.01 * (u % 3)))
        for slot, seed_value in (('S', s), ('U', w)):
            for c in judge.COLORS:
                out.append(dict(block='H', unit=u, slot=slot, seed=seed_value, opponent='Q1', color=c, variant='L1', score=0.5 + m,
                                hit_rate=0.4 + 0.01 * (u % 3), opponent_hit_rate=0.3))
    return out


def raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def main():
    n = 0
    for df, value in judge.T_975.items():
        assert abs(t_ppf(0.975, df) - value) < 5e-4, (df, t_ppf(0.975, df), value); n += 1
    assert abs(t_ppf(0.975, 19) - 2.0930) < 5e-4 and abs(t_ppf(0.975, 89) - 1.9870) < 5e-4; n += 2   # S2で使った値とも一致
    # 明らかな改善 → superior。0付近 → noninferior。明らかな悪化 → stop
    assert judge.judge_stage(records(45, effect=0.05), 'exploration', 60.0, 20000.0)['verdict'] == 'superior'; n += 1
    r = judge.judge_stage(records(45, effect=0.0, noise=0.0), 'exploration', 60.0, 20000.0)
    assert r['verdict'] == 'noninferior' and not r['superior'] and r['lower_95'] >= -judge.MARGIN, r; n += 1
    # 許容幅の内側の小さな悪化（平均−0.005、SE約0.006）は非劣性、許容幅を超える悪化（平均−0.03）は不成立
    r = judge.judge_stage(exact(45, -0.005, 0.04), 'exploration', 60.0, 20000.0)
    assert r['verdict'] == 'noninferior' and -judge.MARGIN <= r['lower_95'] < 0 and all(r['guard_ok'].values()), (r['M'], r['lower_95']); n += 1
    r = judge.judge_stage(exact(45, -0.03, 0.04), 'exploration', 60.0, 20000.0)
    assert r['verdict'] == 'stop_L1' and r['lower_95'] < -judge.MARGIN; n += 1
    assert judge.judge_stage(records(45, effect=-0.05), 'exploration', 60.0, 20000.0)['verdict'] == 'stop_L1'; n += 1
    # 仕組みが働いていなければ（L1の差し替えが1試合あたり10行未満、または守りの位置の距離の中央値が30km超）どちらも不成立。命中率の差Kは判定に使わない
    r = judge.judge_stage(records(45, effect=0.05), 'exploration', 9.99, 20000.0)
    assert not r['mechanism_ok'] and not r['mechanism_rows_ok'] and r['mechanism_station_ok'] and r['verdict'] == 'stop_L1', r; n += 1
    r = judge.judge_stage(records(45, effect=0.05), 'exploration', 60.0, 30000.01)
    assert not r['mechanism_ok'] and r['mechanism_rows_ok'] and not r['mechanism_station_ok'] and r['verdict'] == 'stop_L1', r; n += 1
    r = judge.judge_stage(records(45, effect=0.0, noise=0.0), 'exploration', 60.0, 95000.0)
    assert r['verdict'] == 'stop_L1' and r['lower_95'] >= -judge.MARGIN, r; n += 1
    r = judge.judge_stage(records(45, effect=0.05), 'exploration', 10.0, 30000.0)
    assert r['mechanism_ok'] and r['verdict'] == 'superior', r; n += 1
    r = judge.judge_stage(records(45, effect=0.05, hr_effect=-0.05, seed=4), 'exploration', 15.0, 20000.0)
    assert r['mechanism_ok'] and r['verdict'] == 'superior' and r['K_diagnostic']['mean'] < 0, r; n += 1
    assert raises(lambda: judge.judge_stage(records(45), 'exploration', math.nan, 20000.0)); n += 1
    assert raises(lambda: judge.judge_stage(records(45), 'exploration', math.inf, 20000.0)); n += 1
    assert raises(lambda: judge.judge_stage(records(45), 'exploration', None, 20000.0)); n += 1
    assert raises(lambda: judge.judge_stage(records(45), 'exploration', True, 20000.0)); n += 1
    for bad in (math.nan, math.inf, None, True):
        assert raises(lambda: judge.judge_stage(records(45), 'exploration', 60.0, bad)); n += 1
    # 部分群の歯止め：B26だけ大きく悪化、Blueだけ悪化
    r = judge.judge_stage(records(45, effect=0.03, sub_shift=dict(B26=-0.2)), 'exploration', 60.0, 20000.0)
    assert not r['guard_ok']['B26'] and r['verdict'] == 'stop_L1', r['guards']['B26']; n += 1
    r = judge.judge_stage(records(45, effect=0.03, sub_shift=dict(Blue=-0.2)), 'exploration', 60.0, 20000.0)
    assert not r['guard_ok']['Blue'] and r['verdict'] == 'stop_L1'; n += 1
    # 追試は60 unit
    assert judge.judge_stage(records(60, effect=0.05), 'confirmation', 60.0, 20000.0)['verdict'] == 'superior'; n += 1
    assert raises(lambda: judge.judge_stage(records(45), 'confirmation', 60.0, 20000.0)); n += 1
    # 欠損・重複・不正値・seedの使い回しを拒否
    assert raises(lambda: judge.judge_stage(records(45, drop=7), 'exploration', 60.0, 20000.0)); n += 1
    rec = records(45); rec.append(dict(rec[0]))
    assert raises(lambda: judge.judge_stage(rec, 'exploration', 60.0, 20000.0)); n += 1
    rec = records(45); rec[3]['score'] = math.nan
    assert raises(lambda: judge.judge_stage(rec, 'exploration', 60.0, 20000.0)); n += 1
    rec = records(45); rec[0]['score'] = True
    assert raises(lambda: judge.judge_stage(rec, 'exploration', 60.0, 20000.0)); n += 1
    rec = records(45)
    for x in rec:
        if x['unit'] == 1:
            x['seed'] = {'S': 1000, 'U': 5000}[x['slot']]   # unit 0 と同じseed
    assert raises(lambda: judge.judge_stage(rec, 'exploration', 60.0, 20000.0)); n += 1
    rec = records(45); rec[0]['variant'] = 'N1'
    assert raises(lambda: judge.judge_stage(rec, 'exploration', 60.0, 20000.0)); n += 1
    rec = [x for x in records(45) if x['block'] == 'G']
    assert raises(lambda: judge.judge_stage(rec, 'exploration', 60.0, 20000.0)); n += 1
    # 単位の値：G4組の差とH4戦の（得点−0.5）の平均
    rec = records(45, noise=0.0, effect=0.01)
    t = judge.unit_table(rec, 45)
    assert all(abs(x['M'] - 0.01) < 1e-12 for x in t); n += 1
    # 最終ラベルは弱いほう
    assert judge.final_label('superior', 'superior') == 'superior' and judge.final_label('superior', 'noninferior') == 'noninferior'
    assert judge.final_label('noninferior', 'superior') == 'noninferior' and judge.final_label('noninferior', 'stop_L1') == 'stop_L1'
    assert raises(lambda: judge.final_label('superior', 'S2a')); n += 4
    print('judge checks passed:', n)


if __name__ == '__main__':
    main()
