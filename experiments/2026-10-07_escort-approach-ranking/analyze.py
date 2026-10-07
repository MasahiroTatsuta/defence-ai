"""Recompute frozen EP2 on all80 normal-A trajectories, never evaluate futures."""
import copy
import csv
import hashlib
import importlib.util
import itertools
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from selection_probe import choose

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SOURCE=ROOT/'experiments/2026-10-07_ep1-postmortem'
spec=importlib.util.spec_from_file_location('ep1_source_reader',SOURCE/'analyze.py')
source=importlib.util.module_from_spec(spec);spec.loader.exec_module(source)
read,pin,rows=source.read,source.pin,source.rows
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def save(n,v):(HERE/n).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    d=read(HERE/'design.json');pin(HERE/'design.json');pin(HERE/'selection_probe.py',d['rule_sha256'])
    pin(ROOT/d['source_proof_path'],d['source_proof_sha256']);pin(ROOT/d['source_final_path'],d['source_final_sha256'])
    prior=read(SOURCE/'verification.json');assert prior['status']=='passed'
    for n,h in prior['files_sha256'].items():pin(SOURCE/n,h)
    pin(SOURCE/'analyze.py',read(SOURCE/'source_verification.json')['implementation_sha256'])
    matches,proof,_=source.load();matches=[(m,p) for m,p in matches if m['variant']=='A'];assert len(matches)==80
    baseline=ROOT/'experiments/2026-10-03_tf1-resumption/manifest.json';pin(baseline)
    manifest=read(baseline)
    agent=source.ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798/payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py'
    pin(agent,manifest['base_spec']['agent_files']['R8ContestPyAgentSample01.py'])
    helper=agent.parents[3]/'helpers/experiment_runtime.py'
    pin(helper,manifest['helper_sha256']['experiment_runtime.py'])
    cases, events, selected, counts_by_group, match_counts=[],[],{},defaultdict(Counter),[]
    for i,(m,path) in enumerate(matches,1):
        for n in ('ep1.jsonl.gz','fallback.jsonl.gz'):pin(path/n,m['files_sha256'][n])
        counts=Counter()
        for e,r in itertools.zip_longest(rows(path/'ep1.jsonl.gz'),rows(path/'fallback.jsonl.gz')):
            assert e is not None and r is not None and (e['time'],e['agent'],e['asset'])==(r['time'],r['agent'],r['asset'])
            assert e['mode']=='A' and r['variant']=='A' and not e['changed'] and not r['changed']
            assert e['raw_nn_action']==e['effective_deploy_action']==r['raw_nn_action']==r['effective_deploy_action']
            measurement={k:r[k] for k in ('requested_index','candidates')};obs=e['observation']
            before=digest([measurement,obs]);decision=choose(measurement,obs)
            assert digest([measurement,obs])==before
            counts['actor_decisions']+=1;counts['original_fireable']+=decision['trigger']
            counts['closing_eligible']+=bool(decision['eligible_targets'])
            counts['changes']+=decision['changed'];counts[decision['reason']]+=1
            if decision['trigger']:assert r['effective_gates']['fire_accepted']
            if decision['trigger']:
                event=dict(seed=m['seed'],color=m['color'],opponent=m['opponent'],time_s=e['time'],asset=e['asset'],
                    original_target=r['raw_nn_action'][0]['target'],proposed_target=decision['chosen_target'],changed=decision['changed'],
                    closing_eligible_count=len(decision['eligible_targets']),reason=decision['reason'],input_sha256=before,
                    source_match=str(path.relative_to(ROOT)))
                events.append(event)
                if decision['changed']:cases.append(dict(event=event,measurement=copy.deepcopy(measurement),observation=copy.deepcopy(obs),decision=decision))
            tags=[]
            if decision['changed']:tags.append('changed_'+m['color']+'_'+m['opponent'])
            if decision['reason']=='original_already_nearest_closing' and len(decision['eligible_targets'])==1:tags.append('single_closing_original_control')
            if decision['reason']=='no_closing_eligible_preserve_original':tags.append('no_closing_eligible_control')
            if r['requested_index']<0:tags.append('target_zero_control')
            if not decision['trigger'] and r['requested_index']>=0:tags.append('original_gate_failed_control')
            if decision['reason']=='escort_dead':tags.append('escort_dead_control')
            for tag in tags:
                assert tag in d['diagnostic_categories']
                key=(m['seed'],m['color'],m['opponent'],e['time'],e['asset'])
                if tag not in selected or key<selected[tag][0]:
                    selected[tag]=(key,dict(category=tag,seed=m['seed'],color=m['color'],opponent=m['opponent'],time_s=e['time'],asset=e['asset'],
                        agent=e['agent'],source_match=str(path.relative_to(ROOT)),input_sha256=before,
                        measurement=copy.deepcopy(measurement),observation=copy.deepcopy(obs),decision=decision))
        assert counts['actor_decisions']==m['decision']['policy_calls']==m['ep1']['records']
        assert counts['original_fireable']==m['own_fire_commands']
        counts_by_group[(m['opponent'],m['color'])].update(counts)
        match_counts.append(dict(seed=m['seed'],color=m['color'],opponent=m['opponent'],**dict(counts)))
        if i%8==0:print('全通常Aの固定軌跡EP2診断:',i,'/80',flush=True)
    chosen=[selected[t][1] for t in d['diagnostic_categories'] if t in selected]
    save('changed_inputs.json',cases);save('diagnostic_cases.json',chosen);save('match_counts.json',match_counts)
    with (HERE/'fireable_decisions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(events[0]),lineterminator='\n');w.writeheader();w.writerows(events)
    missing=[t for t in d['diagnostic_categories'] if t not in selected]
    conditions=[]
    for key in sorted({(c['seed'],c['color'],c['opponent']) for c in chosen}):
        cs=[c for c in chosen if (c['seed'],c['color'],c['opponent'])==key]
        conditions.append(dict(condition=len(conditions),seed=key[0],color=key[1],opponent=key[2],
            anchor=cs[0]['source_match'],categories=[c['category'] for c in cs]))
    diagnostic_stages=[]
    for phase,modes in [(1,['A_reference','EP2_readonly']),(2,['A','EP2'])]:
        schedule=[dict(index=i*2+k,phase=phase,condition=c['condition'],seed=c['seed'],color=c['color'],opponent=c['opponent'],variant=mode)
                  for i,c in enumerate(conditions) for k,mode in enumerate(modes)]
        diagnostic_stages.append(dict(phase=phase,name='readonly' if phase==1 else 'behavior',matches=len(schedule),schedule=schedule,
            each_pair_same_Notebook_CPU=True,first_pair_alone=True,maximum_parallel_after_first=2,
            original_anchor_full_streams_exact=True,missing_categories=missing,
            gate='all original/candidate gate checks, observed vectors/strict closing rank, masks/NN/hidden/RNG/bytes and limits verified; readonly full equality; behavior exact prechange prefix/unchanged full equality'))
    schedule=[]
    for i,seed in enumerate(d['exploration_seeds']):
        for j,color in enumerate(('Red','Blue')):
            for k,opponent in enumerate(('H4','BenchMark')):
                modes=['A','EP2'] if (i+j+k)%2==0 else ['EP2','A']
                for mode in modes:schedule.append(dict(index=len(schedule),seed=seed,color=color,opponent=opponent,variant=mode))
    assert len(schedule)==160
    validation=dict(candidate='EP2',status='planned_not_implemented_or_started',design_sha256=source.sha(HERE/'design.json'),rule_sha256=d['rule_sha256'],
        conditions=conditions,diagnostic_categories=d['diagnostic_categories'],missing_diagnostic_categories=missing,
        stages=diagnostic_stages+[dict(phase=3,name='fresh_CPU_performance',seeds=d['exploration_seeds'],matches=160,schedule=schedule,
            each_pair_same_Notebook_CPU=True,matches_per_Notebook=8,notebooks=20,maximum_parallel=2,
            gate='only after every selected diagnostic raw verified and all observed categories represented; unobserved escort-dead guard fixture passed and runtime no-override assertion installed')],
        diagnostic_matches=4*len(conditions),performance_matches=160,total_before_confirmation=4*len(conditions)+160,
        unobserved_guard_categories=missing,
        unobserved_guard_policy='escort_dead_control absent in all80 A trajectories: explicit offline guard fixture and runtime no-override check, not fabricated Actor/NN input or measured live case; any other missing category blocks implementation',
        baseline='ordinary A/L50; no EP1/TF1/TF2/TF2F intervention',
        primary=dict(opponent='H4',unit='20 seed Red/Blue mean paired differences EP2-A',effect='mean(d_i)',SE='sample_stdev(d_i)/sqrt(20)',
            candidate_gate='effect>0 and effect>=2SE and SE>0, errors0, no negative2SE opponent/side flag; independent confirmation candidate only',
            zero_SE='never select positive degenerate estimate; negative difference is deterioration'),
        negative_flags='for each H4/BenchMark and pooled/Red/Blue: difference<0 and difference<=-2SE',
        independent_confirmation=dict(only_after_full_exploration_positive_gate=True,seeds=d['confirmation_seeds'],rule_unchanged=True,auto_adopt=False,started=False),
        limits=dict(action_seconds=3.0,memory_gib=7.5,vCPU_max=4,match_outer_seconds=1800,Notebook_seconds=21600,CPU=True,private=True,internet=False),
        docker_image=d['docker_image'],fixed_weight_sha256=d['fixed_weight_sha256'],
        safeguards=['all source/code/input/version/weight hashes pinned; fetch_kernel.py saved versions only','first pair before rest; max2 lanes',
            'no CPU lottery/retry or NN discrepancy tolerance; evidence before assertion','strict full source A reference and sameCPU diagnostic pair; old A never substituted as paired match',
            'error/missing/NaN/limits stops new starts; recover other active output','private new slug absence and live Input versions verified before POST once',
            'no score-based early stop/seed changes; preserve old failures and locks','natural observation/ammo/history/hidden; no local ASRC/Ray/torch/pickle'],
        unverified=['Agent/runtime/Notebook/controller connection','real NN sidecar neutrality/cold-start/strict original reproduction','target-only deployment/approval/flight dynamics','CPU strength/confirmation','remaining submission conditions'],
        new_matches_started=0,new_forwards_started=0,performance_samples_added=0,selection_status='no_candidate_selected',auto_adopt=False)
    save('validation_plan.json',validation)
    save('source_verification.json',dict(status='passed',files=source.SOURCES,implementation_sha256=source.sha(Path(__file__)),
        design_sha256=source.sha(HERE/'design.json'),rule_sha256=d['rule_sha256'],
        geometry_source='existing Actor makeObs ourMotion and Track3D transformed to getLocalCRS; no trace truth read'))
    total=Counter()
    for counts in counts_by_group.values():total.update(counts)
    result=dict(status='complete_A_shadow_only_not_performance',observed_at=datetime.now(timezone.utc).isoformat(),
        source_A_matches=80,source_pairs=80,counts=dict(total),groups=[dict(opponent=k[0],color=k[1],**dict(v)) for k,v in sorted(counts_by_group.items())],
        changed_inputs=len(cases),diagnostic_cases=len(chosen),diagnostic_conditions=len(conditions),missing_categories=missing,
        rule_frozen_commit='534ce7b',new_matches=0,new_forwards=0,new_shots_measured=0,new_outcomes_measured=0,
        performance_samples_added=0,selection_status='no_candidate_selected',auto_adopt=False,
        interpretation='recorded A trajectory recomputation only; future trajectory/fire/strength unmeasured')
    save('analysis.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
