"""8戦の中立性合格後、4条件の観測・選択・実ゲート・Shotを事後集計。"""
from collections import Counter,defaultdict
import gzip
from pathlib import Path
import statistics
import zipfile
from common import HERE,ROOT,read,save,sha,stamp


def rows(path):
    import json
    with gzip.open(path,'rt') as stream:
        for line in stream:yield json.loads(line)


def analyze_case(dest,verified,threshold_table):
    card=read(dest/'card.json');roles=read(dest/'truth_roles.json');ids=read(dest/'track_ids_final.json')
    own=card['color'];enemy='Blue' if own=='Red' else 'Red'
    escort,=[name for name,role in roles.items() if role=='escort' and name.startswith(enemy+'/')]
    decisions=[r for r in rows(dest/'decisions.jsonl.gz') if r['kind']=='mission_decision']
    assert len(decisions)==verified['diagnostic']['focal_decisions']
    selected=Counter();gates_by_role=defaultdict(Counter);thresholds=defaultdict(Counter);steps=defaultdict(list);range_blocked=defaultdict(list)
    escort_visible=escort_available=0;first_available=None
    for r in decisions:
        mask,=r['action_mask'];valid=mask['target'];tracks=r['view']['tracks'];target=int(r['original_action'][0]['target'])
        assert 0<=target<len(valid) and valid[target]>0
        available=[t for t in tracks if t['index']<r['gate_config']['max_enemy'] and t['index']+1<len(valid) and valid[t['index']+1]>0 and ids.get(t['id'],t['id'])==escort]
        if any(ids.get(t['id'],t['id'])==escort for t in tracks):escort_visible+=1
        if available:
            escort_available+=1;first_available=r['time'] if first_available is None else min(first_available,r['time'])
        name=ids.get(tracks[target-1]['id'],tracks[target-1]['id']) if target else None
        role=roles.get(name,'unknown') if name else 'no_target'
        selected[role]+=1
        failed=next((key for key in ('target_requested','track_available','launchable','simultaneous_ok','range_ok','interval_ok') if r['gates'].get(key) is False),'accepted')
        gates_by_role[role][failed]+=1
        thresholds[role][str(r['gate_config']['threshold'])]+=1
        if r['gates'].get('range_ok') is False:
            range_blocked[role].append(dict(time=r['time'],asset=r['asset'],r_norm=r['gates']['r_norm'],chosen_threshold=r['gate_config']['threshold']))
        steps[r['time']].append(dict(asset=r['asset'],target=name,role=role,escort_selectable=bool(available),native_fire=r['native_fire_flag']))
    all_four_same=all_four_other_with_escort=0
    for group in steps.values():
        if len(group)==4 and len({r['target'] for r in group})==1 and group[0]['target'] is not None:
            all_four_same+=1
            if group[0]['target']!=escort and any(r['escort_selectable'] for r in group):all_four_other_with_escort+=1
    shots=[r for r in rows(dest/'truth_events.jsonl.gz') if r['kind']=='Shot' and r['team']==own]
    shot_roles=Counter(roles.get(ids.get(r['target'],r['target']),'unknown') for r in shots)
    first_shot_by_target={}
    for shot in shots:
        name=ids.get(shot['target'],shot['target']);first_shot_by_target[name]=min(first_shot_by_target.get(name,shot['time']),shot['time'])
    fatal=verified['diagnostic']['fatal_shooter']
    assert len(shots)==verified['diagnostic']['actual_focal_shots'] and sum(selected.values())==len(decisions)
    result=read(dest/'0/validation_results.json');detail,=result['details'].values()
    return dict(block_id=card['block_id'],opponent=card['opponent'],color=own,seed=card['seed'],
        own_score=detail['scores'][own],own_alives=detail['numAlives'][own],result='win' if result['win'] else 'loss' if result['loss'] else 'draw',
        focal_decisions=len(decisions),selected_target_roles=dict(selected),first_failed_gate_by_selected_role={k:dict(v) for k,v in gates_by_role.items()},
        chosen_thresholds_by_selected_role={k:dict(v) for k,v in thresholds.items()},
        configured_threshold_table=threshold_table,
        range_gate_failures_by_role={role:dict(count=len(records),min_r_norm=min(r['r_norm'] for r in records),
            median_r_norm=statistics.median(r['r_norm'] for r in records),max_r_norm=max(r['r_norm'] for r in records),
            above_every_configured_threshold=sum(r['r_norm']>max(threshold_table) for r in records),
            minimum_example=min(records,key=lambda r:r['r_norm']),unselected_target_counterfactuals_not_measured=True)
            for role,records in range_blocked.items()},
        enemy_escort_shared_track_decisions=escort_visible,enemy_escort_selectable_decisions=escort_available,
        enemy_escort_first_selectable_time=first_available,enemy_escort=verified['diagnostic']['enemy_escort'],
        own_escort_first_hit=verified['diagnostic']['own_escort_first_hit'],fatal_shooter=dict(fatal,first_actual_own_shot_at_shooter=first_shot_by_target.get(fatal['name'])),
        own_shot_target_roles=dict(shot_roles),actual_focal_shots=len(shots),
        accepted_commands_without_observed_shot=verified['diagnostic']['accepted_commands_without_observed_shot'],
        all_four_selected_same_target_steps=all_four_same,all_four_other_target_with_escort_selectable_steps=all_four_other_with_escort,
        selectable_mask_is_not_launchable_or_intercept_feasibility=True,true_roles_used_only_after_matches=True)


def main():
    completion=read(HERE/'completion.json');assert completion['verified_matches']==8 and completion['nn_behavior_tolerance']==0
    old=ROOT/'experiments/2026-10-22_r0-detail-first';first=read(old/'completion.json')
    reports=[read(ROOT/first['recovery_report_path']),read(ROOT/completion['recovery_report_path'])]
    roots=[Path(report['run_root']) for report in reports]
    package=read(ROOT/'experiments/2026-10-22_r0-final-zip/completion.json')['package']
    assert sha(ROOT/package['path'])==completion['selected_zip_sha256']
    with zipfile.ZipFile(ROOT/package['path']) as archive:
        import json
        threshold_table=json.loads(archive.read('agent_config.json'))['shotThresholdTable']
    plan=read(HERE/'implementation/plan.json');cases=[]
    for index,(card,verified) in enumerate(zip(plan['cards'][1::2],completion['pairs'])):
        dest=roots[0 if index==0 else 1]/card['card_id'];cases.append(analyze_case(dest,verified,threshold_table))
    save(HERE/'diagnostic_analysis.json',dict(status='all_four_cases_analyzed',analyzed_utc=stamp(),completion_sha256=sha(HERE/'completion.json'),
        cases=cases,posthoc_selected_loss_cases=True,performance_samples_added=0,public_loss_causes_verified=False,
        source_case_full_replay_verified=False,agent_or_weights_changed=False,local_ml_ray_runs=0))
    print([{k:case[k] for k in ('opponent','color','result','own_score','selected_target_roles','actual_focal_shots','all_four_other_target_with_escort_selectable_steps')} for case in cases])


if __name__=='__main__':main()
