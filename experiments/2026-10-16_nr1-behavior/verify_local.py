"""実ZIPのdeployをstdlibスタブで実行。native/NumPy/torch/重みは読まない。"""
import ast
import copy
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
from unittest.mock import patch

from behavior_check import check_decision, prefix, verify_behavior
from binding import select_events, verify_roots
from evidence import Budget, Stream, digest, native, read, rows, save, sha
from native_hooks import NativeHooks, deploy_tree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT/'experiments/2026-10-16_loss-diagnostics-retry2'
sys.path.append(str(OLD))
spec = importlib.util.spec_from_file_location('readonly_fixture_library', OLD/'verify_local.py')
fixture_lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture_lib)
helpers = ROOT/'experiments/2026-10-12_simulator-v110-cpu-smoke/recovered/files/v110_cpu_smoke_20261011T174313Z_c28c9d/v110_runtime_bundle/helpers'
sys.path.append(str(helpers))
TESTS = []
def test(fn): TESTS.append(fn); return fn
rejects = fixture_lib.rejects


class Track(fixture_lib.Track):
    def __init__(self,truth='00000000-0000-0000-0000-000000000000'): super().__init__(truth)


def deploy_case(live=True, alt_raw=.2, alt_age=None, alt_launchable=True, mask=True,
                original_missing=False, **kwargs):
    a,action,calls,namespace = fixture_lib.shot_fixture(**kwargs)
    a.lastTrackInfo = [Track('A'),Track('B')]; a.maxEnemyNum = 5
    a.action_mask = [{'target':[1,1,int(mask),0,0,0]}]
    namespace['Track3D'] = Track
    launch = next(iter(a.parents.values())).isLaunchableAt
    def launchable(t):
        if t.truth == 'A': return launch(t)
        calls.append(('launchable',t.truth)); return alt_launchable
    next(iter(a.parents.values())).isLaunchableAt = launchable
    info = a.actionInfos['F1']
    if original_missing: info.lastShotTimes.pop('A')
    if alt_age is not None: info.lastShotTimes['B'] = a.manager.getTime()-alt_age
    prior = dict(info.lastShotTimes)
    stream = NS(write=lambda r:captured.append(copy.deepcopy(r)))
    hooks = NativeHooks(True,None,stream,live=live); captured = []
    original = copy.deepcopy(action)
    name = a.getFullName()
    row = dict(kind='L50',agent=name,asset='F1',team='Red',time=0.,
        view={'tracks':[{'id':t.truth,'index':i} for i,t in enumerate(a.lastTrackInfo)]},
        original_action=copy.deepcopy(action),applied_action=copy.deepcopy(action),original_action_sha256=digest(action),
        gates={},raw_rnorm={'0':kwargs.get('rnorm',.4),'1':alt_raw},action_mask=a.action_mask,
        last_shot_elapsed_before=hooks.shot_ages(a,prior),epoch_elapsed=float(a.manager.getTime()),
        gate_config=dict(max_enemy=5,max_simultaneous=a.maxSimulShot,interval=10.,threshold=.5))
    hooks.pending[name] = row
    namespace['_diag'] = hooks
    tree,_ = deploy_tree(fixture_lib.deploy_source(),live=live)
    exec(compile(tree,'actual_submission_ZIP#NR1','exec'),namespace)
    with patch('native_hooks.typed',digest):
        namespace['deploy'](a,action)
        hooks.after_deploy(a,action,'L50',prior)
    assert action == original and not hooks.pending
    result, = captured
    check_decision(result,live)
    return a,result,calls


@test
def inherited_unchanged_gate_and_float_contracts():
    for fn in (fixture_lib.normalized_range_rule,fixture_lib.actual_zip_deploy_short_circuit,
               fixture_lib.alternative_queries_and_history,fixture_lib.actual_zip_raw_cache_before_float32,
               fixture_lib.native_epoch_view_contract): fn()


@test
def live_target_timestamp_and_onehot():
    a,row,calls = deploy_case()
    assert row['applied_action'][0]['target'] == 2 and row['original_action'][0]['target'] == 1
    assert row['last_shot_elapsed_after'] == {'A':100.,'B':0.}
    assert a.actionInfos['F1'].target.truth == 'B' and a.last_action_obs['F1'][5] == 1.
    assert calls == [('launchable','A'),('rnorm','A'),('launchable','B')]


