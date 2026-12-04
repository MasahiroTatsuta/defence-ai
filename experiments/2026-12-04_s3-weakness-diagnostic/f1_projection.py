"""修正案F1（接触したら降りる）の見込み（新しい対戦0、判定に使わない）。
条件 C(R, A)：最寄りの「相手護衛と識別できない航跡」（extract.py の near）が R km 以内で、その高度が A m 以上。
（最寄りの1本だけを見るので、最寄りが低く2本目が高い場合は数えない＝当たりの下限の近似。）
1. 当たりの量：S3(a)の高度保持の行（s3=1）のうち C が成り立つ割合と、1試合あたりの行数。
2. 間に合うか：高い位置（10km以上）で始まった突破役の自機MWS区間で、区間の始まりより前180秒の中で C が初めて成り立った時刻からの秒数。
   落ちた区間／生き残った区間で、20秒・30秒以上前に成り立っていた割合。
3. 邪魔をしないか：突破役が高度10km以上から相手護衛へ撃った発射のうち、その行で C が成り立っていた割合（F1なら低い位置から撃つことになりうる）。
4. 上昇の速さの目安：高度保持で +10° の指令が3行以上続いたときの3行目の上昇率（vz）の中央値。
出力 f1_projection.json。"""
import gzip, json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path('/private/tmp/claude-501/s/948434886420/scratchpad/s3weak')
ONE_SECOND = {'BMF', 'BMR', 'BMA', 'BenchMark'}
PITCH_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15]
CONDS = [(60, 0), (80, 0), (60, 6000), (80, 6000)]


def end_seconds(m):
    sc = m.get('step_count')
    if sc is None: return m['end_t']
    return sc if str(m.get('opponent')) in ONE_SECOND else 3 * sc


def og(o):
    o = str(o)
    if o in ('BMF', 'BMR', 'BMA'): return o
    if o in ('HS3', 'HK2'): return 'HS3/HK2'
    if o in ('B26', 'A25'): return 'B26/A25'
    return 'H:' + o


def cond(r, R, A):
    nr = r.get('near')
    return bool(nr) and nr[0] <= R * 1000 and nr[1] >= A


def main():
    names = sys.argv[1:] or ['v1', 'v2', 'g2x', 'g2c', 's3x', 's3c']
    hit = defaultdict(lambda: defaultdict(int)); nmatch = defaultdict(int)
    lead = defaultdict(lambda: defaultdict(list)); shots = defaultdict(lambda: defaultdict(int)); climb = []
    for n in names:
        p = DATA / f'{n}.jsonl.gz'
        if not p.exists(): continue
        for line in gzip.open(p, 'rt'):
            m = json.loads(line); end_s = end_seconds(m); g = (n, str(m['arm']), og(m['opponent']))
            nmatch[g] += 1
            for name, rows in m['fighters'].items():
                last = m['last_seen'].get(name, rows[-1]['t']); died = last < end_s - 6
                for r in rows:
                    if r['s3']:
                        hit[g]['hold'] += 1
                        for R, A in CONDS:
                            if cond(r, R, A): hit[g][f'C{R}_{A}'] += 1
                for a, b in zip(rows, rows[1:]):
                    if a['ammo'] > b['ammo'] and a['tinfo'] and a['tinfo'][3] == 1 and a['striker'] and a['alt'] >= 10000:
                        k = a['ammo'] - b['ammo']; shots[g]['esc_hi'] += k
                        for R, A in CONDS:
                            if cond(a, R, A): shots[g][f'C{R}_{A}'] += k
                for i in range(2, len(rows)):
                    w = rows[i - 2:i + 1]
                    if n in ('g2c', 's3c') and all(x['s3'] and x.get('pitch') == 7 and not x['mws'] for x in w) and w[-1]['alt'] < 10000:
                        climb.append(w[-1]['vz'])
                i = 0
                while i < len(rows):
                    if not rows[i]['mws']: i += 1; continue
                    j = i
                    while j + 1 < len(rows) and rows[j + 1]['mws']: j += 1
                    on = rows[i]; prev = rows[i - 1] if i > 0 else {}
                    if (on['striker'] or prev.get('striker', 0)) and on['alt'] >= 10000:
                        fatal = died and last - rows[j]['t'] <= 6 and last >= on['t']
                        window = [r for r in rows[:i] if r['t'] >= on['t'] - 180]
                        for R, A in CONDS:
                            h = next((r for r in window if cond(r, R, A)), None)
                            lead[g][f'{"fatal" if fatal else "survived"}|C{R}_{A}'].append(on['t'] - h['t'] if h else -1)
                    i = j + 1
    out = dict(rule={}, lead={}, escort_shots={}, climb_vz_plus10deg_median=round(st.median(climb), 1) if climb else None, climb_n=len(climb))
    for g, d in sorted(hit.items()):
        o = dict(hold_rows_per_match=round(d['hold'] / nmatch[g], 1))
        for R, A in CONDS:
            k = f'C{R}_{A}'
            o[k] = dict(share_of_hold_rows=round(d[k] / d['hold'], 3) if d['hold'] else None, rows_per_match=round(d[k] / nmatch[g], 1))
        out['rule']['|'.join(g)] = o
    for g, d in sorted(lead.items()):
        o = {}
        for k, v in sorted(d.items()):
            o[k] = dict(n=len(v), share_ge20s=round(sum(1 for x in v if x >= 20) / len(v), 3), share_ge30s=round(sum(1 for x in v if x >= 30) / len(v), 3),
                        lead_median=st.median([x for x in v if x >= 0]) if any(x >= 0 for x in v) else None)
        out['lead']['|'.join(g)] = o
    for g, d in sorted(shots.items()):
        out['escort_shots']['|'.join(g)] = dict(esc_hi_per_match=round(d['esc_hi'] / nmatch[g], 3),
                                               **{f'share_C{R}_{A}': (round(d[f'C{R}_{A}'] / d['esc_hi'], 3) if d['esc_hi'] else None) for R, A in CONDS})
    (HERE / 'f1_projection.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print('climb vz(+10deg, 3rd row, <10km):', out['climb_vz_plus10deg_median'], 'n', out['climb_n'])
    for sec in ('rule', 'lead', 'escort_shots'):
        print('==', sec)
        for k, v in out[sec].items():
            if any(a in k for a in ('|S3|', '|G2H|', '|S3G|')): print(k, json.dumps(v, ensure_ascii=False))


if __name__ == '__main__':
    main()
