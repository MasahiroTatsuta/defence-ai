"""S3系統の弱さの診断（新しい対戦0、判定に使わない）：自機MWSの区間の「最初の行」の上下・左右の指令（自機MWS中はどの規則も差し替えないので、
NNのほぼ一様な乱択のまま＝自然の無作為化）と、その区間で落ちたかを、区間の始まりの高度で分けて数える。
最初の行だけを使うのは、区間の平均を使うと短い区間（落ちて終わることが多い）ほど極端な値になる偏りを避けるため。
あわせて、区間の始まりから落ちるまでの時間の分布と、最初の行の後の実際の上下の速さ（vz）を出す。出力 evasion_natural.json。"""
import gzip, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path('/private/tmp/claude-501/s/948434886420/scratchpad/s3weak')
PITCH_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15]
TURN_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15, 30, 45]
ONE_SECOND = {'BMF', 'BMR', 'BMA', 'BenchMark'}


def end_seconds(m):
    sc = m.get('step_count')
    if sc is None: return m['end_t']
    return sc if str(m.get('opponent')) in ONE_SECOND else 3 * sc


def opp_group(o):
    o = str(o)
    if o in ('BMF', 'BMR', 'BMA', 'BenchMark'): return 'BM'
    if o in ('HS3', 'HK2'): return 'HS3/HK2'
    if o in ('B26', 'A25'): return 'B26/A25'
    return 'H(mirror)'


def rate(v):
    n = len(v); f = sum(v)
    return dict(n=n, fatal=f, p=round(f / n, 3) if n else None, se=round(math.sqrt(f / n * (1 - f / n) / n), 3) if n else None)


def main():
    names = sys.argv[1:] or ['v1', 'v2', 'g2x', 'g2c', 's3x', 's3c']
    byp = defaultdict(list); byt = defaultdict(list); ttd = defaultdict(list); vz = defaultdict(list); first_row_death = defaultdict(list)
    for n in names:
        p = DATA / f'{n}.jsonl.gz'
        if not p.exists(): continue
        for line in gzip.open(p, 'rt'):
            m = json.loads(line); end_s = end_seconds(m); og = opp_group(m['opponent'])
            for name, rows in m['fighters'].items():
                last = m['last_seen'].get(name, rows[-1]['t']); died = last < end_s - 6
                i = 0
                while i < len(rows):
                    if not rows[i]['mws']: i += 1; continue
                    j = i
                    while j + 1 < len(rows) and rows[j + 1]['mws']: j += 1
                    on = rows[i]; prev = rows[i - 1] if i > 0 else {}
                    striker = on['striker'] or prev.get('striker', 0)
                    fatal = 1 if (died and last - rows[j]['t'] <= 6 and last >= on['t']) else 0
                    hb = 'high>=10km' if on['alt'] >= 10000 else 'mid4-10km' if on['alt'] >= 4000 else 'low<4km'
                    role = 'striker' if striker else 'other'
                    if on.get('pitch') is not None and 0 <= on['pitch'] < 9:
                        pd = PITCH_DEG[on['pitch']]
                        pb = 'dive(-45,-30)' if pd <= -30 else 'down(-15..-5)' if pd < 0 else 'level/up(0..15)'
                        byp[(role, hb, og, pb)].append(fatal); byp[(role, hb, 'ALL', pb)].append(fatal)
                    if on.get('turn') is not None and 0 <= on['turn'] < 11:
                        td = abs(TURN_DEG[on['turn']])
                        tb = 'away(0..5)' if td <= 5 else 'off(10..15)' if td <= 15 else 'wide(30..45)'
                        byt[(role, hb, og, tb)].append(fatal); byt[(role, hb, 'ALL', tb)].append(fatal)
                    if fatal:
                        ttd[(role, hb)].append(last - on['t'])
                        first_row_death[(role, hb)].append(1 if last - on['t'] <= 3 else 0)
                    if j > i and on.get('pitch') is not None:
                        vz[(role, hb, PITCH_DEG[on['pitch']])].append(rows[i + 1]['vz'])
                    i = j + 1
    out = dict(pitch_first={'|'.join(k): rate(v) for k, v in sorted(byp.items())},
               turn_first={'|'.join(k): rate(v) for k, v in sorted(byt.items())},
               time_onset_to_death={'|'.join(k): dict(n=len(v), q=[round(x) for x in st.quantiles(v, n=4)] if len(v) >= 4 else sorted(v))
                                    for k, v in sorted(ttd.items())},
               share_death_within_3s={'|'.join(k): round(st.mean(v), 3) for k, v in sorted(first_row_death.items())},
               vz_next_row_by_first_pitch={f'{k[0]}|{k[1]}|{k[2]}': round(st.median(v), 1) for k, v in sorted(vz.items()) if len(v) >= 5})
    (HERE / 'evasion_natural.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for sec, d in out.items():
        print('==', sec)
        for k, v in d.items():
            if sec in ('pitch_first', 'turn_first') and not k.startswith('striker|high') and '|ALL|' not in k: continue
            print(k, v)


if __name__ == '__main__':
    main()