@test
def no_shot_or_original_gate_failure():
    cases = [dict(target=0),dict(target=7),dict(launchable=False),dict(flying=2),dict(rnorm=.6),dict(last=95.)]
    for kwargs in cases:
        a,row,calls = deploy_case(**kwargs)
        assert row['original_action'] == row['applied_action'] and row['effective_target'] == 0
        assert not row['NR1_candidates'] and ('launchable','B') not in calls


@test
def alternative_gates_are_short_circuited():
    for kwargs in (dict(mask=False),dict(alt_launchable=False),dict(alt_raw=.7),dict(alt_age=5.)):
        _,row,calls = deploy_case(**kwargs)
        assert row['effective_target'] == 1 and not row['NR1']['changed']
        candidate = row['NR1_candidates'][1]
        assert not candidate['all_pass']
        if kwargs.get('mask') is False: assert calls == [('launchable','A'),('rnorm','A')]
        if kwargs.get('alt_launchable') is False: assert set(candidate['gates']) == {'mask_ok','launchable'}
        if kwargs.get('alt_raw') == .7: assert 'interval_ok' not in candidate['gates']


@test
def ties_raw_double_and_baseline_shadow():
    _,row,_ = deploy_case(alt_raw=.4); assert row['effective_target'] == 1
    _,row,_ = deploy_case(alt_raw=.39999999999999997); assert row['effective_target'] == 2
    a,row,_ = deploy_case(live=False)
    assert row['NR1']['changed'] and row['effective_target'] == 1
    assert row['last_shot_elapsed_after'] == {'A':0.}


@test
def epoch_insertion_and_interval_equality():
    _,row,_ = deploy_case(original_missing=True)
    assert row['last_shot_elapsed_after'] == {'A':100.,'B':0.}
    _,row,_ = deploy_case(alt_age=10.); assert row['effective_target'] == 2
    _,row,_ = deploy_case(alt_age=9.99999999999999); assert row['effective_target'] == 1
    _,row,_ = deploy_case(now=5.,original_missing=True)
    assert row['effective_target'] == 0 and row['last_shot_elapsed_after'] == {'A':5.}


@test
def maneuver_is_same_as_actual_original_deploy():
    live,_,_ = deploy_case(); base,_,_ = deploy_case(live=False)
    li,bi = live.actionInfos['F1'],base.actionInfos['F1']
    assert {k:v for k,v in li.__dict__.items() if k not in ('target','lastShotTimes')} == {k:v for k,v in bi.__dict__.items() if k not in ('target','lastShotTimes')}
    assert live.last_action_obs['F1'][:3] == base.last_action_obs['F1'][:3]
    assert {k:v for k,v in live.observables['F1']['decision'].items() if k != 'Fire'} == {k:v for k,v in base.observables['F1']['decision'].items() if k != 'Fire'}


@test
def history_field_and_gate_tampering_rejected():
    _,good,_ = deploy_case()
    for mutate in (lambda r:r['applied_action'][0].update(turn=1),
                   lambda r:r['last_shot_elapsed_after'].update(A=0.),
                   lambda r:r['native_last_action']['F1'].__setitem__(4,1.),
                   lambda r:r.update(native_target_id='A'),
                   lambda r:r['NR1_candidates'][1]['gates'].update(interval_ok=False),
                   lambda r:r['NR1_candidates'][1].update(raw_rnorm=.4)):
        bad = copy.deepcopy(good); mutate(bad); rejects(lambda:check_decision(bad,True))


@test
def no_duplicate_gate_or_changed_original_source():
    hooks = NativeHooks(True,None,None,live=True)
    hooks.pending['a'] = {'gates':{}}
    a = NS(getFullName=lambda:'a'); hooks.tap(a,'launchable',True)
    rejects(lambda:hooks.tap(a,'launchable',True))
    rejects(lambda:deploy_tree(fixture_lib.deploy_source().replace('self.manager.getTime()','self.manager.getEpoch()'),live=True))
    hooks.raw['a']={'0':.3}; hooks.reset()
    assert hooks.live and not hooks.raw and not hooks.pending and not hooks.views


