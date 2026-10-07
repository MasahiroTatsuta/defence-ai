"""Meaningful stdlib/stub checks; never executes Ray/ASRC/torch on Mac."""
import ast
import base64
import copy
import math
import struct
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from campaign_common import *
sys.path.append(str(FROZEN/'helpers'))
from selection_probe import choose
from ep2_runtime import Ep2Runtime, internal_variant
from ep2_validate import transformed
from ep2_verify import independent_decision, ep2_inspector, equal_full, diagnostic_pair, check_nn
from check_outputs import check_outputs
from fallback_verify import inspect as original_inspect
from nn_tree import arrays, floats, squeeze_tensors
from logits_check import inspect as inspect_logits
from controller import ready_jobs
from verify_campaign import aggregate


class Json:
    def __init__(self, value):self.value=value
    def __call__(self):return self.value
    def contains_p(self, key):return key == '/weapon/missiles'
    def at_p(self, key):return [Json(v) for v in self.value['weapon']['missiles']]
    def at(self, key):return Json(self.value[key])


def runtime_fixture(case, mode):
    m,o = copy.deepcopy([case['measurement'],case['observation']])
    candidates = m['candidates'];now = o['time'];name = 'fixture_actor';asset=o['parent']
    tracks = [SimpleNamespace(truth=c['target_truth'],to_json=lambda t=t:copy.deepcopy(t)) for c,t in zip(candidates,o['enemy_tracks'])]
    calls=[]
    parent = SimpleNamespace(getFullName=lambda:asset,isAlive=lambda:True,
        isLaunchableAt=lambda t:(calls.append(t.truth) or next(c['gates']['launchable'] for c in candidates if c['target_truth']==t.truth)))
    manager = SimpleNamespace(getElapsedTime=lambda:now,getTime=lambda:now,getEpoch=lambda:0.)
    history = {c['target_truth']:now-c['elapsed_since_shot'] for c in candidates if c['history_registered']}
    count = candidates[0]['flying_missiles'] if candidates else 0
    missiles = [dict(isAlive=True,hasLaunched=True,fullName=f'{asset}/missile{i}',target={'truth':'opaque-engaged'}) for i in range(count)]
    threshold = candidates[0]['shot_threshold'] if candidates else 0.5
    interval = candidates[0]['shot_interval'] if candidates else 0.
    action = [dict(target=m['requested_index']+1,turn=4,pitch=5,shotThreshold=0,shotInterval=0)]
    mask = [{key:[1]*max(value+1,6) for key,value in action[0].items()}]
    for c in candidates:mask[0]['target'][c['action_target']]=int(c['gates']['mask_ok'])
    agent = SimpleNamespace(getFullName=lambda:name,manager=manager,parents={'p':parent},lastTrackInfo=tracks,
        action_mask=mask,use_Rmax_fire=True,use_action_mask=True,use_our_missile_range=True,maxEnemyNum=5,
        ourObservables=[Json({'weapon':{'missiles':missiles}})],actionInfos={asset:SimpleNamespace(lastShotTimes=history)},
        shotThresholdTable=[threshold],shotIntervalTable=[interval],maxSimulShot=candidates[0]['max_simultaneous'] if candidates else 4)
    # Fake only the simulator interfaces; execute the real cached gate arithmetic
    # and generated begin_deploy selection/update implementation.
    with tempfile.TemporaryDirectory() as temp:
        runtime = Ep2Runtime(temp,SimpleNamespace(ids={}),mode,lambda:'0'*64,'Red')
        runtime.views[name]=copy.deepcopy(o)
        runtime.cache_time[name]=now
        runtime.range_cache[name]={c['target_truth']:c['r_norm'] for c in candidates}
        runtime.pending[name]=dict(time=now,deploy_seen=False,applied_action=copy.deepcopy(action),gates={},changed=False)
        original = copy.deepcopy([action,history,runtime.views])
        effective = runtime.begin_deploy(agent,action)
        result=choose(m,o)
        expected=copy.deepcopy(action)
        if mode == 'EP2' and result['chosen_target'] is not None:expected[0]['target']=result['chosen_target']
        assert effective == expected and [action,history,runtime.views] == original
        assert len(calls) == len(candidates), 'extra launchability calls'
        recorded=runtime.fallback_pending[name]
        assert recorded['raw_nn_action'] == action and recorded['effective_deploy_action'] == effective
        assert recorded['requested_index']==m['requested_index'] and recorded['candidates']==candidates
        if mode == 'EP2':assert recorded['decision'] == result
        if mode == 'A_reference':assert not runtime.ep2_pending
        else:assert runtime.ep2_pending[name]['decision'] == result
        runtime.stream.close();runtime.fallback_stream.close();runtime.pipeline_stream.close()
        if runtime.ep2_stream is not None:runtime.ep2_stream.close()


