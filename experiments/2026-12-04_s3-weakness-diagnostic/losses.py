"""S3系統の弱さの診断（新しい対戦0、判定に使わない）：extract.py の縮めたtraceから、こちらの戦闘機の喪失と、自機MWSの区間（回避）の結末を数える。
- 試合の終わりの時刻：1秒ごとの相手（BMF・BMR・BMA・BenchMark）は step_count＝秒、ほかは step_count×3秒。
- 喪失：味方の一覧に最後に現れた時刻（last_seen）が試合の終わりより6秒以上前なら、その機体はその時刻〜+3秒に落ちたとみなす。
- 役割：落ちる直前の行で、自機がS1の突破役（strikers）なら「突破役の喪失」。
- 自機MWSの区間：同じ機体の連続した own_mws の行。区間の始まりから、終わり＋6秒までに落ちたら「その区間で落ちた」。
出力 losses.json と標準出力の表。"""
import gzip, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path('/private/tmp/claude-501/s/948434886420/scratchpad/s3weak')
ONE_SECOND = {'BMF', 'BMR', 'BMA', 'BenchMark', 'BM', 'BenchMark_Red', 'BenchMark_Blue'}
PITCH_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15]
TURN_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15, 30, 45]


def load(names):
    for n in names:
        p = DATA / f'{n}.jsonl.gz'
        if not p.exists(): continue
        with gzip.open(p, 'rt') as fh:
            for line in fh:
                yield json.loads(line)


def end_seconds(m):
    sc = m.get('step_count')
    if sc is None: return m['end_t']
    opp = str(m.get('opponent'))
    return sc if (opp in ONE_SECOND or opp.startswith('BM') or 'BenchMark' in opp) else 3 * sc


def alt_bin(a):
    return '<4km' if a < 4000 else '4-8km' if a < 8000 else '8-11km' if a < 11000 else '>=11km'


def episodes(rows):
    eps = []; cur = None
    for r in rows:
        if r['mws']:
            if cur is None: cur = [r]
            else: cur.append(r)
        else:
            if cur: eps.append(cur); cur = None
    if cur: eps.append(cur)
    return eps


def analyse_match(m):
    end_s = end_seconds(m)
    out = dict(card=m['card_id'], dataset=m['dataset'], arm=m['arm'], opp=m['opponent'], color=m['color'], block=m['block'],
               seed=m['seed'], win=m.get('win'), score=m.get('own_score'), end_s=end_s, fighters={})
    first_striker_loss = None
    for name, rows in m['fighters'].items():
        last = m['last_seen'].get(name, rows[-1]['t'])
        died = last < end_s - 6
        lr = rows[-1]
        f = dict(died=died, death_t=last if died else None, striker_at_end=lr['striker'], was_striker=any(r['striker'] for r in rows),
                 striker_rows=sum(r['striker'] for r in rows), guard_rows=sum(r.get('guard', 0) for r in rows),
                 ammo0=rows[0]['ammo'], ammo_end=lr['ammo'])
        # 発射（残弾の減り）と、直前の行の狙い
        shots = []
        for a, b in zip(rows, rows[1:]):
            k = a['ammo'] - b['ammo']
            if k > 0:
                shots.append(dict(t=b['t'], n=k, alt=a['alt'], striker=a['striker'], tinfo=a['tinfo'], mws=a['mws']))
        f['shots'] = shots
        # MWS区間
        eps = []
        for e in episodes(rows):
            on, last_r = e[0], e[-1]
            idx = rows.index(on)
            before = rows[idx - 1] if idx > 0 else None
            fatal = died and last - last_r['t'] <= 6 and last >= on['t']
            pitch = [PITCH_DEG[r['pitch']] for r in e if r.get('pitch') is not None and 0 <= r['pitch'] < 9]
            turn = [TURN_DEG[r['turn']] for r in e if r.get('turn') is not None and 0 <= r['turn'] < 11]
            eps.append(dict(t0=on['t'], t1=last_r['t'], dur=last_r['t'] - on['t'] + 3, alt0=on['alt'], spd0=on['spd'],
                            alt1=last_r['alt'], dalt=last_r['alt'] - on['alt'], striker=on['striker'] or (before or {}).get('striker', 0),
                            guard=(before or {}).get('guard', 0), hold_before=(before or {}).get('s3', 0) or (before or {}).get('g2', 0),
                            mode_before=(before or {}).get('mode'), near0=on['near'], near_before=(before or {}).get('near'),
                            pitch_mean=st.mean(pitch) if pitch else None, pitch_first=pitch[0] if pitch else None,
                            turn_abs_mean=st.mean(abs(x) for x in turn) if turn else None,
                            fatal=fatal, ammo=on['ammo']))
        f['eps'] = eps
        if died:
            # 落ちる前の60秒の様子
            pre = [r for r in rows if r['t'] >= last - 60]
            f['death'] = dict(t=last, x=lr['x'], y=lr['y'], alt=lr['alt'], spd=lr['spd'], mws_last=lr['mws'], mode_last=lr['mode'],
                              near_last=lr['near'], n60=lr['n60'], n40=lr['n40'], ammo=lr['ammo'],
                              s3_rows_60s=sum(r['s3'] for r in pre), mws_rows_60s=sum(r['mws'] for r in pre),
                              alt_max_60s=max(r['alt'] for r in pre))
            if f['striker_at_end'] and (first_striker_loss is None or last < first_striker_loss): first_striker_loss = last
        out['fighters'][name] = f
    out['first_striker_loss'] = first_striker_loss
    return out