def stream(dest,name,data):
    (dest/name).unlink(missing_ok=True)
    s = Stream(dest/name,Budget(dest,reserve=0))
    for row in data: s.write(row)
    return s.close()


@test
def exact_prefix_boundary_and_uuid_normalization():
    with tempfile.TemporaryDirectory() as temp:
        a,b = Path(temp)/'a',Path(temp)/'b'; a.mkdir(); b.mkdir()
        for dest,uid,after in ((a,'u1',1.),(b,'u2',2.)):
            save(dest/'track_ids_final.json',{uid:'F1'})
            stream(dest,'common.jsonl.gz',[dict(kind='reset_rng',rng='same'),dict(kind='policy',time=3.,target=uid),
                dict(kind='control',time=3.,value=after),dict(kind='policy',time=6.,value=after)])
            stream(dest,'trace.jsonl.gz',[dict(state={'time':3.,'target':uid}),dict(state={'time':6.,'value':after})])
            stream(dest,'truth_events.jsonl.gz',[dict(time=4.,value=after)])
        assert prefix(a,b,3.)['common.jsonl.gz'] == 2
        rejects(lambda:prefix(a,b,6.))
        stream(b,'common.jsonl.gz',[dict(kind='reset_rng',rng='same'),dict(kind='policy',time=3.,target='u2',value=.30000000000000004)])
        rejects(lambda:prefix(a,b,3.))


def match_fixture(dest,live,change=True):
    dest.mkdir()
    _,row,_ = deploy_case(live=live,alt_raw=.2 if change else .4)
    card = dict(phase='pilot',pair_id='fixture_H4_Red',variant='NR1' if live else 'L50',seed=26101502,
                focal='L50',opponent='H4',color='Red')
    common = [dict(kind='reset_rng',rng='same'),dict(kind='policy',time=0.,agent=row['agent'],policy_kind='L50',
        done=False,action_is_none=False,action_sha256=row['original_action_sha256'],cold_model=True,
        forward={'valid':True,'hidden_elements':512}),dict(kind='control',time=0.,agent=row['agent'],
        commands={'F1':{'weapon':dict(launch=row['native_fire_flag'],target={'truth':row['native_target_id']})}})]
    cm = stream(dest,'common.jsonl.gz',common)
    dm = stream(dest,'decisions.jsonl.gz',[row])
    tm = stream(dest,'trace.jsonl.gz',[{'state':{'time':0.,'value':'same'}},{'state':{'time':3.,'value':row['native_target_id']}}])
    em = stream(dest,'truth_events.jsonl.gz',[])
    save(dest/'track_ids_final.json',{'A':'enemyA','B':'enemyB'})
    save(dest/'trace_manifest.json',dict(completed=True,initial_state_sha256='same',config_sha256='same',frames=2,steps=1,
        trace_sha256=tm['sha256'],uncompressed_bytes=tm['bytes']))
    save(dest/'truth_manifest.json',dict(completed=True,events=em))
    save(dest/'card.json',card)
    metrics = dict(card=card,completed=True,failure=None,live_nr1=live,shadow_only=not live,pending_deploy_records=0,
        performance_samples_added=0,python_version=[3,10,12],python_executable=sys.executable,
        includes_first_model_load=True,model_warmup=False,peak_rss_bytes=1000,cpu_affinity=[0,1,2,3],
        team_action_seconds={'Red':[.1],'Blue':[.1]},conservative_team_seconds={'Red':[.2],'Blue':[.2]},
        streams=[cm,dm],torch_threads=1,torch_interop_threads=1,deterministic_algorithms=False,initial_rng='same',final_rng='same',
        worker_session='fixture-not-native',torch_config='fixture',cpu_identity={'model name':['fake'],'flags':['fake']},
        distribution_version='1.1.0',seed=card['seed'])
    save(dest/'metrics.json',metrics)
    save(dest/'0/validation_results.json',dict(status='success',own='Red',win=0,loss=0,draw=1,details={'0':dict(scores={'Red':.5,'Blue':.5},
        endReason='TIMEUP',numAlives={'Red':4,'Blue':4},step_count=1,error=False,red_error_message='',blue_error_message='',
        diagnostics=dict(schema='v1.1.0-hit-events-v1',distribution_version='1.1.0',score_basis='hit_events/all_fighters_remaining_missiles',
            spent_time=1800.,time_bonus=0.,hit_counts={'Red':0,'Blue':0},launched_missiles={'Red':0,'Blue':0},
            hit_rates={'Red':0.,'Blue':0.},winner_hit_rate=0.))}))
    (dest/'match.log').write_text('stdlib fixture only; not native\n')
    return row


