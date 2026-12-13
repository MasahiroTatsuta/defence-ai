"""SPR の試験の判定（experiments/2026-12-13_spr-design/design.md 3章、初回POST前に固定。LCD 探索の analyze.py の候補と判定式の場所を替えたもの）。
全jobの受理（全回収・Host独立検査合格）の後に実行する。判定の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて
experiments/2026-12-13_spr-design/judge.py の judge_stage(records, 段階, 仕組みの確認の4つの値) を呼ぶだけ。4つの値は、Host検査（spr_verify）の集計から
verify.mechanism_values が作る（GブロックのSPRの試合：(a) SPR の働く行がある試合の割合、(b) SPR が行動を変えた行の1試合平均、(c) 120秒以降の働く行の高度の中央値、
(d) 速攻型で gate の後に SPR が働いた試合の割合）。HG・HR の補助集計は SPR を戻した行（LCD の行）の値。"""
import json,math,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import PHASE,UNITS,PREVIOUS
sys.path.insert(0,str(ROOT/'experiments/2026-12-13_spr-design'))
import judge
from verify import mechanism_values
JUDGE_SHA256='f727d7f899615891629a7fc3135d5a366414c872d435b99c67ae61035f2a052a'  # 初回POST前に固定した（design.md 3章の判定式 judge.py のSHA）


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
                            rules=r,**(dict(hg_triggered=r['hg_triggered'],hg_trigger_time=r['hg_trigger_time'],g2_applied=r['g2_applied'],
                                            hr_hold_applied=r['hr_hold_applied'],hr_hold_delayed=r['hr_hold_delayed'],hr_high_limit_rows=r['hr_high_limit_rows'],hr_target_restored=r['hr_target_restored'],
                                            hr_restored_launch_rows=r['hr_restored_launch_rows']) if card['variant']==judge.CAND else
                                 dict(hg_triggered=r.get('hg_triggered',False),hg_trigger_time=None,g2_applied=r.get('g2_applied',0),
                                      hr_hold_applied=r.get('hr_hold_applied',0),hr_hold_delayed=r.get('hr_hold_delayed',0),hr_high_limit_rows=r.get('hr_high_limit_rows',0),hr_target_restored=r.get('hr_target_restored',0),
                                      hr_restored_launch_rows=r.get('hr_restored_launch_rows',0))),
                            spr_sprint=r.get('spr_sprint',0),spr_applied=r.get('spr_applied',0),spr_race_sprint=r.get('spr_race_sprint',0),spr_offset_nonzero=r.get('spr_offset_nonzero',0),
                            e2_applied=r['e2_applied'],evf_early_applied=r['evf_early_applied'],pd_applied=r['pd_applied'],rc_applied=r['rc_applied'],
                            max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(out)==plan['matches']==22*UNITS
    return out,aux


def mean(x):return st.mean(x) if x else None


def quartiles(x):return [round(v,1) for v in st.quantiles(x,n=4)] if len(x)>=2 else x


def auxiliary(aux):
    """補助集計と、judge へ渡す仕組みの確認の4つの値（GブロックのSPRの試合、verify.mechanism_values）。"""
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
            hg_triggered_matches=(sum(bool(x['hg_triggered']) for x in xs) if var==judge.CAND else None),
            **{k+'_per_match':mean([x[k] for x in xs]) for k in ('e2_applied','evf_early_applied','pd_applied','rc_applied')},
            hg_trigger_time_quartiles=quartiles([x['hg_trigger_time'] for x in xs if x['hg_triggered']]) if var==judge.CAND else None,
            hold_rows_per_match=(mean([x['g2_applied'] for x in xs]) if var==judge.CAND else None),
            hr_hold_matches=(sum(x['hr_hold_applied']>0 for x in xs) if var==judge.CAND else None),
            **{k+'_per_match':(mean([x[k] for x in xs]) if var==judge.CAND else None) for k in ('hr_hold_applied','hr_hold_delayed','hr_high_limit_rows','hr_target_restored','hr_restored_launch_rows','spr_sprint','spr_applied','spr_race_sprint','spr_offset_nonzero')})
    cand=[a for a in aux if a['card']['variant']==judge.CAND and a['card']['block']=='G']
    if not cand:raise ValueError('no SPR matches in the G block')
    assert all(a['hg_triggered'] is False and a['g2_applied']==0 and a['hr_hold_applied']==0 and a['hr_hold_delayed']==0 and a['hr_high_limit_rows']==0 for a in aux if a['card']['variant']==judge.BASE)
    mechanism=mechanism_values([(a['card']['opponent'],a['rules']) for a in cand])
    for a in aux:a.pop('rules')
    return dict(by_block_opponent_variant=by,mechanism=mechanism,SPR_G_matches=len(cand),
                official_limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux)),
                notes='判定に使わない（design.md 3章）。仕組みの確認の値（mechanism）だけ judge へ渡す。H（相手＝土台LC）の行はSPR側の値。')


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and JUDGE_SHA256 and sha(ROOT/'experiments/2026-12-13_spr-design/judge.py')==JUDGE_SHA256
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path'])
    reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
    records,aux=collect(plan,reports)
    x=auxiliary(aux)
    result=judge.judge_stage(records,PHASE,x['mechanism'])
    final=judge.final_label(read(ROOT/PREVIOUS['path'])['verdict'],result['verdict']) if PHASE=='confirmation' else None
    save(HERE/'records.json',records)
    out=dict(status='analyzed',stage=PHASE,verdict=result['verdict'],final_label=final,judge=result,auxiliary=x,matches=len(records),
             records_SHA256=sha(HERE/'records.json'),judge_SHA256=JUDGE_SHA256,
             criterion='experiments/2026-12-13_spr-design/design.md section 3 (fixed before the first POST); computed only by judge.judge_stage')
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();j=o['judge']
    print(json.dumps(dict(stage=o['stage'],verdict=o['verdict'],final_label=o['final_label'],M={k:round(v,4) for k,v in j['M'].items()},lower_95=round(j['lower_95'],4),
        guard_ok=j['guard_ok'],mechanism_ok=j['mechanism_ok'],mechanism=o['auxiliary']['mechanism'],
        limits=o['auxiliary']['official_limits']),indent=1,ensure_ascii=False))
