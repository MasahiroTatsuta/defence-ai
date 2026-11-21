"""D2 探索・独立追試の判定（experiments/2026-11-21_d2-design/design.md 3章、初回POST前に固定）。全jobの受理（全回収・Host独立検査合格）の後に実行する。
判定の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて experiments/2026-11-21_d2-design/judge.py の judge_stage(records, 段階, D2の差し替え行/試合) を呼ぶだけ。
命中率は各試合の validation_results.json の diagnostics（公式得点と同じ「Hitイベント数÷全戦闘機の発射数」）から読む。
補助集計（design.md 3-6）は判定に使わない。"""
import json,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import PHASE,UNITS,PREVIOUS
sys.path.insert(0,str(ROOT/'experiments/2026-11-21_d2-design'))
import judge
JUDGE_SHA256='39383b426562fc61352f74dad9d505985be018741bcdf0df4e075f60ca0393cc'  # 2026-11-21に固定したjudge.py（初回POST前に照合）


def collect(plan,reports):
    """受理票の各カードを judge.py の記録へ。カード・検査票の不一致、欠損、重複は例外。"""
    out=[];seen=set();aux=[]
    for job in plan['jobs']:
        rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])==len(rep['checks'])
        for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
            assert check['status']=='passed' and check['card']==card and probe['status']=='passed' and probe['rules'] is not None
            assert card['card_id'] not in seen;seen.add(card['card_id'])
            d=read(Path(rep['output_root'])/'matches'/card['card_id']/'0/validation_results.json')['details']['0']
            g=d['diagnostics'];own=card['color'];opp='Blue' if own=='Red' else 'Red'
            assert check['scores']==d['scores']
            for side in (own,opp):  # 公式の命中率＝Hit数÷発射数（発射0なら0）を数え直して照合
                assert g['hit_rates'][side]==(g['hit_counts'][side]/g['launched_missiles'][side] if g['launched_missiles'][side]>0 else 0.0)
            out.append(dict(block=card['block'],unit=card['unit'],slot=card['slot'],seed=card['seed'],opponent=card['opponent'],color=own,variant=card['variant'],
                            score=check['scores'][own],hit_rate=g['hit_rates'][own],opponent_hit_rate=g['hit_rates'][opp]))
            aux.append(dict(card=card,score=check['scores'][own],win=check['scores'][own]>.5,draw=check['scores'][own]==.5,launched=g['launched_missiles'][own],hits=g['hit_counts'][own],
                            hit_rate=g['hit_rates'][own],opp_launched=g['launched_missiles'][opp],opp_hits=g['hit_counts'][opp],spent_time=g['spent_time'],
                            rules=probe['rules'],max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(out)==plan['matches']==12*UNITS
    return out,aux


def mean(x):return st.mean(x) if x else None


def auxiliary(aux):
    """判定に使わない補助集計（design.md 3-6）。"""
    groups={}
    for a in aux:groups.setdefault((a['card']['block'],a['card']['opponent'],a['card']['variant']),[]).append(a)
    by={}
    for (block,opp,var),xs in sorted(groups.items()):
        w=[x for x in xs if x['win']]
        by[f'{block}/{opp}/{var}']=dict(matches=len(xs),wins=len(w),draws=sum(x['draw'] for x in xs),mean_score=mean([x['score'] for x in xs]),
            launches_per_match=mean([x['launched'] for x in xs]),hits_per_match=mean([x['hits'] for x in xs]),hit_rate=mean([x['hit_rate'] for x in xs]),
            win_score=mean([x['score'] for x in w]),win_hit_rate=mean([x['hit_rate'] for x in w]),win_launches=mean([x['launched'] for x in w]),
            win_end_time_median=st.median([x['spent_time'] for x in w]) if w else None,
            loss_opponent_hit_rate=mean([x['opp_hits']/x['opp_launched'] if x['opp_launched'] else 0. for x in xs if not x['win'] and not x['draw']]))
    w1=[a for a in aux if a['card']['variant']=='D2'];p1=[a for a in aux if a['card']['variant']=='W1']
    keys=('rows','striker','no_roles','own_mws','unknown_mws','no_incoming','other_assigned','beyond','engaged','retargeted','retargeted_from_no_target','turned','invalid','boundary','other',
          'dual_extra','w1_records','held','held_under_own_MWS','escort_kept','striker_low_ammo_rows','w1_invalid','w1_boundary')
    rules={var:{k:sum(a['rules'][k] for a in xs) for k in keys} for var,xs in (('D2',w1),('W1',p1))}
    return dict(by_block_opponent_variant=by,rule_totals=rules,D2_extra_rows_per_match=rules['D2']['dual_extra']/len(w1),engaged_rows_per_D2_match=rules['D2']['engaged']/len(w1),held_rows_per_D2_match=rules['D2']['held']/len(w1),
                official_limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux)),
                notes='判定に使わない（D2 design.md 3章）。H（相手W1）の行は D2 側の値。')


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and sha(ROOT/'experiments/2026-11-21_d2-design/judge.py')==JUDGE_SHA256
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path'])
    reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
    records,aux=collect(plan,reports)
    result=judge.judge_stage(records,PHASE,auxiliary(aux)['D2_extra_rows_per_match'])
    # 独立追試では、最終の判定＝探索と追試の弱いほう（D2 design.md 3章、judge.final_label）
    final=judge.final_label(read(ROOT/PREVIOUS['path'])['verdict'],result['verdict']) if PHASE=='confirmation' else None
    save(HERE/'records.json',records)
    out=dict(status='analyzed',stage=PHASE,verdict=result['verdict'],final_label=final,judge=result,auxiliary=auxiliary(aux),matches=len(records),
             records_SHA256=sha(HERE/'records.json'),judge_SHA256=JUDGE_SHA256,
             criterion='experiments/2026-11-21_d2-design/design.md section 3 (fixed 2026-11-20 before the first POST); computed only by judge.judge_stage')
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();j=o['judge']
    print(json.dumps(dict(stage=o['stage'],verdict=o['verdict'],final_label=o['final_label'],M={k:round(v,4) for k,v in j['M'].items()},lower_95=round(j['lower_95'],4),
        K_diagnostic={k:round(v,4) for k,v in j['K_diagnostic'].items()},guard_ok=j['guard_ok'],mechanism_ok=j['mechanism_ok'],limits=o['auxiliary']['official_limits'],D2_extra_rows_per_match=round(o['auxiliary']['D2_extra_rows_per_match'],2)),indent=1,ensure_ascii=False))