@test
def end_to_end_pair_accepts_only_causal_difference():
    with tempfile.TemporaryDirectory() as temp:
        a,b = Path(temp)/'a',Path(temp)/'b'
        match_fixture(a,False); match_fixture(b,True)
        result = verify_behavior(a,b)
        assert result['live_changes'] == 1 and result['first_change']['time'] == 0.
        m = read(b/'metrics.json')
        for field,value in [('cpu_identity',{'model name':['other'],'flags':['fake']}),('initial_rng','wrong'),
                            ('conservative_team_seconds',{'Red':[3.0],'Blue':[.1]}),('pending_deploy_records',1)]:
            bad = dict(m); bad[field] = value; save(b/'metrics.json',bad)
            rejects(lambda:verify_behavior(a,b))
        save(b/'metrics.json',m)
        (b/'match.log').write_text('TimeOut'); rejects(lambda:verify_behavior(a,b))


@test
def zero_intervention_requires_full_match_equality():
    with tempfile.TemporaryDirectory() as temp:
        a,b = Path(temp)/'a',Path(temp)/'b'
        match_fixture(a,False,change=False); match_fixture(b,True,change=False)
        assert verify_behavior(a,b)['live_changes'] == 0
        m = read(b/'metrics.json'); m['final_rng']='wrong'; save(b/'metrics.json',m)
        rejects(lambda:verify_behavior(a,b))


@test
def all_eight_without_intervention_cannot_complete():
    import verify_job
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        save(root/'campaign.json',{'jobs':[{'job':1},{'job':2}]})
        save(root/'prerequisites_checked.json',{'previous_output_bytes':0})
        with patch.object(verify_job,'prerequisites',return_value=({},[{'live_changes':0}])), \
             patch.object(verify_job,'check_job',return_value=({'job':2},[{'live_changes':0}]*3)):
            rejects(lambda:verify_job.complete(root))
        assert not (root/'phase2_behavior.json').exists() and not (root/'phase2_receipt.json').exists()


@test
def subsequent_job_stays_locked_without_recovered_first_pair():
    import launch
    campaign = read(HERE/'campaign.json')
    with patch.object(launch,'NUMBER',2):
        rejects(lambda:launch.kernel_inputs(campaign))
        rejects(lambda:launch.pins())
    with patch.object(launch,'NUMBER',1):
        refs = launch.kernel_inputs(campaign)
        assert len(refs) == len(set(refs)) == 9
    import release_job
    rejects(lambda:release_job.release(2))


@test
def api_verifier_rejects_wrong_cpu_code_inputs_or_version():
    import recover
    campaign = read(HERE/'campaign.json'); job = campaign['jobs'][0]
    nb = read(ROOT/job['notebook'])
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp); (archive/'files'/ (job['run_prefix']+'fixture')).mkdir(parents=True)
        metadata = dict(id=123,currentVersionNumber=1,language='python',kernelType='notebook',isPrivate=True,
            enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=campaign['docker_image'],
            datasetDataSources=[campaign['dataset_input']],competitionDataSources=[],modelDataSources=[],
            kernelDataSources=[campaign['kernel_input']]+[v['kernel_ref'] for v in campaign['binding']['phase1_proofs'].values()])
        save(archive/'status.json',{'status':'complete'}); save(archive/'notebook.ipynb',nb)
        for key,value in [('enableGpu',True),('enableInternet',True),('currentVersionNumber',2),('kernelDataSources',[campaign['kernel_input']])]:
            bad = dict(metadata); bad[key] = value; save(archive/'metadata.json',bad)
            rejects(lambda:recover.verify_api(archive,job,campaign,'defence-ai-fixture'))
        save(archive/'metadata.json',metadata)
        badnb = copy.deepcopy(nb); badnb['cells'][1]['source'] += '\n# changed\n'; save(archive/'notebook.ipynb',badnb)
        rejects(lambda:recover.verify_api(archive,job,campaign,'defence-ai-fixture'))