def mounted_anchor_regression(p):
    import textwrap
    source=(HERE/'run_batch.py').read_text()
    start=source.index("                anchor = EP_EXEC['anchors']")
    end=source.index('                checked, receipt = fixed_check',start)
    resolver=compile(ast.parse(textwrap.dedent(source[start:end])),'run_batch#actual_cloud_anchor_resolver','exec')
    for key,anchor in p['anchors'].items():
        real=ROOT/anchor['path']
        with tempfile.TemporaryDirectory() as tmp:
            mount=Path(tmp);folder=mount/'notebooks'/anchor['kernel']/anchor['source_run'];folder.mkdir(parents=True)
            (folder/'summary.json').write_text((real.parents[1]/'summary.json').read_text())
            target=folder/anchor['source_match'];target.parent.mkdir();target.symlink_to(real,target_is_directory=True)
            def scope(root):return dict(EP_EXEC=p,card=dict(condition=int(key)),Path=lambda x:root if x=='/kaggle/input' else Path(x),read=read,sha=sha)
            namespace=scope(mount);exec(resolver,namespace);assert namespace['local']==target
            empty=mount/'empty';empty.mkdir()
            for bad in (scope(empty),dict(scope(mount),sha=lambda f:'0'*64)):
                try:exec(resolver,bad)
                except AssertionError:pass
                else:raise AssertionError('missing/tampered mount accepted')
            other=mount/'duplicate';other.mkdir();(other/'summary.json').write_text((folder/'summary.json').read_text())
            try:exec(resolver,scope(mount))
            except AssertionError:pass
            else:raise AssertionError('ambiguous mount accepted')


