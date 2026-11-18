"""F1 native10の合否（experiments/2026-11-18_f1-design/design.md 3-2、初回POST前に固定）。全10戦の受理後に実行する。
- 1・2：全10戦が全回収・Host独立検査（verify.py：公式制限・S1の役・F1の取り消し規則の全行再計算）に合格して受理されていること
        （受理＝all_raw_independently_verified。ここで受理票を読み直して確かめる）。加えて、F1の評価が例外（invalid）になった行が0。
- 3：F1の6戦で target を0にした回数の合計が5以上。
すべて満たせば explore（探索540へ）、そうでなければ review_required（原因を直してnativeをやり直す）。
発射数・命中数・命中率（F1と基準S1aの同じ相手・同じ色）は記録するが判定に使わない。"""
import json
from common import HERE,read,save,sha


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists()
    rows=[]
    for job in plan['jobs']:
        rep=read(HERE/'accepted'/(job['id']+'.json'));assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])
        for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
            assert check['status']=='passed' and check['card']==card and probe['status']=='passed' and probe['F1_rules'] is not None
            d=read(__import__('pathlib').Path(rep['output_root'])/'matches'/card['card_id']/'0/validation_results.json')['details']['0']['diagnostics']
            own=card['color'];opp='Blue' if own=='Red' else 'Red'
            rows.append(dict(card=card,score=check['scores'][own],end_reason=check['end_reason'],launched=d['launched_missiles'][own],hits=d['hit_counts'][own],
                             hit_rate=d['hit_rates'][own],opponent_launched=d['launched_missiles'][opp],opponent_hits=d['hit_counts'][opp],spent_time=d['spent_time'],
                             F1_rules=probe['F1_rules'],max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(rows)==10
    f1=[r for r in rows if r['card']['variant']=='F1']
    invalid=sum(r['F1_rules']['invalid'] for r in f1);vetoed=sum(r['F1_rules']['vetoed'] for r in f1)
    cond2=invalid==0;cond3=vetoed>=5
    verdict='explore' if cond2 and cond3 else 'review_required'
    pairs=[]
    for r in f1:
        base=[x for x in rows if x['card']['variant']=='S1a' and x['card']['opponent']==r['card']['opponent'] and x['card']['color']==r['card']['color']]
        pairs.append(dict(opponent=r['card']['opponent'],color=r['card']['color'],F1=dict(score=r['score'],launched=r['launched'],hits=r['hits'],hit_rate=r['hit_rate']),
                          S1a=dict(score=base[0]['score'],launched=base[0]['launched'],hits=base[0]['hits'],hit_rate=base[0]['hit_rate']) if base else None,
                          opponent_side=dict(launched=r['opponent_launched'],hits=r['opponent_hits'])))
    keys=('rows','candidates','exempt','no_target','vetoed','vetoed_by_striker','vetoed_by_support','invalid','inflight_listed','same_listed')
    totals={k:sum(r['F1_rules'][k] for r in f1) for k in keys}
    dist=[r['F1_rules']['max_same_target_distance_m'] for r in f1 if r['F1_rules']['max_same_target_distance_m'] is not None]
    out=dict(status='analyzed',verdict=verdict,conditions=dict(all_10_accepted=True,F1_invalid_rows=invalid,F1_invalid_zero=cond2,F1_vetoes_total=vetoed,F1_vetoes_at_least_5=cond3),
             F1_rule_totals=totals,max_same_target_distance_m=max(dist) if dist else None,pairs_same_seed=pairs,
             official_limits=dict(max_action_seconds=max(r['max_action_seconds'] for r in rows),peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows)),
             matches=[dict(card=r['card']['card_id'],score=r['score'],end_reason=r['end_reason'],launched=r['launched'],hits=r['hits'],F1_rules=r['F1_rules']) for r in rows],
             criterion='experiments/2026-11-18_f1-design/design.md 3-2 (fixed before first POST); scores, launches and hit rates are diagnostic only',
             plan_SHA256=sha(HERE/'plan.json'),performance_samples_added=0)
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();print(json.dumps(dict(verdict=o['verdict'],conditions=o['conditions'],F1_rule_totals=o['F1_rule_totals'],limits=o['official_limits']),indent=1,ensure_ascii=False))
