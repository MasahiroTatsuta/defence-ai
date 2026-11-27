"""L2 探索・独立追試の判定（experiments/2026-11-26_l2-design/design.md 5章、初回POST前に固定）。全jobの受理（全回収・Host独立検査合格）の後に実行する。
判定の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて experiments/2026-11-26_l2-design/judge.py の
judge_stage(records, 段階, mechanism) を呼ぶだけ。mechanism はHost検査（l2_verify・verify.pair_identity）の値から作る（judge.MECHANISM_KEYS）。
命中率は各試合の validation_results.json の diagnostics（公式得点と同じ「Hitイベント数÷全戦闘機の発射数」）から読む。
補助集計（design.md 5章）は判定に使わない。"""
import json,math,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import PHASE,UNITS,PREVIOUS
sys.path.insert(0,str(ROOT/'experiments/2026-11-26_l2-design'))
import judge
JUDGE_SHA256='26fdaac8f0bf1bd43927a5058c602b5011ab2def497e9ec26f22a13f270e3fc8'  # 2026-11-26に固定したL2のjudge.py（初回POST前に照合）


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
    """補助集計（L2 design.md 5章）と、judge へ渡す仕組みの確認の値。"""
    groups={}
    for a in aux:groups.setdefault((a['card']['block'],a['card']['opponent'],a['card']['variant']),[]).append(a)
    by={}
    for (block,opp,var),xs in sorted(groups.items()):
        w=[x for x in xs if x['win']]
        by[f'{block}/{opp}/{var}']=dict(matches=len(xs),wins=len(w),draws=sum(x['draw'] for x in xs),mean_score=mean([x['score'] for x in xs]),
            launches_per_match=mean([x['launched'] for x in xs]),hits_per_match=mean([x['hits'] for x in xs]),hit_rate=mean([x['hit_rate'] for x in xs]),
            win_score=mean([x['score'] for x in w]),win_hit_rate=mean([x['hit_rate'] for x in w]),win_launches=mean([x['launched'] for x in w]),
            win_end_time_median=st.median([x['spent_time'] for x in w]) if w else None,
            long_matches=sum(x['spent_time']>=900 for x in xs),long_wins=sum(x['win'] and x['spent_time']>=900 for x in xs),
            loss_opponent_hit_rate=mean([x['opp_hits']/x['opp_launched'] if x['opp_launched'] else 0. for x in xs if not x['win'] and not x['draw']]))
    l1=[a for a in aux if a['card']['variant']=='L2'];q1=[a for a in aux if a['card']['variant']=='Q1']
    keys=('rows','striker','no_roles','own_mws','unknown_mws','no_incoming','other_assigned','beyond','engaged','retargeted','retargeted_from_no_target','turned','invalid','boundary','other',
          'dual_extra','w1_records','held','held_under_own_MWS','escort_kept','striker_low_ammo_rows','w1_invalid','w1_boundary','n1_records',
          'w2_records','w2_applied','w2_under_own_MWS','w2_escort_kept','w2_incoming_kept','w2_assigned_kept','w2_unknown_assignment','support_low_ammo_rows','w2_invalid','w2_boundary',
          'assigned_rows','assigned_zero_ammo_rows',
          'q1_records','q1_applied','q1_under_own_MWS','q1_assigned_applied','q1_opening_applied','q1_escort_kept','q1_fast_kept','q1_after_w2_hold','support_target_rows','q1_invalid','q1_boundary',
          'l1_records','l1_applied','l1_same_turn','l1_guard_rows','l1_within_leash','l1_not_guard','l1_assigned_guard','l1_mws_guard','l1_no_armed','l1_guard_launch_rows','l1_guard_changes','l1_invalid','l1_boundary','l2_before_rows','l2_after_rows','l2_applied_before_switch')
    rules={var:{k:sum(a['rules'][k] for a in xs) for k in keys} for var,xs in (('L2',l1),('Q1',q1))}
    zero={var:(r['assigned_zero_ammo_rows']/r['assigned_rows'] if r['assigned_rows'] else None) for var,r in rules.items()}
    # 仕組みの確認（judge.py の docstring と同じ定義）：守りが働く試合（l2_active）の差し替え行の平均と、90秒の戻り（l2_closing_km）の中央値
    def mech(xs):
        act=[a for a in xs if a['rules']['l2_active']];clos=[a['rules']['l2_closing_km'] for a in xs if a['rules']['l2_closing_km'] is not None]
        return dict(active_games=len(act),rows_per_active_game=(sum(a['rules']['l1_applied'] for a in act)/len(act)) if act else None,
                    closing_games=len(clos),closing_median_km=float(st.median(clos)) if clos else None,
                    applied_before_switch=sum(a['rules']['l2_applied_before_switch'] for a in xs))
    m={var:mech(xs) for var,xs in (('L2',l1),('Q1',q1))}
    station={var:[d for a in xs for d in a['rules']['station_distances_t630']] for var,xs in (('L2',l1),('Q1',q1))}
    station_summary={var:dict(frames=len(v),median_m=st.median(v) if v else None,share_within_30km=sum(d<=30000 for d in v)/len(v) if v else None) for var,v in station.items()}
    # H：同じseedで色を入れ替えた2戦（L2が赤／L2が青）の得点の和がちょうど1.0の組（切り替え前に同じ試合を両側から見た、の間接の確かめ）
    h={}
    for a in aux:
        c=a['card']
        if c['block']=='H':h.setdefault((c['unit'],c['slot']),{})[c['color']]=a
    h_sum1=sum(1 for v in h.values() if len(v)==2 and abs(v['Red']['score']+v['Blue']['score']-1.0)<1e-12)
    h_both_before=sum(1 for v in h.values() if len(v)==2 and all(x['spent_time']<630 for x in v.values()))
    return dict(by_block_opponent_variant=by,rule_totals=rules,mechanism_by_arm=m,station_t630=station_summary,
                H_pairs=dict(pairs=len(h),score_sum_exactly_1=h_sum1,both_end_before_switch=h_both_before),
                matches_past_switch={var:sum(a['spent_time']>=630 for a in xs) for var,xs in (('L2',l1),('Q1',q1))},
                Q1_rows_per_match={v:rules[v]['q1_applied']/len(xs) for v,xs in (('L2',l1),('Q1',q1))},W2_hold_rows_per_match={v:rules[v]['w2_applied']/len(xs) for v,xs in (('L2',l1),('Q1',q1))},
                assigned_zero_ammo_share=zero,L2_rows_per_match=rules['L2']['l1_applied']/len(l1),guard_launch_rows_per_L2_match=rules['L2']['l1_guard_launch_rows']/len(l1),
                guard_changes_per_L2_match=rules['L2']['l1_guard_changes']/len(l1),
                official_limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux)),
                notes='判定に使わない（L2 design.md 5章）。judge へ渡すのは mechanism_by_arm.L2 と pair_mismatch_before_switch（受理票の合計）だけ。H（相手Q1）の行は L2 側の値。long_matches は spent_time≥900秒。')


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and sha(ROOT/'experiments/2026-11-26_l2-design/judge.py')==JUDGE_SHA256
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path'])
    reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
    records,aux=collect(plan,reports)
    x=auxiliary(aux)
    mechanism=dict(x['mechanism_by_arm']['L2'],pair_mismatch_before_switch=sum(reports[j['id']]['pair_identity']['pair_mismatch_before_switch'] for j in plan['jobs']))
    result=judge.judge_stage(records,PHASE,mechanism)
    # 独立追試では、最終の判定＝探索と追試の弱いほう（L2 design.md 5章、judge.final_label）
    final=judge.final_label(read(ROOT/PREVIOUS['path'])['verdict'],result['verdict']) if PHASE=='confirmation' else None
    save(HERE/'records.json',records)
    out=dict(status='analyzed',stage=PHASE,verdict=result['verdict'],final_label=final,judge=result,auxiliary=x,matches=len(records),
             records_SHA256=sha(HERE/'records.json'),judge_SHA256=JUDGE_SHA256,
             criterion='experiments/2026-11-26_l2-design/design.md section 5 (fixed before the first POST); computed only by judge.judge_stage')
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();j=o['judge']
    print(json.dumps(dict(stage=o['stage'],verdict=o['verdict'],final_label=o['final_label'],M={k:round(v,4) for k,v in j['M'].items()},lower_95=round(j['lower_95'],4),
        K_diagnostic={k:round(v,4) for k,v in j['K_diagnostic'].items()},guard_ok=j['guard_ok'],mechanism_ok=j['mechanism_ok'],mechanism=j['mechanism'],limits=o['auxiliary']['official_limits'],H_pairs=o['auxiliary']['H_pairs'],assigned_zero_ammo_share=o['auxiliary']['assigned_zero_ammo_share']),indent=1,ensure_ascii=False))