def main():
    import importlib.util
    import inspect
    from unittest.mock import patch
    p=plan();tests=[]
    for path in HERE.glob('*.py'):ast.parse(path.read_text())
    for job in p['jobs']:
        cells=codes(read(ROOT/job['notebook']));assert len(cells)==4
        for cell in cells:ast.parse(cell)
        assert cells[3]==(HERE/'run_batch.py').read_text()
        first=ast.parse(cells[0]);values={n.targets[0].id:ast.literal_eval(n.value) for n in first.body
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('HELPER_FILES','COMP_FILES','EXTRA_FILES','EXTRA_SHA','JOB_SPEC','EP_EXEC','COMP_SPEC')}
        core={**values['HELPER_FILES'],**values['COMP_FILES']}
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in core.items()}==p['core_helper_sha256']
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in values['EXTRA_FILES'].items()}==p['extra_helper_sha256']==values['EXTRA_SHA']
        assert values['COMP_SPEC']==read(RESUME/'manifest.json') and values['EP_EXEC']==read(HERE/'execution.json')
        assert values['JOB_SPEC']=={k:job[k] for k in ('job','phase','planned_matches','schedule')}
    transformed();ep2_inspector();tests.append('30_notebooks_AST_all_embedded_helper_spec_and_stage_cards_exact')
    changed=read(PROPOSAL/'changed_inputs.json');cases=read(PROPOSAL/'diagnostic_cases.json')
    assert len(changed)==101 and len(cases)==8
    for case in changed:
        assert independent_decision(case['measurement'],case['observation'])==case['decision']
        mm,oo=copy.deepcopy([case['measurement'],case['observation']]);before=copy.deepcopy([mm,oo]);expected=choose(mm,oo)
        assert [mm,oo]==before
        mapping={t['truth']:'anonymous'+str(i) for i,t in enumerate(oo['enemy_tracks'])}
        for c in mm['candidates']:c['target_truth']=mapping[c['target_truth']]
        for t in oo['enemy_tracks']:t['truth']=mapping[t['truth']]
        assert choose(mm,oo)==expected
    for case in cases:
        for mode in ('A_reference','EP2_readonly','A','EP2'):runtime_fixture(case,mode)
    tests.append('101_saved_closing_ranks_anonymous_identity_inputs_and32_actual_adapter_fixtures')
    spec=importlib.util.spec_from_file_location('frozen_ep2_guard_test',PROPOSAL/'verify.py');guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
    boundaries,rejected=guard.guard_fixtures();assert len(boundaries)==10 and len(rejected)==9
    mm,oo=copy.deepcopy([changed[0]['measurement'],changed[0]['observation']])
    for mutation in ('dead','no_closing','zero_radial','relative_escort','tie_RNorm','tie_index'):
        m,o=copy.deepcopy([mm,oo]);escort=next(f for f in o['friends'].values() if f['initial_missiles']==0)
        if mutation=='dead':escort.update(alive=False,pos=None,vel=None)
        else:
            for c in m['candidates']:
                if not c['all_pass']:continue
                t=o['enemy_tracks'][c['index']]
                if mutation=='no_closing':t['vel']=[escort['vel'][i]+t['pos'][i]-escort['pos'][i] for i in range(3)]
                elif mutation=='zero_radial':t['vel']=copy.deepcopy(escort['vel'])
                elif mutation=='relative_escort':t['vel']=[-1.,0.,0.];t['pos']=[escort['pos'][0]+100.,escort['pos'][1],escort['pos'][2]];escort['vel']=[2.,0.,0.]
                else:t['pos']=[escort['pos'][0]+100.,escort['pos'][1],escort['pos'][2]];t['vel']=[escort['vel'][0]-1.,escort['vel'][1],escort['vel'][2]];c['r_norm']=.05 if mutation=='tie_RNorm' and not c['selected'] else .1
        expected=choose(m,o);assert independent_decision(m,o)==expected
        if mutation in ('dead','no_closing','zero_radial'):assert expected['chosen_target'] is None and not expected['changed']
        for mode in ('A_reference','EP2_readonly','A','EP2'):runtime_fixture(dict(measurement=m,observation=o),mode)
    selected=next(c for c in mm['candidates'] if c['selected'])
    for gate in selected['gates']:
        m=copy.deepcopy(mm);c=next(c for c in m['candidates'] if c['selected']);c['gates'][gate]=False;c['all_pass']=False
        assert not choose(m,oo)['trigger'] and independent_decision(m,oo)==choose(m,oo)
        # Gate arithmetic is computed from real interfaces; use a coherent
        # threshold/interval fixture when testing its generated deploy hook.
    tests.append('10_boundaries9_invalid_inputs6_failed_original_gates24_adapter_dead_no_closing_relative_tie_guards')
    nn_calls=0
    for i,anchor in p['anchors'].items():
        dest=ROOT/anchor['path'];row=next(r for r in read(dest.parents[4]/'recovery_report.json')['matches'] if r['directory'].endswith(dest.name))
        checked=check_outputs(dest,row);assert original_inspect(dest,row,checked)==row['fallback']
        nn=check_nn(dest,checked);assert nn==row['nn'];nn_calls+=nn['checked_forward_calls']
        condition=next(c['condition_spec'] for stage in read(ROOT/'experiments/2026-10-07_ep2-execution/campaign.json')['jobs'] for c in stage['schedule'] if c.get('condition')==int(i))
        replay=diagnostic_pair(dest,dest,condition,dest,1);assert set(replay['fixed_A_points_verified'])==set(condition['categories'])
        print('保存A原票/全NN/固定点:',int(i)+1,'/6',flush=True)
    # Compare the actual check_nn source with the previously repaired checker;
    # EP2 changes only target selection, not masks/hidden/RNG/byte constraints.
    prior=(TEMPLATE/'ep1_verify.py').read_text();module=ast.parse(prior)
    fn=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='check_nn')
    assert ast.dump(ast.parse(inspect.getsource(check_nn)).body[0])==ast.dump(fn)
    tests.append('six_real_A_raw_full_NN_fixed_points_and_unchanged_corrected_RNG_checker')
    mounted_anchor_regression(p);tests.append('six_actual_cloud_resolvers_missing_tampered_ambiguous_Input_rejected_no102')
    tensor=['tensor','<f4',[1,2],base64.b64encode(struct.pack('<ff',1.,2.)).decode()]
    assert floats(tensor)==[1.,2.] and squeeze_tensors(tensor)==['array','<f4',[2],tensor[3]]
    invalid=copy.deepcopy(tensor);invalid[2]=[1,3]
    try:list(arrays(invalid))
    except AssertionError:pass
    else:raise AssertionError('invalid NN shape accepted')
    mapping=dict(forbidden=[False,True],slots=[{},{}],heads=[])
    assert inspect_logits([0.,-math.inf],mapping,[0.])['valid']
    for logits,hidden in (([-math.inf,0.],[0.]),([math.nan,0.],[0.]),([0.,math.inf],[0.]),([0.,-math.inf],[math.nan])):assert not inspect_logits(logits,mapping,hidden)['valid']
    from capture_fixture import run
    assert run()['extra_forwards']==0;tests.append('actual_stochastic_NN_capture_six_stub_calls_six_corruptions_shape_masks_hidden_rejected')
    from transport_fixture import empty_archive,interrupted_archive,lane_regressions,start_gate_regression
    empty_archive();interrupted_archive();lane_regressions();start_gate_regression()
    tests.append('empty_API6_preserved_GET_resume_tamper_rejected_five_lane_failures_recover_other_stop_POST')
    completed=set();attempted=set();ordered=[]
    while len(completed)<30:
        ready=ready_jobs(p,completed,[],attempted,False);assert 0<len(ready)<=2 and len({j['lane'] for j in ready})==len(ready)
        if not completed:assert [j['job'] for j in ready]==[1]
        for job in ready:
            if job['phase']==2:assert set(range(1,5))<=completed
            if job['phase']==3:assert set(range(1,11))<=completed
        attempted.update(j['job'] for j in ready);completed.update(j['job'] for j in ready);ordered.extend(ready)
    assert sum(j['planned_matches'] for j in ordered)==180
    assert [j['job'] for j in ready_jobs(p,set(range(1,5)),[],set(range(1,5)),False)]==[5]
    for completed,active,attempted,stopped in [(set(),[],{1},False),(set(),[p['jobs'][0]],{1},False),(set(),[],set(),True)]:assert not ready_jobs(p,completed,active,attempted,stopped)
    tests.append('all184_gates_stage_first_pair_alone_max2_failure_stop_no_POST_repeat')
    reports=[]
    for job in p['jobs']:
        rows=[dict(card,score=.4+(.02+.001*(card['seed']-26100710) if card['variant']=='EP2' and job['phase']==3 else 0.)) for card in job['schedule']]
        points=job['schedule'][0].get('condition_spec',{}).get('categories',[])
        reports.append(dict(status='job_complete_raw_verified',campaign_id=p['campaign_id'],error_matches=0,job=job['job'],phase=job['phase'],completed_matches_verified=len(rows),matches=rows,pair_checks=[dict(fixed_A_points_verified=points)]))
    assert aggregate([],p)['diagnostic_matches_verified']==4 and aggregate(reports[:-1],p)['statistics_status']=='not_evaluable'
    for bad in (reports[1:],reports[:1]+reports[2:]):
        try:aggregate(bad,p)
        except AssertionError:pass
        else:raise AssertionError('missing diagnostic accepted')
    result=aggregate(reports,p);assert result['independent_confirmation_eligible'] and result['primary']=='no_candidate_selected' and not result['auto_adopt']
    expected=__import__('statistics').stdev(.02+.001*i for i in range(20))/math.sqrt(20)
    assert math.isclose(result['statistics']['H4']['paired_se'],expected,rel_tol=1e-12)
    for r in reports:
        for row in r['matches']:row['score']=.5+(.0625 if row['variant']=='EP2' else 0.)
    assert not aggregate(reports,p)['independent_confirmation_eligible']
    for r in reports:
        for row in r['matches']:row['score']=.5-(.0625 if row['variant']=='EP2' else 0.)
    assert aggregate(reports,p)['negative2SE_flags']
    tests.append('paired20_seed_SE_missing24_diagnostics_incomplete_zeroSE_and_deterioration_no_adoption')
    from checker_regression import run as regression
    regression();tests.append('fixed310_worker_full4922_NN_2461_decisions_three_pairs_312_host_route_and_guard_receipt_tamper')
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],tests=tests,test_groups=len(tests),
        real_saved_A_NN_calls_checked=nn_calls,actual_ASRC_Ray_torch_executed=False,new_matches_started=0,
        unobserved_dead_escort_guard='fixture and runtime no-override; never fabricated live case',
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')}))
    print('軽量/保存原票検査合格:',len(tests),'群。実EP2対戦はKaggle未実行。',flush=True)


if __name__=='__main__':main()
