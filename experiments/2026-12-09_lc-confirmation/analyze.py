"""LC 探索・独立追試の判定（experiments/2026-12-06_lc-design/run.md、初回POST前に固定）。全jobの受理（全回収・Host独立検査合格）の後に実行する。
判定の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて experiments/2026-12-06_lc-design/judge.py の
judge_stage(records, 段階, 4因子それぞれの当たった行/GブロックのLCの試合) を呼ぶだけ。
当たった行は、Host検査（lc_verify の連鎖・evf_verify）が全行再計算で数えた e2_applied・evf_early_applied・pd_applied・rc_applied。それ以外は診断（判定に使わない）。"""
import json,math,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import PHASE,UNITS,PREVIOUS
sys.path.insert(0,str(ROOT/'experiments/2026-12-06_lc-design'))
import judge
JUDGE_SHA256='ad7e490fe5f1d6d7ff83d8b5a326fa76bd9ebd9bf8137c31308275df5f990e9a'  # 初回POST前に固定した（lc-design run.md の判定式 judge.py のSHA）


def result_of(score):
    return 'Draw' if score==.5 else 'Win' if score>.5 else 'Lose'


def collect(plan,reports):
    """受理票の各カードを judge.py の記録へ。カード・検査票の不一致、欠損、重複は例外。"""
    out=[];seen=set();aux=[]
    for job in plan['jobs']:
        rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])==len(rep['checks'])==len(rep['probes'])
        for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
            assert check['status']=='passed' and check['card']==card and probe['status']=='passed' and probe['rules'] is not None
            assert card['card_id'] not in seen;seen.add(card['card_id'])
            d,=read(Path(rep['output_root'])/'matches'/card['card_id']/'0/validation_results.json')['details'].values()
            g=d['diagnostics'];own=card['color'];opp='Blue' if own=='Red' else 'Red'
            assert check['scores']==d['scores']
            for side in (own,opp):
                assert g['hit_rates'][side]==(g['hit_counts'][side]/g['launched_missiles'][side] if g['launched_missiles'][side]>0 else 0.0)
            score=check['scores'][own]
            out.append(dict(block=card['block'],unit=card['unit'],seed=card['seed'],opponent=card['opponent'],color=own,variant=card['variant'],
                            score=score,hit_rate=g['hit_rates'][own],opponent_hit_rate=g['hit_rates'][opp]))
            res=result_of(float(score));alive=d['numAlives'];r=probe['rules']
            # 生き残り：負けた側は護衛が落ちているので、その側の numAlives は戦闘機だけ。勝った側は護衛を1機含む（TIMEUPは両方の護衛を含む）
            aux.append(dict(card=card,score=score,result=res,end_reason=d['endReason'],spent_time=g['spent_time'],
                            own_fighters_alive=alive[own]-(0 if res=='Lose' else 1),opp_fighters_alive=alive[opp]-(0 if res=='Win' else 1),
                            launched=g['launched_missiles'][own],hits=g['hit_counts'][own],hit_rate=g['hit_rates'][own],
                            opp_launched=g['launched_missiles'][opp],opp_hits=g['hit_counts'][opp],
                            e2_applied=r.get('e2_applied'),evf_early_applied=r.get('evf_early_applied'),evf_applied=r.get('evf_applied'),pd_applied=r.get('pd_applied'),
                            rc_applied=r.get('rc_applied'),rc_blocked=r.get('rc_blocked_rows'),rc_launch=r.get('rc_launch_rows'),
                            max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(out)==plan['matches']==22*UNITS
    return out,aux



FACTOR_COUNTER=dict(E2='e2_applied',EVF='evf_early_applied',PD='pd_applied',RC='rc_applied')   # verify.py と同じ

def mean(x):return st.mean(x) if x else None


def quartiles(x):return [round(v,1) for v in st.quantiles(x,n=4)] if len(x)>=2 else x


def auxiliary(aux):
    """補助集計と、judge へ渡す仕組みの確認の値（4因子それぞれの当たった行/GブロックのLCの試合）。"""
    groups={}
    for a in aux:groups.setdefault((a['card']['block'],a['card']['opponent'],a['card']['variant']),[]).append(a)
    by={}
    for (block,opp,var),xs in sorted(groups.items()):
        lose=[x['spent_time'] for x in xs if x['result']=='Lose' and x['end_reason']=='ELIMINATION']
        win=[x['spent_time'] for x in xs if x['result']=='Win' and x['end_reason']=='ELIMINATION']
        by[f'{block}/{opp}/{var}']=dict(matches=len(xs),wins=sum(x['result']=='Win' for x in xs),draws=sum(x['result']=='Draw' for x in xs),
            losses=sum(x['result']=='Lose' for x in xs),mean_score=mean([x['score'] for x in xs]),
            own_fighters_alive_mean=mean([x['own_fighters_alive'] for x in xs]),opp_fighters_alive_mean=mean([x['opp_fighters_alive'] for x in xs]),
            launches_per_match=mean([x['launched'] for x in xs]),hits_per_match=mean([x['hits'] for x in xs]),hit_rate=mean([x['hit_rate'] for x in xs]),
            opp_hits_per_match=mean([x['opp_hits'] for x in xs]),own_escort_lost_time_quartiles=quartiles(lose),win_time_quartiles=quartiles(win),
            **{k+'_per_match':(mean([x[k] for x in xs]) if var==judge.CAND else None) for k in ('e2_applied','evf_early_applied','evf_applied','pd_applied','rc_applied','rc_blocked','rc_launch')})
    cand=[a for a in aux if a['card']['variant']==judge.CAND and a['card']['block']=='G']
    if not cand:raise ValueError('no LC matches in the G block')
    for k in FACTOR_COUNTER.values():
        assert all(isinstance(a[k],int) and not isinstance(a[k],bool) for a in cand),k
        assert all(a[k] is None for a in aux if a['card']['variant']==judge.BASE),k   # 土台の evf は evf_rows=0 だけ
    rows={f:sum(a[k] for a in cand)/len(cand) for f,k in FACTOR_COUNTER.items()}
    return dict(by_block_opponent_variant=by,rows_per_match=rows,G_matches=len(cand),
                official_limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux)),
                notes='判定に使わない（run.md）。仕組みの確認の値（rows_per_match）だけ judge へ渡す。H（相手＝土台L2）の行はLC側の値。')


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and JUDGE_SHA256 and sha(ROOT/'experiments/2026-12-06_lc-design/judge.py')==JUDGE_SHA256
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path'])
    reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
    records,aux=collect(plan,reports)
    x=auxiliary(aux)
    result=judge.judge_stage(records,PHASE,x['rows_per_match'])
    final=judge.final_label(read(ROOT/PREVIOUS['path'])['verdict'],result['verdict']) if PHASE=='confirmation' else None
    save(HERE/'records.json',records)
    out=dict(status='analyzed',stage=PHASE,verdict=result['verdict'],final_label=final,judge=result,auxiliary=x,matches=len(records),
             records_SHA256=sha(HERE/'records.json'),judge_SHA256=JUDGE_SHA256,
             criterion='experiments/2026-12-06_lc-design/run.md section 3 (fixed before the first POST); computed only by judge.judge_stage')
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();j=o['judge']
    print(json.dumps(dict(stage=o['stage'],verdict=o['verdict'],final_label=o['final_label'],M={k:round(v,4) for k,v in j['M'].items()},lower_95=round(j['lower_95'],4),
        guard_ok=j['guard_ok'],mechanism_ok=j['mechanism_ok'],mechanism_by_factor=j['mechanism_by_factor'],rows_per_match={k:round(v,2) for k,v in o['auxiliary']['rows_per_match'].items()},
        limits=o['auxiliary']['official_limits']),indent=1,ensure_ascii=False))
