"""S3系統の弱さの診断（新しい対戦0、判定に使わない）：突破役の「連鎖」を数える。
S1は突破役が落ちると次の機体を突破役にし、S3(a)はその機体も高度12,000mへ上げる。
- 突破役の順番：各機体が初めて突破役（striker=1）になった時刻の順（1番目＝最初の突破役、2番目以降＝引き継ぎ）。
- 順番ごとに：落ちた割合、落ちた高度、高度保持（s3=1）の行、相手護衛へ撃った数（残弾の減りと直前の狙いが相手護衛）、
  相手護衛の航跡を60km以内に見たか。
- 修正案F2（最初の突破役だけ高度を保持）の見込み：2番目以降の高度保持の行の割合と、2番目以降が相手護衛へ撃った数の割合。
- 守り役（G2Hのguard=1の行がある機体）：落ちた割合と高度。
出力 chain.json。"""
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
    if o in ('BMF', 'BMR', 'BMA'): return o
    if o in ('HS3', 'HK2'): return 'HS3/HK2'
    if o in ('B26', 'A25'): return 'B26/A25'
    return 'H:' + o


def ms(v):
    if not v: return None
    return dict(n=len(v), mean=round(st.mean(v), 3), se=round(st.stdev(v) / len(v) ** .5, 3) if len(v) > 1 else None)


def main():
    names = sys.argv[1:] or ['v1', 'v2', 'g2x', 'g2c', 's3x', 's3c']
    G = defaultdict(lambda: defaultdict(list))
    for n in names:
        p = DATA / f'{n}.jsonl.gz'
        if not p.exists(): continue
        for line in gzip.open(p, 'rt'):
            m = json.loads(line); end_s = end_seconds(m); g = (n, str(m['arm']), og(m['opponent']))
            strikers = []
            guard_died = []
            for name, rows in m['fighters'].items():
                last = m['last_seen'].get(name, rows[-1]['t']); died = last < end_s - 6
                st_rows = [r for r in rows if r['striker']]
                if any(r.get('guard') for r in rows):
                    gr = [r for r in rows if r.get('guard')]
                    guard_died.append((1 if died else 0, rows[-1]['alt'] if died else None, sum(r.get('g2', 0) for r in rows)))
                if not st_rows: continue
                esc = 0; esc_hi = 0
                for a, b in zip(rows, rows[1:]):
                    if a['ammo'] > b['ammo'] and a['tinfo'] and a['tinfo'][3] == 1:
                        esc += a['ammo'] - b['ammo']
                        if a['alt'] >= 10000: esc_hi += a['ammo'] - b['ammo']
                reach60 = any(r['striker'] and r['esc'] and r['esc'][0] <= 60000 for r in rows)
                strikers.append(dict(t0=st_rows[0]['t'], died=died, death_t=last if died else None, death_alt=rows[-1]['alt'] if died else None,
                                     hold=sum(r['s3'] for r in rows), esc=esc, esc_hi=esc_hi, reach60=reach60,
                                     striker_at_death=bool(rows[-1]['striker']) if died else None))
            strikers.sort(key=lambda s: s['t0'])
            d = G[g]
            d['n_strikers'].append(len(strikers))
            d['win'].append(m.get('win') if m.get('win') is not None else float('nan'))
            tot_hold = sum(s['hold'] for s in strikers); tot_esc = sum(s['esc'] for s in strikers)
            d['hold_total'].append(tot_hold); d['hold_k2plus'].append(sum(s['hold'] for s in strikers[1:]))
            d['esc_total'].append(tot_esc); d['esc_k2plus'].append(sum(s['esc'] for s in strikers[1:]))
            d['esc_hi_k2plus'].append(sum(s['esc_hi'] for s in strikers[1:]))
            d['reach60_k1'].append(1 if strikers and strikers[0]['reach60'] else 0)
            d['reach60_k2plus_only'].append(1 if strikers and not strikers[0]['reach60'] and any(s['reach60'] for s in strikers[1:]) else 0)
            d['all_strikers_lost'].append(1 if strikers and all(s['died'] for s in strikers) else 0)
            for k, s in enumerate(strikers[:4], 1):
                kk = f'k{k}'
                d[f'{kk}_died'].append(1 if s['died'] else 0)
                if s['died']:
                    d[f'{kk}_death_t'].append(s['death_t']); d[f'{kk}_death_alt'].append(s['death_alt'])
                    d[f'{kk}_died_as_striker'].append(1 if s['striker_at_death'] else 0)
            for k in range(len(strikers) + 1, 5):
                pass
            for gd, galt, g2rows in guard_died:
                d['guard_died'].append(gd); d['guard_hold_rows'].append(g2rows)
                if gd: d['guard_death_alt'].append(galt)
    out = {}
    for g, d in sorted(G.items()):
        o = dict(n=len(d['win']), win=ms([x for x in d['win'] if x == x]), n_strikers=ms(d['n_strikers']),
                 all_strikers_lost=ms(d['all_strikers_lost']))
        for k in range(1, 5):
            kk = f'k{k}'
            if d[f'{kk}_died']:
                o[kk] = dict(n=len(d[f'{kk}_died']), died=ms(d[f'{kk}_died'])['mean'],
                             death_t_median=round(st.median(d[f'{kk}_death_t'])) if d[f'{kk}_death_t'] else None,
                             death_alt_median=round(st.median(d[f'{kk}_death_alt'])) if d[f'{kk}_death_alt'] else None,
                             share_death_alt_ge_8km=round(sum(1 for a in d[f'{kk}_death_alt'] if a >= 8000) / len(d[f'{kk}_death_alt']), 3) if d[f'{kk}_death_alt'] else None)
        th = sum(d['hold_total']); te = sum(d['esc_total'])
        o['hold_rows_per_match'] = round(th / len(d['win']), 1)
        o['share_hold_rows_k2plus'] = round(sum(d['hold_k2plus']) / th, 3) if th else None
        o['escort_shots_per_match'] = round(te / len(d['win']), 3)
        o['share_escort_shots_k2plus'] = round(sum(d['esc_k2plus']) / te, 3) if te else None
        o['escort_shots_from_10km_k2plus_per_match'] = round(sum(d['esc_hi_k2plus']) / len(d['win']), 3)
        o['reach60_by_first_striker'] = ms(d['reach60_k1'])
        o['reach60_only_by_later_striker'] = ms(d['reach60_k2plus_only'])
        if d['guard_died']:
            o['guard'] = dict(n=len(d['guard_died']), died=ms(d['guard_died']), hold_rows_mean=round(st.mean(d['guard_hold_rows']), 1),
                              death_alt_median=round(st.median(d['guard_death_alt'])) if d['guard_death_alt'] else None,
                              share_death_alt_ge_8km=round(sum(1 for a in d['guard_death_alt'] if a >= 8000) / len(d['guard_death_alt']), 3) if d['guard_death_alt'] else None)
        out['|'.join(g)] = o
    (HERE / 'chain.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for k, v in out.items():
        if not any(a in k for a in ('|S3|', '|G2H|', '|S3G|', '|Q1|', '|Q2|', '|L1|')): continue
        print(k, json.dumps(v, ensure_ascii=False))


if __name__ == '__main__':
    main()