def summarize(matches):
    g = defaultdict(lambda: defaultdict(list))
    for a in matches:
        k = (a['dataset'], a['arm'], a['opp'])
        fs = a['fighters'].values()
        g[k]['win'].append(a['win'] if a['win'] is not None else float('nan'))
        g[k]['striker_loss'].append(sum(1 for f in fs if f['died'] and f['striker_at_end']))
        g[k]['other_loss'].append(sum(1 for f in fs if f['died'] and not f['striker_at_end']))
        g[k]['n_strikers'].append(sum(1 for f in fs if f['was_striker']))
        if a['first_striker_loss'] is not None: g[k]['first_striker_loss_t'].append(a['first_striker_loss'])
    rows = []
    for k, v in sorted(g.items()):
        n = len(v['win'])
        ms = lambda x: (round(st.mean(x), 3), round(st.stdev(x) / len(x) ** .5, 3) if len(x) > 1 else None)
        rows.append(dict(dataset=k[0], arm=k[1], opp=k[2], n=n, win=ms(v['win']), striker_loss=ms(v['striker_loss']),
                         other_loss=ms(v['other_loss']), n_strikers=ms(v['n_strikers']),
                         first_striker_loss_median=st.median(v['first_striker_loss_t']) if v['first_striker_loss_t'] else None,
                         share_first_striker_lost=round(len(v['first_striker_loss_t']) / n, 3)))
    return rows


def main():
    names = sys.argv[1:] or ['v1', 'v2', 'zip7', 'g2x', 'g2c', 's3x', 's3c']
    res = [analyse_match(m) for m in load(names)]
    with gzip.open(DATA / 'losses_detail.jsonl.gz', 'wt') as fh:
        for a in res: fh.write(json.dumps(a, separators=(',', ':')) + '\n')
    table = summarize(res)
    (HERE / 'losses_by_arm.json').write_text(json.dumps(table, indent=1, ensure_ascii=False) + '\n')
    for r in table:
        print(f"{r['dataset']:5s} {str(r['arm']):5s} {str(r['opp']):6s} n={r['n']:3d} win={r['win'][0]:.3f} "
              f"strikerLoss={r['striker_loss'][0]:.2f}±{r['striker_loss'][1]} otherLoss={r['other_loss'][0]:.2f} "
              f"nStrikers={r['n_strikers'][0]:.2f} firstLossMed={r['first_striker_loss_median']} shareFirstLost={r['share_first_striker_lost']}")


if __name__ == '__main__':
    main()
