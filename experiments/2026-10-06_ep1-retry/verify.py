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
from ep1_runtime import Ep1Runtime, internal_variant
from ep1_validate import transformed
from ep1_verify import independent_decision, ep1_inspector, equal_full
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
    agent = SimpleNamespace(getFullName=lambda:name,manager=manager,parents={'p':parent},lastTrackInfo=tracks,
        action_mask=mask,use_Rmax_fire=True,use_action_mask=True,use_our_missile_range=True,maxEnemyNum=5,
        ourObservables=[Json({'weapon':{'missiles':missiles}})],actionInfos={asset:SimpleNamespace(lastShotTimes=history)},
        shotThresholdTable=[threshold],shotIntervalTable=[interval],maxSimulShot=candidates[0]['max_simultaneous'] if candidates else 4)
    # Fake only the simulator interfaces; execute the real cached gate arithmetic
    # and generated begin_deploy selection/update implementation.
    with tempfile.TemporaryDirectory() as temp:
        runtime = Ep1Runtime(temp,SimpleNamespace(ids={}),mode,lambda:'0'*64,'Red')
        runtime.views[name]=copy.deepcopy(o)
        runtime.cache_time[name]=now
        runtime.range_cache[name]={c['target_truth']:c['r_norm'] for c in candidates}
        runtime.pending[name]=dict(time=now,deploy_seen=False,applied_action=copy.deepcopy(action),gates={},changed=False)
        original = copy.deepcopy([action,history,runtime.views])
        effective = runtime.begin_deploy(agent,action)
        result=choose(m,o)
        expected=copy.deepcopy(action)
        if mode == 'EP1' and result['chosen_target'] is not None:expected[0]['target']=result['chosen_target']
        assert effective == expected and [action,history,runtime.views] == original
        assert len(calls) == len(candidates), 'extra launchability calls'
        recorded=runtime.fallback_pending[name]
        assert recorded['raw_nn_action'] == action and recorded['effective_deploy_action'] == effective
        if mode == 'EP1':assert recorded['decision'] == result
        if mode == 'A_reference':assert not runtime.ep1_pending
        else:assert runtime.ep1_pending[name]['decision'] == result
        runtime.stream.close();runtime.fallback_stream.close();runtime.pipeline_stream.close()
        if runtime.ep1_stream is not None:runtime.ep1_stream.close()