@test
def frozen_selection_and_independent_replay():
    from build_notebooks import phase1_proofs
    roots,proofs = phase1_proofs(); assert verify_roots(roots,proofs) == {'cold':12,'full':20}
    binding = read(HERE/'binding.json')
    assert select_events(roots) == binding['primary_events']
    assert [(binding['primary_events'][c]['seed'],binding['primary_events'][c]['time']) for c in ('Red','Blue')] == [(26101214,408.),(26101210,201.)]
    changes = 0
    for root in roots.values():
        for dest in (root/'matches').iterdir():
            c = read(dest/'card.json')
            if c['variant'] != 'recorded' or c['phase'] == 'cold_prefix': continue
            for r in rows(dest/'decisions.jsonl.gz'):
                if r['kind'] != 'L50': continue
                original = r['original_action'][0]['target']
                valid = {x['target']:x['raw_rnorm'] for x in r['NR1_candidates'] if x['all_pass']}
                chosen = original
                if original in valid:
                    best = min(valid,key=lambda i:(valid[i],i))
                    if valid[best] < valid[original]: chosen = best
                assert chosen == r['NR1']['proposed_target']
                changes += chosen != original
    assert changes == 20


@test
def notebook_pins_cards_and_no_local_native_imports():
    campaign,build,binding = read(HERE/'campaign.json'),read(HERE/'build_manifest.json'),read(HERE/'binding.json')
    assert campaign['phase'] == 2 and campaign['binding'] == binding and sha(HERE/'binding.json') == campaign['binding_sha256']
    assert sha(HERE/'campaign.json') == build['campaign_sha256']
    assert [len(j['cards']) for j in campaign['jobs']] == [2,6]
    assert [c for j in campaign['jobs'] for c in j['cards']] == binding['cards']
    assert [c['seed'] for c in binding['cards']] == [26101214]*2+[26101210]*2+[26101502]*4
    for name,expected in binding['candidate_source_sha256'].items(): assert sha(HERE/name) == expected
    for name,expected in build['sources_sha256'].items(): assert sha(HERE/name) == expected
    for job in campaign['jobs']:
        path = ROOT/job['notebook']; assert sha(path) == build['notebooks_sha256'][job['notebook']]
        cells = read(path)['cells']; assert len(cells) == 4
        for cell in cells: ast.parse(cell['source'])
        first = ast.parse(cells[0]['source']); assert ast.literal_eval(first.body[0].value) == {}
        payload = next(n for n in first.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPER_FILES')
        actual = ast.literal_eval(payload.value)
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in actual.items()} == campaign['helpers_sha256']
        assert 'Phase1' not in cells[0]['source'].split('import hashlib, json, os, shutil')[-1]
        assert "state['phase2_started_utc']" in cells[0]['source']
        assert 'behavior_check.py' in cells[2]['source'] and 'phase2_receipt.json' in cells[3]['source']
        assert "'--time-out', '3.0'" in actual['run_match.py'] and "'--memory-limit', '7.5'" in actual['run_match.py']
    for record in campaign['archives'].values(): assert sha(ROOT/record['path']) == record['sha256']
    for forbidden in ('numpy','torch','ray','ASRCAISim1'): assert forbidden not in sys.modules


def main():
    results = []
    for fn in TESTS:
        fn(); results.append(fn.__name__); print('PASS',fn.__name__)
    save(HERE/'verification.json',dict(status='passed',tests=results,test_groups=len(results),fixture_only=True,
        native_matches=0,model_loaded=False,external_api_calls=0,phase1_shadow_changes_independently_replayed=20,
        native_behavior_verified=False,actual_3_second_limit_verified=False,submission_zips_unchanged=True,
        build_manifest_sha256=sha(HERE/'build_manifest.json')))


if __name__ == '__main__': main()
