"""Audit all160 immutable source matches and probe EP1 on their saved trajectories."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
import copy
import csv
import hashlib
import importlib.util
import itertools
import json
from selection_probe import choose

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/'experiments/2026-10-05_tf2f-postmortem/analyze.py'
spec=importlib.util.spec_from_file_location('source_postmortem',SOURCE)
source=importlib.util.module_from_spec(spec);spec.loader.exec_module(source)
read,pin,rows=source.read,source.pin,source.rows
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def save(name,value):(HERE/name).write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+'\n')

def main():
    design=read(HERE/'design.json');assert source.sha(ROOT/design['source_proof_path'])==design['source_proof_sha256']
    matches,_=source.load();events=[];cases=[];groups=defaultdict(Counter);summaries=[]
    campaign=read(source.CAMPAIGN/'campaign.json')
    pin(source.legacy.FROZEN/'experiment_runtime.py',campaign['core_helper_sha256']['experiment_runtime.py'])
    baseline_path=ROOT/'experiments/2026-10-03_tf1-resumption/manifest.json';pin(baseline_path)
    baseline=read(baseline_path)
    agent=source.legacy.FROZEN.parent/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py'
    pin(agent,baseline['base_spec']['agent_files']['R8ContestPyAgentSample01.py'])
    for i,(row,dest) in enumerate(matches,1):
        for name in ('decisions.jsonl.gz','fallback.jsonl.gz','shared_missiles.jsonl.gz'):
            pin(dest/name,row['files_sha256'][name])
        counts=Counter();sample={}
        def policy_frames():
            for recorded in rows(dest/'decisions.jsonl.gz'):
                counts['all_recorded_frames']+=1
                if recorded['agents']:yield recorded
                else:counts['empty_non_policy_frames']+=1
        decisions=iter(policy_frames());frame=None;seen=set()
        for r,s in itertools.zip_longest(rows(dest/'fallback.jsonl.gz'),rows(dest/'shared_missiles.jsonl.gz')):
            assert r is not None and s is not None and (r['time'],r['agent'],r['asset'])==(s['time'],s['actor'],s['asset'])
            # TF2F preserves the TF2 selection/legacy sidecar schema. Its actual
            # candidate identity comes from the pinned campaign/match report.
            assert r['rng_before_sha256']==s['rng_before_sha256'] and s['mode']==('A' if row['variant']=='A' else 'TF2')
            if frame is None or frame['time']!=r['time']:
                if frame is not None:assert seen==set(frame['agents'])
                frame=next(decisions);assert frame['time']==r['time'];seen=set()
            assert r['agent'] not in seen;seen.add(r['agent']);d=frame['agents'][r['agent']];view=d['observation']
            assert view['time']==r['time'] and view['parent']==r['asset'] and d['original_action']==r['raw_nn_action']
            measurement=dict(requested_index=r['requested_index'],candidates=r['candidates'])
            observation={k:view[k] for k in ('time','parent','friends','enemy_tracks')}
            before=digest([measurement,observation]);result=choose(measurement,observation)
            assert digest([measurement,observation])==before
            own=source.legacy.choose(r,r['own_observed_missiles']);shared=source.legacy.choose(r,s['missiles'])
            assert r['decision']==(own if row['variant']=='A' else shared)
            counts['actor_decisions']+=1;counts['fallback_opportunities']+=shared['chosen_target'] is not None
            counts['fallback_multiple_eligible']+=len(shared['eligible_targets'])>=2
            counts['original_fireable']+=result['trigger'];counts['escort_dead']+=result['reason']=='escort_dead'
            if result['trigger']:
                assert r['effective_gates']['fire_accepted'] is True
                counts['original_fire_commands_verified']+=1
                counts['multiple_eligible']+=len(result['eligible_targets'])>=2
                counts['ranking_changes']+=result['changed']
                if result['chosen_target'] is not None:
                    selected=next(c for c in result['geometry'] if c['selected']);winner=next(c for c in result['geometry'] if c['action_target']==result['chosen_target'])
                    assert winner['distance_m']<=selected['distance_m']
                    event=dict(seed=row['seed'],color=row['color'],opponent=row['opponent'],variant=row['variant'],
                        time_s=r['time'],asset=r['asset'],agent=r['agent'],original_target=selected['action_target'],
                        proposed_target=winner['action_target'],eligible_targets=result['eligible_targets'],changed=result['changed'],
                        original_escort_distance_m=selected['distance_m'],proposed_escort_distance_m=winner['distance_m'],
                        original_r_norm=selected['r_norm'],proposed_r_norm=winner['r_norm'],input_sha256=before,
                        original_match=str(dest.relative_to(ROOT)))
                    events.append(event)
                    if result['changed']:cases.append(dict(event=event,measurement=measurement,observation=observation,result=result))
            tags=[]
            if result['changed']:tags.append('changed_'+row['color']+'_'+row['opponent'])
            elif result['trigger'] and len(result['eligible_targets'])==1:tags.append('single_eligible_control')
            elif not result['trigger'] and r['requested_index']<0:tags.append('target_zero_control')
            # Select from normal A, ordered by identity/time, never by score/outcome.
            if row['variant']=='A':
                for tag in tags:
                    candidate=dict(category=tag,seed=row['seed'],color=row['color'],opponent=row['opponent'],variant='A',time_s=r['time'],
                        asset=r['asset'],agent=r['agent'],source_match=str(dest.relative_to(ROOT)),input_sha256=before,
                        measurement=copy.deepcopy(measurement),observation=copy.deepcopy(observation),result=result)
                    key=(row['seed'],row['color'],row['opponent'],r['time'],r['asset'])
                    if tag not in sample or key<sample[tag][0]:sample[tag]=(key,candidate)
        if frame is not None:assert seen==set(frame['agents'])
        assert next(decisions,None) is None and counts['actor_decisions']==row['decision']['policy_calls']
        groups[(row['variant'],row['opponent'])].update(counts)
        summaries.append(dict(seed=row['seed'],color=row['color'],opponent=row['opponent'],variant=row['variant'],counts=dict(counts),
            selected_cases=[v[1] for v in sample.values()]))
        if i%16==0:print('Actor観測・射撃条件・護衛距離:',i,'/160',flush=True)
    categories=['changed_Red_H4','changed_Blue_H4','changed_Red_BenchMark','changed_Blue_BenchMark','single_eligible_control','target_zero_control']
    allcases=[c for row in summaries for c in row['selected_cases']]
    save('diagnostic_case_pool.json',allcases)
    selected=[]
    for tag in categories:
        subset=[c for c in allcases if c['category']==tag]
        if subset:selected.append(min(subset,key=lambda c:(c['seed'],c['color'],c['opponent'],c['time_s'],c['asset'])))
    save('changed_inputs.json',cases);save('diagnostic_cases.json',selected)
    save('match_counts.json',[{k:v for k,v in x.items() if k!='selected_cases'} for x in summaries])
    with (HERE/'fireable_decisions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(events[0]),lineterminator='\n');writer.writeheader();writer.writerows(events)
    save('source_verification.json',dict(status='passed',source_files=source.legacy.SOURCES,
        source_analysis_sha256=source.sha(SOURCE),source_design_sha256=source.sha(HERE/'design.json'),
        geometry_source='Actor ourMotion and lastTrackInfo both transformed to getLocalCRS by pinned Agent; no trace truth read'))
    answer=dict(status='complete_shadow_analysis_not_performance',checked_at=datetime.now(timezone.utc).isoformat(),
        existing_matches_checked=len(matches),existing_pairs=80,groups=[dict(variant=k[0],opponent=k[1],**dict(v)) for k,v in sorted(groups.items())],
        changed_inputs_saved=len(cases),diagnostic_cases=len(selected),missing_case_categories=sorted(set(categories)-{c['category'] for c in selected}),
        selection_rule='smallest seed/color/opponent/time/asset per predefined category from A; no score/outcome filtering',
        performance_samples_added=0,actual_new_fire_commands=0,new_matches_started=0,new_forwards_started=0,
        auto_adopt=False,selection_status='no_candidate_selected',old_TF2F_selection_preserved=True,
        causal_scope='fixed recorded trajectory decision recomputation; no future trajectory or outcome measured')
    save('analysis.json',answer)
    print('固定軌跡の規則診断:',answer['groups'],flush=True)

if __name__=='__main__':main()
