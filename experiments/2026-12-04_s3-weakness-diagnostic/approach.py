"""S3系統の弱さの診断（新しい対戦0、判定に使わない）：突破役が自機MWSを受ける前に、相手の戦闘機の航跡（相手護衛と識別できない航跡）が
どれだけ前から見えていたか（先行時間）と、そのときの距離・高度・接近速度。あわせて、修正案の規則が当たる行の量（見込み）を数える。
- 区間の始まりの高度で high（10km以上）／low（4km未満）に分ける。
- 先行時間：区間の始まりより前180秒の中で、最寄りの護衛でない航跡が R km 以内に初めて入った時刻からの秒数（R＝40・60・80）。
- 規則の当たり：S3(a)の高度保持が当たっている行（s3=1）のうち、護衛でない航跡が R km 以内にある行の割合と、その最初の時刻。
- 相手護衛への到達：突破役が相手護衛の航跡を R km 以内に見た最初の時刻と、相手護衛へ撃った数（残弾の減りと直前の狙い）。
出力 approach.json。"""
import gzip, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path('/private/tmp/claude-501/s/948434886420/scratchpad/s3weak')
ONE_SECOND = {'BMF', 'BMR', 'BMA', 'BenchMark'}


def end_seconds(m):
    sc = m.get('step_count')
    if sc is None: return m['end_t']
    return sc if str(m.get('opponent')) in ONE_SECOND else 3 * sc


def og(o):
    o = str(o)
    if o in ('BMF', 'BMR', 'BMA'): return 'BM(' + o + ')'
    if o in ('HS3', 'HK2'): return 'HS3/HK2'
    if o in ('B26', 'A25'): return 'B26/A25'
    return 'H:' + o


def q(v):
    return [round(x) for x in st.quantiles(v, n=4)] if len(v) >= 4 else sorted(round(x) for x in v)


def main():
    names = sys.argv[1:] or ['v1', 'v2', 'g2x', 'g2c', 's3x', 's3c']
    lead = defaultdict(lambda: defaultdict(list))
    rule = defaultdict(lambda: defaultdict(list))
    reach = defaultdict(lambda: defaultdict(list))
    for n in names:
        p = DATA / f'{n}.jsonl.gz'
        if not p.exists(): continue
        for line in gzip.open(p, 'rt'):
            m = json.loads(line); end_s = end_seconds(m); g = (n, m['arm'], og(m['opponent']))
            first_esc = {40: None, 60: None}; esc_shots = 0; esc_shots_hi = 0
            for name, rows in m['fighters'].items():
                last = m['last_seen'].get(name, rows[-1]['t']); died = last < end_s - 6
                # 規則の当たりの見込み（S3(a)の行）
                hold = [r for r in rows if r['s3']]
                for R, key in ((40, 'n40'), (60, 'n60'), (80, 'n80')):
                    if hold:
                        rule[g][f'hold_rows_with_track_within_{R}km'].append(sum(1 for r in hold if r[key] > 0))
                rule[g]['hold_rows'].append(len(hold))
                # 相手護衛への到達と発射
                for r in rows:
                    if r['striker'] and r['esc']:
                        for R in (40, 60):
                            if r['esc'][0] <= R * 1000 and (first_esc[R] is None or r['t'] < first_esc[R]): first_esc[R] = r['t']
                for a, b in zip(rows, rows[1:]):
                    if a['ammo'] > b['ammo'] and a['tinfo'] and a['tinfo'][3] == 1:
                        esc_shots += a['ammo'] - b['ammo']
                        if a['alt'] >= 10000: esc_shots_hi += a['ammo'] - b['ammo']
                # MWS区間の先行時間
                i = 0
                while i < len(rows):
                    if not rows[i]['mws']: i += 1; continue
                    j = i
                    while j + 1 < len(rows) and rows[j + 1]['mws']: j += 1
                    on = rows[i]; prev = rows[i - 1] if i > 0 else {}
                    if on['striker'] or prev.get('striker', 0):
                        hb = 'high' if on['alt'] >= 10000 else 'low' if on['alt'] < 4000 else None
                        if hb:
                            fatal = 1 if (died and last - rows[j]['t'] <= 6 and last >= on['t']) else 0
                            k = f'{hb}|{"fatal" if fatal else "survived"}'
                            window = [r for r in rows[:i] if r['t'] >= on['t'] - 180]
                            for R, key in ((40, 'n40'), (60, 'n60'), (80, 'n80')):
                                hit = next((r for r in window if r[key] > 0), None)
                                lead[g][f'{k}|lead_{R}km'].append(on['t'] - hit['t'] if hit else None)
                            if prev.get('near'):
                                lead[g][f'{k}|near_before_km'].append(prev['near'][0] / 1000)
                                lead[g][f'{k}|near_before_alt'].append(prev['near'][1])
                                lead[g][f'{k}|near_before_closing'].append(prev['near'][2])
                    i = j + 1
            for R in (40, 60):
                reach[g][f'first_striker_sees_escort_within_{R}km'].append(first_esc[R])
            reach[g]['escort_shots'].append(esc_shots); reach[g]['escort_shots_from_10km_up'].append(esc_shots_hi)
            reach[g]['win'].append(m.get('win'))
    out = dict(lead={}, rule={}, reach={})
    for g, d in sorted(lead.items()):
        for k, v in sorted(d.items()):
            if 'lead_' in k:
                have = [x for x in v if x is not None]
                out['lead']['|'.join(g) + '|' + k] = dict(n=len(v), share_visible=round(len(have) / len(v), 3) if v else None, q=q(have) if have else None)
            else:
                out['lead']['|'.join(g) + '|' + k] = dict(n=len(v), median=round(st.median(v), 1))
    for g, d in sorted(rule.items()):
        tot = sum(d['hold_rows'])
        out['rule']['|'.join(g)] = dict(hold_rows_per_match=round(tot / max(1, len(d['hold_rows']) / 4), 1),
                                        **{k: round(sum(v) / tot, 3) if tot else None for k, v in d.items() if k != 'hold_rows'})
    for g, d in sorted(reach.items()):
        n = len(d['win']); o = {}
        for R in (40, 60):
            v = [x for x in d[f'first_striker_sees_escort_within_{R}km'] if x is not None]
            o[f'share_reach_{R}km'] = round(len(v) / n, 3); o[f'reach_{R}km_t'] = q(v) if v else None
        o['escort_shots_per_match'] = round(st.mean(d['escort_shots']), 2)
        o['escort_shots_from_10km_up_per_match'] = round(st.mean(d['escort_shots_from_10km_up']), 2)
        o['n'] = n
        out['reach']['|'.join(g)] = o
    (HERE / 'approach.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for sec, d in out.items():
        print('==', sec)
        for k, v in d.items(): print(k, v)


if __name__ == '__main__':
    main()
