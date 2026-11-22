"""次の規則案（支援機の既定の位置取り）のための診断（新しい対戦0、判定に使わない）。
D2独立追試のGブロックD2腕（240試合）の合法記録（s1_legal）だけを読む。座標は記録どおり自チーム基準（自陣 x<0）。
- 突破役（S1の strikers）と支援機の距離・前後（x差）の時間変化
- 突破役が試合の途中で記録から消えた（撃墜）時刻と、その直前30秒の最寄り支援機・最寄り相手航跡との距離
- 突破役の生存と試合結果、支援機が突破役の近くにいた試合といない試合の比較（観察の相関、因果ではない）"""
import glob, json, lzma, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


def main():
    files = sorted(glob.glob(str(ROOT / '2026-11-21_d2-confirmation/runs/*/job01/recovered/files/*/matches/*_G_*_D2_normal')))
    series = defaultdict(lambda: defaultdict(list)); matches = []
    for d in files:
        d = Path(d); check = json.loads((d / 'check.json').read_text()); card = json.loads((d / 'card.json').read_text())
        bytime = defaultdict(dict); striker = None; team = None
        for line in lzma.open(d / 's1_legal.jsonl.xz'):
            r = json.loads(line); inp = r['input']; t = inp['t']; team = r['team']
            if r['decision'].get('strikers'):
                striker = striker or r['decision']['strikers'][0]
            bytime[t][r['fighter']] = r
        times = sorted(bytime); end_t = times[-1]
        last_seen = max(t for t in times if any(striker in [f['name'] for f in x['input']['friends']] for x in bytime[t].values()))
        lost = last_seen < end_t - 3
        geo = {}
        for t in times:
            any_r = next(iter(bytime[t].values())); fr = {f['name']: f for f in any_r['input']['friends']}
            if striker not in fr: continue
            sp = fr[striker]['p']; sup = [f for n, f in fr.items() if n != striker]
            ds = [math.dist(f['p'][:2], sp[:2]) / 1000 for f in sup]; dx = [(f['p'][0] - sp[0]) / 1000 for f in sup]
            en = bytime[t].get(striker, any_r)['input']['enemies']
            de = [math.dist(e[0][:2], sp[:2]) / 1000 for e in en]
            g = dict(sup_near=min(ds) if ds else None, sup_dx=dx[ds.index(min(ds))] if ds else None, enemy_near=min(de) if de else None,
                     enemies_30=sum(x < 30 for x in de), sx=sp[0] / 1000, nsup=len(sup))
            geo[t] = g; b = int(t // 60) * 60
            if g['sup_near'] is not None: series['sup_near'][b].append(g['sup_near']); series['sup_dx'][b].append(g['sup_dx'])
            if g['enemy_near'] is not None: series['enemy_near'][b].append(g['enemy_near'])
        pre = [geo[t] for t in geo if last_seen - 30 <= t <= last_seen]
        sc = check['scores'][team]
        m = dict(card=card['card_id'], opponent=card['opponent'], color=card['color'], score=sc, win=sc > .5, end=end_t, end_reason=check['end_reason'],
                 striker_lost=lost, striker_lost_t=last_seen if lost else None, striker_x_at_loss=geo[last_seen]['sx'] if lost else None,
                 pre_sup_near=st.median(g['sup_near'] for g in pre if g['sup_near'] is not None) if lost and pre and any(g['sup_near'] is not None for g in pre) else None,
                 pre_enemy_near=min((g['enemy_near'] for g in pre if g['enemy_near'] is not None), default=None) if lost else None,
                 pre_enemies_30=max((g['enemies_30'] for g in pre), default=None) if lost else None,
                 sup_near_150_250=st.median(geo[t]['sup_near'] for t in geo if 150 <= t <= 250 and geo[t]['sup_near'] is not None) if any(150 <= t <= 250 and geo[t]['sup_near'] is not None for t in geo) else None)
        matches.append(m)
    out = dict(matches=len(matches), source='D2 confirmation G block, D2 arm', series={})
    for k, bins in series.items():
        out['series'][k] = {str(b): dict(n=len(v), median=round(st.median(v), 1), p25=round(q(v, .25), 1), p75=round(q(v, .75), 1)) for b, v in sorted(bins.items()) if len(v) >= 20}
    L = [m for m in matches if m['striker_lost']]; S = [m for m in matches if not m['striker_lost']]
    def summ(ms):
        return dict(n=len(ms), win_rate=round(sum(m['win'] for m in ms) / len(ms), 3) if ms else None, mean_score=round(st.mean(m['score'] for m in ms), 4) if ms else None)
    out['striker_lost'] = summ(L); out['striker_survived'] = summ(S)
    out['at_striker_loss'] = dict(t_median=q([m['striker_lost_t'] for m in L], .5), t_p25=q([m['striker_lost_t'] for m in L], .25), t_p75=q([m['striker_lost_t'] for m in L], .75),
                                  striker_x_km_median=round(q([m['striker_x_at_loss'] for m in L], .5), 1),
                                  nearest_support_km_median_last30s=round(q([m['pre_sup_near'] for m in L if m['pre_sup_near'] is not None], .5), 1),
                                  nearest_support_within_20km=sum(1 for m in L if m['pre_sup_near'] is not None and m['pre_sup_near'] < 20),
                                  nearest_enemy_km_min_last30s_median=round(q([m['pre_enemy_near'] for m in L if m['pre_enemy_near'] is not None], .5), 1),
                                  enemies_within_30km_max_median=q([m['pre_enemies_30'] for m in L if m['pre_enemies_30'] is not None], .5))
    by_loss_win = {}
    for lab, ms in (('lost_and_lost_match', [m for m in L if not m['win']]), ('lost_but_won', [m for m in L if m['win']])):
        by_loss_win[lab] = dict(n=len(ms), t_median=q([m['striker_lost_t'] for m in ms], .5))
    out['loss_split'] = by_loss_win
    W = sorted([m for m in matches if m['sup_near_150_250'] is not None], key=lambda m: m['sup_near_150_250']); h = len(W) // 2
    out['by_support_distance_150_250s'] = dict(closer=dict(mean_km=round(st.mean(m['sup_near_150_250'] for m in W[:h]), 1), **summ(W[:h]), striker_lost=sum(m['striker_lost'] for m in W[:h])),
                                               farther=dict(mean_km=round(st.mean(m['sup_near_150_250'] for m in W[h:]), 1), **summ(W[h:]), striker_lost=sum(m['striker_lost'] for m in W[h:])),
                                               note='observational only; confounded')
    out['by_opponent'] = {o: dict(lost=summ([m for m in L if m['opponent'] == o]), survived=summ([m for m in S if m['opponent'] == o])) for o in ('B26', 'A25')}
    (Path(__file__).parent / 'result.json').write_text(json.dumps(dict(out, per_match=matches), ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'series'}, ensure_ascii=False, indent=1))
    for k in out['series']:
        print(k, {b: x['median'] for b, x in list(out['series'][k].items())})


if __name__ == '__main__':
    main()
