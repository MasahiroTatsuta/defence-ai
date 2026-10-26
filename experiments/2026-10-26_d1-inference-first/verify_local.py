"""候補実ZIP・圧縮の無損失/拒否・実設定関数・CPU原票検査のstdlib回帰。"""
import ast
import copy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile
from common import HERE,ROOT,read,save,sha

sys.path.insert(0,str(HERE/'implementation'))
sys.path.insert(1,str(HERE/'implementation/build/runtime'))
from range_package import template,write_zip,changed_policy,inspect_zip
from compress_records import finish,verify,content
from factory_probe import install as observe_config
from contract import native_only,validate_card
from checks import check_case,comparison
from evidence import encoded
import build,launch,campaign


def stream(path,rows):
    raw=b''.join(encoded(row)+b'\n' for row in rows)
    with gzip.open(path,'wb',compresslevel=1) as output:output.write(raw)
    return dict(file=path.name,bytes=len(raw),rows=len(rows),sha256=hashlib.sha256(raw).hexdigest())


def fixture(root,index=0):
    plan=read(HERE/'implementation/plan.json');card=plan['cards'][index];dest=root/card['card_id'];dest.mkdir()
    save(dest/'card.json',card);metric=dict(card=card,seed=card['seed'],completed=True,failure=None,live_nr1=False,pending_deploy_records=0,performance_samples_added=0,
        distribution_version='1.1.0',python_version=[3,10,0],python_executable='/fixture/python',cpu_affinity=[0,1,2,3],cpu_identity={'model name':['stub'],'flags':['stub']},worker_session='fixture',
        torch_config='fixture',torch_threads=1,torch_interop_threads=1,deterministic_algorithms=False,initial_rng='same',final_rng='may-differ',
        peak_rss_bytes=512*1024**2,includes_first_model_load=True,model_warmup=False,team_action_seconds={'Red':[.1],'Blue':[.1]},factory_seconds_by_package={'PoolFocal':[.01],'PoolOpponent':[.01]},
        projection_sha256={'PoolFocal':plan['variants'][card['variant']],'PoolOpponent':read(HERE/'implementation/binding.json')['packages']['B26']['members']})
    common=[dict(kind='reset_rng',rng='same')]
    for color in ('Red','Blue'):
        common += [dict(kind='policy_reward',time=0.,agent=color+'_0',reward_sha256='fixture'),dict(kind='policy',policy_kind='L50',time=0.,agent=color+'_0',done=False,cold_model=True,forward=dict(valid=True,hidden_elements=512,counts={'active':37}))]
    common.append(dict(kind='step_return',time=3.,action_time=0.))
    metric['streams']=[stream(dest/'common.jsonl.gz',common),stream(dest/'decisions.jsonl.gz',[])]
    for label,mode in [('PoolFocal',plan['policy_deterministic'][card['variant']]),('PoolOpponent',False)]:
        save(dest/(label+'_policy_probe.json'),dict(actual_isDeterministic=mode,expected_isDeterministic=mode,
             module_sha256=metric['projection_sha256'][label]['__init__.py'],factory_called_once=True,extra_forward_calls=0,extra_sampling_calls=0))
    save(dest/'metrics.json',metric)
    config=dict(manager=dict(seed=card['seed']),factory=dict(Agent={'Agent_0':dict(config=plan['agent_configs'][card['variant']])}))
    save(dest/'initial_config.json',config)
    physical=[dict(kind='reset',state=dict(time=0.)),dict(kind='step',index=1,action_time=0.,state=dict(time=3.))]
    trace=stream(dest/'trace.jsonl.gz',physical)
    save(dest/'trace_manifest.json',dict(completed=True,frames=2,steps=1,uncompressed_bytes=trace['bytes'],trace_sha256=trace['sha256'],initial_state_sha256=hashlib.sha256(encoded(physical[0]['state'])).hexdigest(),config_sha256=hashlib.sha256(encoded(config)).hexdigest()))
    truth=stream(dest/'truth_events.jsonl.gz',[]);links=stream(dest/'shot_links.jsonl.gz',[])
    save(dest/'truth_manifest.json',dict(completed=True,events=truth,shot_links=links))
    save(dest/'track_ids_final.json',{})
    for label,variant in [('PoolFocal',card['variant']),('PoolOpponent','F')]:
        save(dest/(label+'_config_probe.json'),dict(config_file_sha256=metric['projection_sha256'][label]['agent_config.json'],extra_forward_calls=0,module_file='/fixture/'+label+'/__init__.py',calls=[dict(returned_configuration=plan['agent_configs'][variant])]))
    diagnostics=dict(schema='v1.1.0-hit-events-v1',distribution_version='1.1.0',score_basis='hit_events/all_fighters_remaining_missiles',spent_time=3.,time_bonus=.1,hit_counts={'Red':0,'Blue':0},launched_missiles={'Red':0,'Blue':0},hit_rates={'Red':0.,'Blue':0.},winner_hit_rate=0.)
    save(dest/'0/validation_results.json',dict(status='success',own='Red',win=0,loss=0,draw=1,details={'0':dict(finishedTime=2.,endReason='TIMEUP',numAlives={'Red':5.,'Blue':5.},step_count=1,error=False,red_error_message=None,blue_error_message=None,scores={'Red':.5,'Blue':.5},diagnostics=diagnostics)}))
    (dest/'match.log').write_text('synthetic only; not native\n')
    return dest


