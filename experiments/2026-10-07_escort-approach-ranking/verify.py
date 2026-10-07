"""Independent EP2 rank arithmetic and boundary controls; stdlib only."""
import copy
import csv
import hashlib
import gzip
import itertools
import json
import math
import subprocess
from collections import Counter
from pathlib import Path
from selection_probe import choose

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(n):return json.loads((HERE/n).read_text())
def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as s:
        for block in iter(lambda:s.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def independent(case):
    m,o=case['measurement'],case['observation'];selected=[c for c in m['candidates'] if c['selected']]
    if m['requested_index']<0 or not selected or not selected[0]['all_pass']:return None
    escorts=[v for v in o['friends'].values() if v['initial_missiles']==0]
    assert len(escorts)==1
    if not escorts[0]['alive']:return None
    pos,vel=escorts[0]['pos'],escorts[0]['vel'];options=[]
    for c in m['candidates']:
        if not c['all_pass']:continue
        t=o['enemy_tracks'][c['index']]
        dx=[t['pos'][i]-pos[i] for i in range(3)]
        dv=[t['vel'][i]-vel[i] for i in range(3)]
        dot=math.fsum(x*y for x,y in zip(dx,dv))
        if dot<0:options.append((math.sqrt(math.fsum(x*x for x in dx)),c['r_norm'],c['index'],c['action_target']))
    return min(options)[3] if options else None


def fixture():
    m=dict(requested_index=0,candidates=[dict(index=i,action_target=i+1,target_truth='enemy'+str(i),
        all_pass=True,selected=i==0,r_norm=.1) for i in range(2)])
    o=dict(time=0,parent='own',friends={'escort':dict(initial_missiles=0,alive=True,pos=[0.,0.,0.],vel=[0.,0.,0.])},
        enemy_tracks=[dict(truth='enemy0',pos=[10.,0.,0.],vel=[-1.,0.,0.]),dict(truth='enemy1',pos=[5.,0.,0.],vel=[1.,0.,0.])])
    return m,o


def guard_fixtures():
    names=[]
    def expect(name,m,o,target,changed):
        before=copy.deepcopy((m,o));r=choose(m,o)
        assert (m,o)==before and r['chosen_target']==target and r['changed']==changed,name
        names.append(name);return r
    m,o=fixture();expect('nearer_receding_excluded',m,o,1,False)
    m,o=fixture();o['enemy_tracks'][0]['vel']=[1.,0.,0.];o['enemy_tracks'][1]['vel']=[-1.,0.,0.]
    expect('opening_original_to_closing',m,o,2,True)
    m,o=fixture();o['enemy_tracks'][0]['vel']=[1.,0.,0.]
    r=expect('no_closing_preserves_original_valid_shot',m,o,None,False)
    action=[dict(turn=2,pitch=3,target=1,shotInterval=2,shotThreshold=4)]
    applied=copy.deepcopy(action)
    if r['chosen_target'] is not None:applied[0]['target']=r['chosen_target']
    assert applied==action and applied[0]['target']==1
    m,o=fixture();m['requested_index']=-1
    for c in m['candidates']:c['selected']=False
    expect('target0_unchanged',m,o,None,False)
    m,o=fixture();m['candidates'][0]['all_pass']=False;o['enemy_tracks'][1]['vel']=[-1.,0.,0.]
    expect('original_blocked_alternative_valid_unchanged',m,o,None,False)
    m,o=fixture();o['friends']['escort'].update(alive=False,pos=None,vel=None)
    expect('dead_escort_guard_not_live_case',m,o,None,False)
    m,o=fixture();o['friends']['escort']['vel']=[2.,0.,0.];o['enemy_tracks'][0]['vel']=[1.,0.,0.];m['candidates'][1]['all_pass']=False
    expect('relative_velocity_uses_escort_motion',m,o,1,False)
    m,o=fixture()
    for t in o['enemy_tracks']:t['vel']=[0.,1.,0.]
    expect('zero_dot_transverse_excluded',m,o,None,False)
    m,o=fixture();o['enemy_tracks'][1].update(pos=[10.,0.,0.],vel=[-1.,0.,0.]);m['candidates'][1]['r_norm']=.05
    expect('equal_distance_raw_RNorm_tie',m,o,2,True)
    m['candidates'][1]['r_norm']=.1;expect('equal_distance_RNorm_index_tie',m,o,1,False)
    rejected=[]
    mutators=[('velocity_missing',lambda m,o:o['enemy_tracks'][0].update(vel=None)),
        ('velocity_nan',lambda m,o:o['enemy_tracks'][0].update(vel=[float('nan'),0.,0.])),
        ('position_inf',lambda m,o:o['enemy_tracks'][0].update(pos=[float('inf'),0.,0.])),
        ('position_shape',lambda m,o:o['enemy_tracks'][0].update(pos=[1.,0.])),
        ('distance_zero',lambda m,o:o['enemy_tracks'][0].update(pos=[0.,0.,0.])),
        ('raw_range_nan',lambda m,o:m['candidates'][0].update(r_norm=float('nan'))),
        ('identity_mismatch',lambda m,o:o['enemy_tracks'][0].update(truth='other')),
        ('escort_ambiguous',lambda m,o:o['friends'].update(other=copy.deepcopy(o['friends']['escort']))),
        ('escort_missing',lambda m,o:o['friends'].clear())]
    for name,mutate in mutators:
        m,o=fixture();mutate(m,o)
        try:choose(m,o)
        except ValueError:rejected.append(name)
        else:raise AssertionError(name)
    return names,rejected


def main():
    d,a,p,proof=[read(n) for n in ('design.json','analysis.json','validation_plan.json','source_verification.json')]
    assert sha(HERE/'selection_probe.py')==d['rule_sha256']==proof['rule_sha256']
    assert sha(HERE/'design.json')==proof['design_sha256']==p['design_sha256']
    assert sha(HERE/'analyze.py')==proof['implementation_sha256']
    for n,v in proof['files'].items():assert sha(ROOT/n)==v['sha256'] and (ROOT/n).stat().st_size==v['bytes'],n
    cases=read('changed_inputs.json');selected=read('diagnostic_cases.json')
    assert len(cases)==101 and len(selected)==8
    for case in cases:
        m,o=case['measurement'],case['observation'];before=digest([m,o])
        r=choose(m,o);assert r==case['decision'] and digest([m,o])==before==case['event']['input_sha256']
        assert independent(case)==r['chosen_target']
        changed_m,changed_o=copy.deepcopy(m),copy.deepcopy(o)
        mapping={t['truth']:'anonymous'+str(i) for i,t in enumerate(changed_o['enemy_tracks'])}
        for c in changed_m['candidates']:c['target_truth']=mapping[c['target_truth']]
        for t in changed_o['enemy_tracks']:t['truth']=mapping[t['truth']]
        changed_o['friends']={str(i):v for i,v in enumerate(changed_o['friends'].values())}
        assert choose(changed_m,changed_o)==r,'enemy/friend label invariance'
    for c in selected:
        before=digest([c['measurement'],c['observation']]);assert before==c['input_sha256']
        assert choose(c['measurement'],c['observation'])==c['decision']
        assert independent(c)==c['decision']['chosen_target']
    with (HERE/'fireable_decisions.csv').open() as f:events=list(csv.DictReader(f))
    assert len(events)==822 and sum(e['changed']=='True' for e in events)==101
    assert sum(e['reason']=='no_closing_eligible_preserve_original' for e in events)==242
    pool={tag:[] for tag in d['diagnostic_categories']}
    for e in events:
        if e['changed']=='True':pool['changed_'+e['color']+'_'+e['opponent']].append(e)
        if e['reason']=='no_closing_eligible_preserve_original':pool['no_closing_eligible_control'].append(e)
        if e['reason']=='original_already_nearest_closing' and e['closing_eligible_count']=='1':pool['single_closing_original_control'].append(e)
    # Reconstruct all80 normal-A trajectories with separate arithmetic, including
    # unchanged/no-shot decisions and minimum-identity controls absent from CSV.
    def raw_rows(path):
        with gzip.open(path,'rt') as f:
            for line in f:yield json.loads(line)
    source_minima={};totals=Counter();source_matches=0
    for n in proof['files']:
        if not n.endswith('_A/fallback.jsonl.gz'):continue
        source_matches+=1;path=ROOT/n;_,seed,color,opponent,mode=path.parent.name.split('_')
        for r,e in itertools.zip_longest(raw_rows(path),raw_rows(path.parent/'ep1.jsonl.gz')):
            assert r is not None and e is not None and (r['time'],r['agent'],r['asset'])==(e['time'],e['agent'],e['asset'])
            measurement={k:r[k] for k in ('requested_index','candidates')}
            cs=[c for c in measurement['candidates'] if c['selected']]
            trigger=r['requested_index']>=0 and bool(cs) and cs[0]['all_pass']
            winner=independent(dict(measurement=measurement,observation=e['observation']))
            changed=winner is not None and winner!=r['raw_nn_action'][0]['target']
            totals['actor_decisions']+=1;totals['original_fireable']+=trigger
            totals['closing_eligible']+=winner is not None;totals['changes']+=changed
            tags=[]
            if changed:tags.append('changed_'+color+'_'+opponent)
            if r['requested_index']<0:tags.append('target_zero_control')
            if r['requested_index']>=0 and not trigger:tags.append('original_gate_failed_control')
            if trigger:
                escort=[v for v in e['observation']['friends'].values() if v['initial_missiles']==0][0]
                if not escort['alive']:tags.append('escort_dead_control')
                elif winner is None:
                    totals['no_closing_eligible_preserve_original']+=1;tags.append('no_closing_eligible_control')
                elif not changed:
                    totals['original_already_nearest_closing']+=1
                    count=0
                    for c in measurement['candidates']:
                        if not c['all_pass']:continue
                        t=e['observation']['enemy_tracks'][c['index']]
                        product=math.fsum((t['pos'][j]-escort['pos'][j])*(t['vel'][j]-escort['vel'][j]) for j in range(3))
                        count+=product<0
                    if count==1:tags.append('single_closing_original_control')
            key=(int(seed),color,opponent,r['time'],r['asset'])
            for tag in tags:
                if tag not in source_minima or key<source_minima[tag]:source_minima[tag]=key
    assert source_matches==80
    for key,count in totals.items():assert count==a['counts'][key],(key,count)
    assert len(source_minima)==8
    for c in selected:assert source_minima[c['category']]==(c['seed'],c['color'],c['opponent'],c['time_s'],c['asset'])
    names,rejected=guard_fixtures()
    assert a['missing_categories']==p['unobserved_guard_categories']==['escort_dead_control']
    assert p['diagnostic_matches']==24 and p['performance_matches']==160 and p['total_before_confirmation']==184
    assert len(p['conditions'])==6 and len({c['anchor'] for c in p['conditions']})==6
    for phase in p['stages'][:2]:
        assert len(phase['schedule'])==12 and len({(r['condition'],r['variant']) for r in phase['schedule']})==12
    schedule=p['stages'][2]['schedule'];assert len(schedule)==160
    assert {r['seed'] for r in schedule}==set(d['exploration_seeds'])
    assert len({(r['seed'],r['color'],r['opponent'],r['variant']) for r in schedule})==160
    assert set(d['exploration_seeds']).isdisjoint(d['confirmation_seeds'])
    old=read('match_counts.json');assert len(old)==80
    assert set(d['exploration_seeds']+d['confirmation_seeds']).isdisjoint({m['seed'] for m in old})
    # Prove the rule was committed before this shadow result, without editing the frozen design.
    for n in ('design.json','selection_probe.py'):
        original=subprocess.check_output(['git','show','534ce7b:'+str((HERE/n).relative_to(ROOT))],cwd=ROOT)
        assert original==(HERE/n).read_bytes()
    result=dict(status='passed',source_files=len(proof['files']),changed_inputs_independent_verified=101,
        anonymous_labels_invariant=True,input_mutations=0,guard_fixtures=names,invalid_inputs_rejected=rejected,
        diagnostic_cases=8,diagnostic_conditions=6,all_A_decisions_independent_verified=totals['actor_decisions'],
        all8_minimum_identity_cases_verified=True,unobserved_dead_escort_fixture_only=True,
        rule_frozen_commit='534ce7b',new_matches=0,new_forwards=0,performance_samples_added=0,
        statistics_status='not_evaluable',selection_status='no_candidate_selected',auto_adopt=False,
        source_verification_sha256=sha(HERE/'source_verification.json'),implementation_sha256=sha(Path(__file__)),
        files_sha256={n:sha(HERE/n) for n in ('design.json','selection_probe.py','analyze.py','analysis.json','diagnostic_cases.json','changed_inputs.json','match_counts.json','fireable_decisions.csv','validation_plan.json')})
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('EP2全入力/独立順位/ラベル不変/境界10・異常9/24診断・160比較仕様:合格',len(proof['files']))


if __name__=='__main__':main()
