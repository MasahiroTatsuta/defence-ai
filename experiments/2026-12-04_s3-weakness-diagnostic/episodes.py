"""S3系統の弱さの診断（新しい対戦0、判定に使わない）：losses.py の詳細（losses_detail.jsonl.gz）から、
(1) 自機MWSの区間が「落ちて終わる」割合を、区間の始まりの高度・役割（突破役／守り役／その他）・腕・相手で分ける、
(2) 突破役が落ちた状況（落ちる前60秒のMWSの有無、高度、最寄りの相手の航跡）、
(3) 高い位置でのMWS区間の上下の指令（NNの乱択のまま）と結末、を数える。出力 episodes.json。"""
import gzip, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path('/private/tmp/claude-501/s/948434886420/scratchpad/s3weak')


def ab(a):
    return '<4km' if a < 4000 else '4-8km' if a < 8000 else '8-11km' if a < 11000 else '>=11km'


def opp_group(o):
    o = str(o)
    if o in ('BMF', 'BMR', 'BMA', 'BenchMark'): return o
    if o in ('HS3', 'HK2'): return 'HS3/HK2'
    if o in ('B26', 'A25'): return 'B26/A25'
    return o


def rate(f, n):
    return dict(n=n, fatal=f, p=round(f / n, 3) if n else None, se=round(math.sqrt(f / n * (1 - f / n) / n), 3) if n else None)


def main():
    names = sys.argv[1:]
    E = defaultdict(lambda: [0, 0])          # (arm_group, opp, role, altbin) -> [fatal, n]
    D = defaultdict(list)                     # striker deaths
    P = defaultdict(lambda: [0, 0])           # high-altitude episode pitch -> outcome
    ONSET = defaultdict(list)
    for line in gzip.open(DATA / 'losses_detail.jsonl.gz', 'rt'):
        a = json.loads(line)
        if names and a['dataset'] not in names: continue
        og = opp_group(a['opp'])
        arm = a['arm']
        for name, f in a['fighters'].items():
            for e in f['eps']:
                role = 'striker' if e['striker'] else ('guard' if e['guard'] else 'other')
                k = (a['dataset'], arm, og, role, ab(e['alt0']))
                E[k][1] += 1; E[k][0] += 1 if e['fatal'] else 0
                if e['near0']:
                    ONSET[(a['dataset'], arm, og, role, 'high' if e['alt0'] >= 8000 else 'low')].append(
                        (e['near0'][0], e['near0'][1], e['near0'][2], 1 if e['fatal'] else 0))
                if e['alt0'] >= 8000 and e['pitch_mean'] is not None:
                    pb = 'dive<=-20' if e['pitch_mean'] <= -20 else 'mid(-20,-5]' if e['pitch_mean'] <= -5 else 'level/climb>-5'
                    P[(a['dataset'], arm, og, pb)][1] += 1; P[(a['dataset'], arm, og, pb)][0] += 1 if e['fatal'] else 0
            if f['died'] and f['striker_at_end']:
                d = f['death']
                D[(a['dataset'], arm, og)].append(dict(t=d['t'], alt=d['alt'], alt_max_60s=d['alt_max_60s'], mws_rows_60s=d['mws_rows_60s'],
                                                     s3_rows_60s=d['s3_rows_60s'], x=d['x'], near=d['near_last'], ammo=d['ammo'],
                                                     n60=d['n60']))
    out = dict(mws_episode_fatality={}, striker_deaths={}, high_episode_pitch={}, onset_geometry={})
    for k, (fa, n) in sorted(E.items()):
        out['mws_episode_fatality']['|'.join(map(str, k))] = rate(fa, n)
    for k, v in sorted(D.items()):
        med = lambda xs: round(st.median(xs)) if xs else None
        out['striker_deaths']['|'.join(map(str, k))] = dict(
            n=len(v), t_median=med([x['t'] for x in v]), alt_at_death_median=med([x['alt'] for x in v]),
            alt_max_60s_median=med([x['alt_max_60s'] for x in v]),
            share_no_mws_in_60s=round(sum(1 for x in v if x['mws_rows_60s'] == 0) / len(v), 3),
            share_hold_in_60s=round(sum(1 for x in v if x['s3_rows_60s'] > 0) / len(v), 3),
            x_median_km=round(st.median([x['x'] for x in v]) / 1000, 1),
            ammo_median=st.median([x['ammo'] for x in v]),
            nearest_track_km_median=med([x['near'][0] / 1000 for x in v if x['near']]),
            nearest_track_alt_median=med([x['near'][1] for x in v if x['near']]))
    for k, (fa, n) in sorted(P.items()):
        out['high_episode_pitch']['|'.join(map(str, k))] = rate(fa, n)
    for k, v in sorted(ONSET.items()):
        out['onset_geometry']['|'.join(map(str, k))] = dict(
            n=len(v), nearest_km_median=round(st.median([x[0] for x in v]) / 1000, 1),
            nearest_alt_median=round(st.median([x[1] for x in v])), closing_median=round(st.median([x[2] for x in v])),
            fatal_share=round(sum(x[3] for x in v) / len(v), 3))
    (HERE / ('episodes' + ('_' + '_'.join(names) if names else '') + '.json')).write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for sec in out:
        print('==', sec)
        for k, v in out[sec].items(): print(k, v)


if __name__ == '__main__':
    main()