class Tests(unittest.TestCase):
    def test_package_changes_only_factory_sampling_bool(self):
        spec=read(HERE/'package.json')
        old_path=ROOT/'submissions/learnerr0_e30_20261024_ready.zip'
        with zipfile.ZipFile(old_path) as old,zipfile.ZipFile(ROOT/spec['path']) as new:
            self.assertIsNone(new.testzip());self.assertEqual(len(new.namelist()),13)
            for name in new.namelist():
                self.assertEqual(new.read(name),changed_policy(old.read(name)) if name=='__init__.py' else old.read(name))
        self.assertEqual(sha(ROOT/spec['path']),sha(spec['desktop_path']))

    def test_original_zip_header_reconstruction_exact(self):
        old=ROOT/read(ROOT/'experiments/2026-10-23_range-position-design/arm_bindings.json')['frozen_R0']['path']
        with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(old) as archive:
            output=Path(tmp)/'F.zip';write_zip(output,{n:archive.read(n) for n in archive.namelist()},template(old));self.assertEqual(sha(output),sha(old))

    def test_double_patch_and_wrong_factory_refused(self):
        with zipfile.ZipFile(ROOT/'submissions/learnerr0_e30_20261024_ready.zip') as z:raw=z.read('__init__.py')
        for bad in [changed_policy(raw),raw.replace(b'getActionDistributionClass, False)',b'getActionDistributionClass, 0)'),raw.replace(b'CpuPolicy(',b'OtherPolicy(')]:
            with self.assertRaises((AssertionError,ValueError)):changed_policy(bad)

    def recording(self,root):
        save(root/'recording_open.json',dict(token='new',new_recording=True));save(root/'state.json',dict(status='matches_complete_pending_compression'));(root/'case').mkdir()
        stream(root/'case/common.jsonl.gz',[dict(i=i,v=[.125,-.5,'日本語']) for i in range(200)])
        stream(root/'case/decisions.jsonl.gz',[])

    def test_lossless_all_rows_and_empty_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.recording(root);before={p.name:content(p) for p in (root/'case').glob('*.gz')}
            result=finish(root,'new');self.assertEqual(result['status'],'passed');self.assertEqual(len(result['rows']),2)
            self.assertEqual(before,{p.name:content(p) for p in (root/'case').glob('*.gz')});self.assertEqual(verify(root),result)

    def test_compression_cannot_touch_immutable_or_unfinished_recording(self):
        for name in ('inventory.json','evidence_inventory.json','native_receipt.json'):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);self.recording(root);save(root/name,{});before=sha(root/'case/common.jsonl.gz')
                with self.assertRaises(ValueError):finish(root,'new')
                self.assertEqual(sha(root/'case/common.jsonl.gz'),before)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.recording(root);save(root/'state.json',dict(status='running'))
            with self.assertRaises(ValueError):finish(root,'new')
            with self.assertRaises(ValueError):finish(root,'other')

    def test_compressed_tamper_or_missing_stream_rejected(self):
        for mode in ('tamper','missing'):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);self.recording(root);finish(root,'new');path=root/'case/common.jsonl.gz'
                if mode=='tamper':path.write_bytes(path.read_bytes()[:-4])
                else:path.unlink()
                with self.assertRaises((ValueError,EOFError,OSError)):verify(root)

    def test_factory_probe_preserves_object_and_records_mode_once(self):
        for mode in (False,True):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);package=root/'PoolFocal';package.mkdir();save(package/'agent_config.json',dict(shotThresholdTable=[0.,.5]))
                (package/'__init__.py').write_text('def getUserPolicy(args=None):\n    return CpuPolicy(None,None,None,None,'+str(mode)+')\n')
                configured=dict(shotThresholdTable=[0.,.5]);policy=SimpleNamespace(isDeterministic=mode);calls=[]
                def factory(*args,**kwargs):calls.append(1);return policy
                module=SimpleNamespace(getUserAgentModelConfig=lambda *args,**kwargs:configured,getUserPolicy=factory,__file__=str(package/'__init__.py'))
                observe_config(module,'PoolFocal',root,{'agent_config.json':sha(package/'agent_config.json')},package)
                self.assertIs(module.getUserAgentModelConfig(),configured)
                self.assertIs(module.getUserPolicy(),policy);self.assertEqual(len(calls),1)
                proof=read(root/'PoolFocal_policy_probe.json');self.assertIs(proof['actual_isDeterministic'],mode)
                policy.isDeterministic=not mode
                with self.assertRaises(ValueError):module.getUserPolicy()

    def test_synthetic_match_and_same_cpu_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=fixture(Path(tmp)),fixture(Path(tmp),1)
            self.assertEqual(check_case(a)['nn_calls'],2);report=comparison(a,b);self.assertTrue(report['initial_physical_exact']);self.assertEqual(report['red_scores'],{'F':.5,'D1':.5})

    def test_wrong_hidden_or_returned_config_rejected(self):
        for field in ('hidden','config','mode'):
            with tempfile.TemporaryDirectory() as tmp:
                a=fixture(Path(tmp))
                if field=='config':
                    data=read(a/'PoolFocal_config_probe.json');data['calls'][0]['returned_configuration']['shotThresholdTable'][-1]=9.;save(a/'PoolFocal_config_probe.json',data)
                elif field=='mode':
                    data=read(a/'PoolFocal_policy_probe.json');data['actual_isDeterministic']=True;save(a/'PoolFocal_policy_probe.json',data)
                else:
                    data=[json.loads(line) for line in gzip.open(a/'common.jsonl.gz','rt')]
                    next(row for row in data if row['kind']=='policy')['forward']['hidden_elements']=513
                    item=stream(a/'common.jsonl.gz',data);metric=read(a/'metrics.json');metric['streams'][0]=item;save(a/'metrics.json',metric)
                with self.assertRaises(ValueError):check_case(a)

    def test_comparison_rejects_cpu_rng_and_unallowed_config_differences(self):
        for mode in ('cpu','rng','extra_config'):
            with tempfile.TemporaryDirectory() as tmp:
                a,b=fixture(Path(tmp)),fixture(Path(tmp),1)
                if mode=='extra_config':
                    data=read(b/'initial_config.json');data['manager']['unallowed']=True;save(b/'initial_config.json',data)
                    trace=read(b/'trace_manifest.json');trace['config_sha256']=hashlib.sha256(encoded(data)).hexdigest();save(b/'trace_manifest.json',trace)
                else:
                    metric=read(b/'metrics.json');metric['initial_rng' if mode=='rng' else 'cpu_identity']='bad';save(b/'metrics.json',metric)
                with self.assertRaises((ValueError,AssertionError)):comparison(a,b)

    def test_four_cards_only_and_no_performance_release(self):
        p=read(HERE/'implementation/plan.json');self.assertEqual(len(p['cards']),4);self.assertTrue(p['performance_forecast_only_not_released'])
        self.assertEqual([(c['variant'],c['measurement']) for c in p['cards']],[('F','baseline'),('D1','baseline'),('D1','baseline'),('D1','detail')])
        for field,value in [('seed',26400100),('variant','Pmix'),('opponent','H4')]:
            with self.assertRaises(ValueError):validate_card(dict(p['cards'][0],**{field:value}),p)

    def test_local_native_entry_fails_before_ML(self):
        with self.assertRaises(RuntimeError):native_only()

    def test_resource_and_saved_cells_and_preflight_name_reuse(self):
        spec=read(HERE/'campaign.json');state=dict(jobs={j['id']:dict(attempts=[]) for j in spec['jobs']})
        reservation=launch.resource(spec,state);self.assertTrue(reservation['fits']);self.assertEqual(sum(reservation['components'].values()),reservation['total_reserved_bytes'])
        bad=copy.deepcopy(state);bad['jobs']['comparison_first']['attempts']=['missing'+str(i) for i in range(40)];self.assertFalse(launch.resource(spec,bad)['fits'])
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp);job=spec['jobs'][0];allocation=dict(status='reserved',plan_sha256=spec['plan_sha256'],build_manifest_sha256=spec['implementation_build_sha256'],total_reserved_bytes=reservation['total_reserved_bytes'],components=reservation['components'],deadline_utc=spec['stage_deadline_utc'])
            build.notebook(spec,job,dict(gates={},allocation=allocation),dest)
            nb=read(dest/'notebook.ipynb');self.assertEqual(len(nb['cells']),4)
            bindings={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body[:6]}
            self.assertEqual({n:hashlib.sha256(v.encode()).hexdigest() for n,v in bindings['IMPLEMENTATION_FILES'].items()},spec['implementation_files'])
            self.assertEqual({n:hashlib.sha256(v.encode()).hexdigest() for n,v in bindings['HELPER_FILES'].items()},spec['helpers_sha256'])
            old=campaign.HERE
            try:
                campaign.HERE=dest;(dest/'runs/001_comparison_first_a01').mkdir(parents=True)
                self.assertEqual(campaign.next_attempt_name(job,dict(attempts=[])),'runs/001_comparison_first_a02')
            finally:campaign.HERE=old

    def test_cpu_offline_saved_metadata_rejects_drift(self):
        spec=read(HERE/'campaign.json');meta=dict(currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=spec['docker_image'],datasetDataSources=[spec['dataset_input']],kernelDataSources=spec['kernel_inputs'],language='python',kernelType='notebook');release=dict(gates={})
        launch.metadata_matches(meta,spec,release)
        for key,value in [('enableGpu',True),('enableInternet',True),('currentVersionNumber',2)]:
            with self.assertRaises(AssertionError):launch.metadata_matches(dict(meta,**{key:value}),spec,release)

    def test_source_bindings_and_Python310_and_no_ML(self):
        manifest=read(HERE/'build_manifest.json')
        for name,pin in manifest['sources_sha256'].items():self.assertEqual(sha(HERE/name),pin,name)
        for name,pin in manifest['implementation_files'].items():self.assertEqual(sha(HERE/'implementation'/name),pin,name)
        for path in list(HERE.glob('*.py'))+list((HERE/'implementation').rglob('*.py')):ast.parse(path.read_text(),feature_version=(3,10))
        self.assertFalse(any(m.split('.')[0] in ('numpy','torch','ray','ASRCAISim1') for m in sys.modules))


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    save(HERE/'verification.json',dict(status='passed' if result.wasSuccessful() else 'failed',tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),
        build_manifest_sha256=sha(HERE/'build_manifest.json'),native_matches=0,local_ml_ray_runs=0,api_posts=0,synthetic_fixtures_not_performance=True))
    sys.exit(0 if result.wasSuccessful() else 1)