def main():
    p=plan();tests=[]
    for path in HERE.glob('*.py'):ast.parse(path.read_text())
    for j in p['jobs']:
        cells=codes(read(ROOT/j['notebook']));assert len(cells)==4
        for cell in cells:ast.parse(cell)
        assert cells[3]==(HERE/'run_batch.py').read_text()
    transformed();ep1_inspector();tests.append('all26_notebooks_and_AST_insertions')
    changed=read(PROPOSAL/'changed_inputs.json');cases=read(PROPOSAL/'diagnostic_cases.json')
    for case in changed:
        assert independent_decision(case['measurement'],case['observation']) == case['result']
    for case in cases:
        for mode in ('A_reference','EP1_readonly','A','EP1'):runtime_fixture(case,mode)
    tests.append('194_geometry_ranks_and24_real_adapter_gate_fixtures')
    m,o=copy.deepcopy([changed[0]['measurement'],changed[0]['observation']])
    selected=next(c for c in m['candidates'] if c['selected'])
    for gate in selected['gates']:
        mm=copy.deepcopy(m);c=next(c for c in mm['candidates'] if c['selected']);c['gates'][gate]=False;c['all_pass']=False
        assert not choose(mm,o)['trigger']
    for change in ('missing','ambiguous','nonfinite','correspondence'):
        mm,oo=copy.deepcopy([m,o])
        if change=='missing':oo['friends']={}
        elif change=='ambiguous':oo['friends']['another_escort']=copy.deepcopy(next(f for f in oo['friends'].values() if f['initial_missiles']==0))
        elif change=='nonfinite':oo['enemy_tracks'][0]['pos'][0]=float('nan')
        else:oo['enemy_tracks'][0]['truth']='wrong-id'
        try:choose(mm,oo)
        except ValueError:pass
        else:raise AssertionError('invalid observed geometry accepted: '+change)
    # Exact distance ties resolve by raw range, then current observation index.
    mm,oo=copy.deepcopy([m,o])
    for c in mm['candidates']:
        if c['all_pass']:oo['enemy_tracks'][c['index']]['pos']=[1.,2.,3.];c['r_norm']=0.1
    assert choose(mm,oo)['chosen_target']==min(c['action_target'] for c in mm['candidates'] if c['all_pass'])
    tests.append('six_original_failed_gates_invalid_geometry_and_ties')
    for anchor in p['anchors'].values():
        dest=ROOT/anchor['path'];row=next(r for r in read(dest.parents[4]/'recovery_report.json')['matches'] if r['directory'].endswith(dest.name))
        checked=check_outputs(dest,row);assert original_inspect(dest,row,checked)==row['fallback']
        assert equal_full(dest,dest)
    tests.append('four_real_saved_A_baseline_raw_regressions')
    tensor=['tensor','<f4',[1,2],base64.b64encode(struct.pack('<ff',1.,2.)).decode()]
    assert floats(tensor)==[1.,2.] and squeeze_tensors(tensor)==['array','<f4',[2],tensor[3]]
    invalid=copy.deepcopy(tensor);invalid[2]=[1,3]
    try:list(arrays(invalid))
    except AssertionError:pass
    else:raise AssertionError('invalid NN array shape accepted')
    mapping=dict(forbidden=[False,True],slots=[{},{}],heads=[])
    assert inspect_logits([0.,-math.inf],mapping,[0.])['valid']
    for logits,hidden in (([-math.inf,0.],[0.]),([math.nan,0.],[0.]),([0.,math.inf],[0.]),([0.,-math.inf],[math.nan])):
        assert not inspect_logits(logits,mapping,hidden)['valid']
    tests.append('byte_shape_mask_negative_inf_NaN_hidden_rejections')
    from capture_fixture import run
    assert run()['extra_forwards']==0
    tests.append('stochastic_capture_and_full_check_nn_six_stub_forwards_six_corruptions_rejected')
    regression=read(HERE/'checker_regression.json')
    assert regression['status']=='passed' and regression['real_completed_reference_NN_calls']==1548
    assert len(regression['reference_corruptions_rejected'])==5
    tests.append('real124_complete_checker_regression_1548_NN_and_UUID_relationships')
    completed=set();attempted=set();jobs=[]
    while len(completed)<26:
        ready=ready_jobs(p,completed,[],attempted,False)
        assert 0<len(ready)<=2 and len({j['lane'] for j in ready})==len(ready)
        for j in ready:
            assert set(j['requires'])<=completed
            if j['phase']==2:assert set(range(1,4))<=completed
            if j['phase']==3:assert set(range(1,7))<=completed
        attempted.update(j['job'] for j in ready);completed.update(j['job'] for j in ready);jobs.extend(ready)
    assert sum(j['planned_matches'] for j in jobs)==176
    assert not ready_jobs(p,set(),[],set(),True)
    assert not ready_jobs(p,set(),[],{1},False)
    assert not ready_jobs(p,set(),[p['jobs'][0]],{1},False)
    tests.append('all176_stage_order_max2_stop_and_no_POST_repeat')
    reports=[]
    for job in p['jobs']:
        rows=[]
        for card in job['schedule']:
            i=card['seed']-26100610
            difference=0.02+0.001*i
            rows.append(dict(card,score=0.4+(difference if card['variant']=='EP1' else 0.)))
        reports.append(dict(status='job_complete_raw_verified',campaign_id=p['campaign_id'],error_matches=0,
                            job=job['job'],phase=job['phase'],completed_matches_verified=len(rows),matches=rows))
    assert aggregate(reports[:-1],p)['statistics_status']=='not_evaluable'
    result=aggregate(reports,p)
    assert result['independent_confirmation_eligible'] and result['primary']=='no_candidate_selected' and not result['auto_adopt']
    expected=__import__('statistics').stdev(0.02+0.001*i for i in range(20))/math.sqrt(20)
    assert math.isclose(result['statistics']['H4']['paired_se'],expected,rel_tol=1e-12)
    for r in reports:
        for row in r['matches']:row['score']=0.5+(0.0625 if row['variant']=='EP1' else 0.)
    assert not aggregate(reports,p)['independent_confirmation_eligible'], 'zeroSE selected'
    for r in reports:
        for row in r['matches']:row['score']=0.5-(0.0625 if row['variant']=='EP1' else 0.)
    assert aggregate(reports,p)['negative2SE_flags']
    tests.append('paired20_seed_SE_incomplete_zeroSE_and_deterioration')
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],tests=tests,
        test_groups=len(tests),actual_ASRC_Ray_torch_executed=False,new_matches_started=0,
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')}))
    print('軽量検査合格:',len(tests),'群。実CPU/NN互換性はKaggleで未確認。')


if __name__ == '__main__':main()
