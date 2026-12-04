"""G2 探索・独立追試の判定（experiments/2026-12-03_g2-design/design.md 4章、初回POST前に固定）。全jobの受理（全回収・Host独立検査合格）の後に実行する。
判定の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて experiments/2026-12-03_g2-design/judge.py の
judge_stage(records, 段階, CONFIG, G2Hの差し替え行/候補の試合, その行のうち180秒以降の守り役の高度の中央値) を呼ぶだけ。
差し替え行と高度はHost検査（g2_verify）が全行再計算で数えた g2 の applied 行と、その行の記録した合法入力の自機の高度。
命中率は各試合の validation_results.json の diagnostics（公式得点と同じ「Hitイベント数÷全戦闘機の発射数」）から読む。補助集計は判定に使わない。"""
import json,math,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import PHASE,UNITS,PREVIOUS
sys.path.insert(0,str(ROOT/'experiments/2026-12-03_g2-design'))
import judge
JUDGE_SHA256="52f4919f9a5cb9306df9e0ee890be22dfd6ad18019bc8c3d614f35e53e2bfe02"  # 初回POST前に固定（2026-12-03 23時台、g2_config.json 決定後）


def collect(plan,reports):
    """受理票の各カードを judge.py の記録へ。カード・検査票の不一致、欠損、重複は例外。"""
    out=[];seen=set();aux=[]
    for job in plan['jobs']:
        rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])==len(rep['checks'])
        for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
            assert check['status']=='passed' and check['card']==card and probe['status']=='passed' and probe['rules'] is not None
            assert card['card_id'] not in seen;seen.add(card['card_id'])
            d,=read(Path(rep['output_root'])/'matches'/card['card_id']/'0/validation_results.json')['details'].values()
            g=d['diagnostics'];own=card['color'];opp='Blue' if own=='Red' else 'Red'
            assert check['scores']==d['scores']
            for side in (own,opp):
                assert g['hit_rates'][side]==(g['hit_counts'][side]/g['launched_missiles'][side] if g['launched_missiles'][side]>0 else 0.0)
            out.append(dict(block=card['block'],unit=card['unit'],slot=card['slot'],seed=card['seed'],opponent=card['opponent'],color=own,variant=card['variant'],
                            score=check['scores'][own],hit_rate=g['hit_rates'][own],opponent_hit_rate=g['hit_rates'][opp]))
            score=check['scores'][own]
            aux.append(dict(card=card,score=score,win=score>.5,draw=score==.5,launched=g['launched_missiles'][own],hits=g['hit_counts'][own],hit_rate=g['hit_rates'][own],
                            opp_launched=g['launched_missiles'][opp],opp_hits=g['hit_counts'][opp],spent_time=g['spent_time'],end_reason=d['endReason'],
                            rules=probe['rules'],max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(out)==plan['matches']==18*UNITS
    return out,aux


def mean(x):return st.mean(x) if x else None


def auxiliary(aux,cfg):
    """補助集計と、judge へ渡す仕組みの確認の値（G2Hの差し替え行/候補の試合と、その行のうち180秒以降の守り役の高度の中央値）。"""
    groups={}
    for a in aux:groups.setdefault((a['card']['block'],a['card']['opponent'],a['card']['variant']),[]).append(a)
    by={}
    for (block,opp,var),xs in sorted(groups.items()):
        w=[x for x in xs if x['win']];lost=[x for x in xs if not x['win'] and not x['draw'] and x['end_reason']=='ELIMINATION']
        by[f'{block}/{opp}/{var}']=dict(matches=len(xs),wins=len(w),draws=sum(x['draw'] for x in xs),mean_score=mean([x['score'] for x in xs]),
            launches_per_match=mean([x['launched'] for x in xs]),hits_per_match=mean([x['hits'] for x in xs]),hit_rate=mean([x['hit_rate'] for x in xs]),
            win_end_time_median=st.median([x['spent_time'] for x in w]) if w else None,escort_lost_time_median=st.median([x['spent_time'] for x in lost]) if lost else None,
            opp_hits_per_match=mean([x['opp_hits'] for x in xs]),guard_launch_rows_per_match=mean([x['rules']['guard_launch_rows'] for x in xs]))
    c=[a for a in aux if a['card']['variant']==cfg['cand']];b=[a for a in aux if a['card']['variant']==cfg['base']]
    if not c:raise ValueError('no candidate matches')
    alts=[x for a in c for x in a['rules']['g2_applied_altitudes_after_180s']]
    base_alts=[x for a in b for x in a['rules']['guard_eligible_altitudes_after_180s']]
    per=lambda key:{v:sum(a['rules'][key] for a in xs)/len(xs) for v,xs in ((cfg['cand'],c),(cfg['base'],b))}
    return dict(by_block_opponent_variant=by,G2_rows_per_cand_match=sum(a['rules']['g2_applied'] for a in c)/len(c),
                G2_guard_altitude_median_after_180s=st.median(alts) if alts else math.nan,G2_applied_rows_after_180s=len(alts),
                base_guard_eligible_altitude_median_after_180s=st.median(base_alts) if base_alts else None,
                guard_eligible_rows_per_match=per('guard_eligible_rows'),guard_launch_rows_per_match=per('guard_launch_rows'),guard_changes_per_match=per('guard_changes'),
                L1_turn_rows_per_match=per('l1_applied'),
                official_limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux)),
                notes='判定に使わない（design.md 4章）。仕組みの確認の値（G2_rows_per_cand_match・G2_guard_altitude_median_after_180s）だけ judge へ渡す。H（相手＝土台）の行は候補側の値。')


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and JUDGE_SHA256 and sha(ROOT/'experiments/2026-12-03_g2-design/judge.py')==JUDGE_SHA256
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path'])
    cfg=read(HERE/'g2_config.json');assert plan['config']==cfg and plan['g2_config_SHA256']==sha(HERE/'g2_config.json')
    reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
    records,aux=collect(plan,reports)
    x=auxiliary(aux,cfg)
    config=dict(base=cfg['base'],cand=cfg['cand'],hunters=tuple(cfg['hunters']))
    result=judge.judge_stage(records,PHASE,config,x['G2_rows_per_cand_match'],x['G2_guard_altitude_median_after_180s'])
    final=judge.final_label(read(ROOT/PREVIOUS['path'])['verdict'],result['verdict']) if PHASE=='confirmation' else None
    save(HERE/'records.json',records)
    out=dict(status='analyzed',stage=PHASE,verdict=result['verdict'],final_label=final,judge=result,auxiliary=x,matches=len(records),
             records_SHA256=sha(HERE/'records.json'),judge_SHA256=JUDGE_SHA256,
             criterion='experiments/2026-12-03_g2-design/design.md section 4 (fixed before the first POST); computed only by judge.judge_stage')
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();j=o['judge']
    print(json.dumps(dict(stage=o['stage'],verdict=o['verdict'],final_label=o['final_label'],M={k:round(v,4) for k,v in j['M'].items()},lower_95=round(j['lower_95'],4),
        guard_ok=j['guard_ok'],mechanism_ok=j['mechanism_ok'],G2_rows_per_cand_match=round(o['auxiliary']['G2_rows_per_cand_match'],2),
        G2_altitude_median=o['auxiliary']['G2_guard_altitude_median_after_180s'],limits=o['auxiliary']['official_limits']),indent=1,ensure_ascii=False))
