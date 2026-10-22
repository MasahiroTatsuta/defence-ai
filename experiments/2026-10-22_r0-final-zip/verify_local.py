"""stdlib/AST/mockのみ。実ZIP展開・実4セル・段階/容量・時計を検査。"""
import ast,copy,hashlib,json,sys,tempfile,types,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha
import build,launch,campaign
sys.path.insert(0,str(HERE/'runtime'))


class Verify(unittest.TestCase):
    def setUp(self):self.spec=read(HERE/'campaign.json')
    def test_fixed_seven_cards_and_first_full_recovery_gate(self):
        s=self.spec;self.assertEqual([len(j['schedule']) for j in s['jobs']],[1,6]);self.assertEqual([j['requires'] for j in s['jobs']],[[],[1]])
        cards=[c for j in s['jobs'] for c in j['schedule']]
        self.assertEqual([(c['opponent'],c['color']) for c in cards],[(o,c) for o in ('H4','FinalL50','Agents/BenchMark') for c in ('Red','Blue')]+[('MirrorAgent','Red')])
        self.assertEqual({c['seed'] for c in cards},{26110190});self.assertEqual(s['performance_samples_added'],0)
        prior=read(build.PREVIOUS/'completion.json');self.assertTrue(prior['performance_confirmed_candidate']);self.assertEqual(s['stage_deadline_utc'],prior['stage_deadlines_preserved']['confirmation'])
    def test_actual_zip_members_identity_desktop_and_four_required_functions(self):
        package=self.spec['packages']['R0'];p=ROOT/package['path'];self.assertEqual(sha(p),sha(package['desktop_path']));self.assertEqual(build.members(p),self.spec['cpu_binding']['selected_r0_members'])
        self.assertEqual(sha(p),'62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13');self.assertLess(p.stat().st_size,64000000)
    def test_real_notebook_cells_payload_and_exact_runtime_installer(self):
        import zip_setup
        helper=types.ModuleType('artifacts');exec((HERE/'runtime/artifacts.py').read_text(),helper.__dict__)
        package=self.spec['packages']['R0']
        with tempfile.TemporaryDirectory() as tmp,patch.dict(sys.modules,{'artifacts':helper}):
            tmp=Path(tmp);job=self.spec['jobs'][0];build.notebook(self.spec,job,dict(gates={}),tmp);nb=read(tmp/'notebook.ipynb');self.assertEqual(len(nb['cells']),4)
            assignments={t.id:ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body if isinstance(n,ast.Assign) for t in n.targets if isinstance(t,ast.Name) and t.id in ('SPEC','JOB','HELPER_FILES','RECOVERY_GATES')}
            self.assertEqual(assignments['SPEC'],self.spec);self.assertEqual(assignments['JOB'],job);self.assertEqual(assignments['RECOVERY_GATES'],{})
            self.assertEqual({n:hashlib.sha256(v.encode()).hexdigest() for n,v in assignments['HELPER_FILES'].items()},self.spec['helpers_sha256'])
            for cell in nb['cells']:ast.parse(cell['source'])
            self.assertIn("datetime.fromisoformat(SPEC['stage_deadline_utc'])",nb['cells'][0]['source'])
            repo=tmp/'repo';(repo/'FinalL50').mkdir(parents=True);(tmp/'submission').mkdir()
            with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:
                for name in z.namelist():(repo/'FinalL50'/name).write_bytes(z.read(name))
            with zipfile.ZipFile(ROOT/package['path']) as z:
                weight=tmp/'selected.pth';weight.write_bytes(z.read('model.pth'))
            with patch.object(zip_setup,'selected_checkpoint',return_value=weight):zip_setup.install(tmp,repo,self.spec,job)
            self.assertEqual(sha(tmp/'submission'/package['name']),package['zip_sha256'])
            self.assertEqual(read(tmp/'zip_installed.json')['packages']['FinalAgent'],package['files_sha256'])
            self.assertEqual(read(tmp/'zip_installed.json')['packages']['MirrorAgent'],package['files_sha256'])
    def test_full_resource_reservation_includes_old_failures_and_retry(self):
        s=self.spec;state=dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']});r=launch.resource(s,state)
        self.assertTrue(r['fits']);self.assertEqual(r['total_reserved_bytes'],s['budget']['total_reserved_bytes'])
        self.assertEqual(s['budget']['baseline_retained_bytes'],read(build.PREVIOUS/'completion.json')['actual_retained_raw_plus_existing_zips_bytes'])
        bad=copy.deepcopy(s);bad['budget']['cap_bytes']=1;self.assertFalse(launch.resource(bad,state)['fits'])
    def test_official_clock_charges_factory_once_and_preserves_action(self):
        tree=ast.parse((HERE/'runtime/zip_worker.py').read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main');measured=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='measured')
        p=object();ticks=iter([10.,11.,20.,20.25]);ns=dict(time=types.SimpleNamespace(perf_counter=lambda:next(ticks)),original_action=lambda args,limit:'unchanged',times={'Red':[],'Blue':[]},upper={'Red':[],'Blue':[]},factory_charged=set(),actual={'Red':{},'Blue':{}},instances={id(p):('FinalAgent',dict(policy_class='FinalAgent.CpuPolicy',module_sha256='fixture'))},records={'FinalAgent':dict(factory_seconds=.125)})
        exec(compile(ast.Module(body=[measured],type_ignores=[]),'clock','exec'),ns);args=[None]*10;args[0]={'policy':p};args[7]=lambda n:'policy';args[8]=['Red_0'];args[-1]='Red'
        self.assertEqual(ns['measured'](args,3.),'unchanged');self.assertEqual(ns['measured'](args,3.),'unchanged');self.assertEqual(ns['upper']['Red'],[1.125,.25])
    def test_zero_warmup_nn_cpu_cold_memory_and_limits_are_not_relaxed(self):
        worker=(HERE/'runtime/zip_worker.py').read_text();checker=(HERE/'runtime/check_output.py').read_text()
        for fragment in ("assert limit==3.0","'--time-out','3.0'","'--memory-limit','7.5'","len(state_dict)==315","torch.isfinite(x).all()","model_warmup=False","'observer consumed RNG'"):self.assertIn(fragment,worker)
        self.assertIn('all(0<=t<3.0 for t in times)',checker);self.assertIn("policy['cold_loads']==1",checker)
        for name in ('zip_worker.py','zip_run.py','zip_verify_match.py','check_result.py'):self.assertEqual(sha(HERE/'runtime'/name),sha(build.OLD/name))
    def test_metadata_rejects_internet_gpu_or_missing_predecessor(self):
        s=self.spec;release=dict(gates={'1':dict(kernel_ref='masahirotatsuta/fixture')});meta=dict(currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=s['docker_image'],datasetDataSources=[s['dataset_input']],kernelDataSources=s['kernel_inputs']+['masahirotatsuta/fixture'],language='python',kernelType='notebook')
        launch.metadata_matches(meta,s,release)
        for field in ('enableInternet','enableGpu'):
            bad=dict(meta);bad[field]=True
            with self.assertRaises(AssertionError):launch.metadata_matches(bad,s,release)
        bad=dict(meta,kernelDataSources=s['kernel_inputs'])
        with self.assertRaises(AssertionError):launch.metadata_matches(bad,s,release)
    def test_partial_failed_never_accepted_and_earliest_success_canonical(self):
        s=self.spec;first=s['jobs'][0];state=dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']});state['jobs'][first['id']]['attempts']=['failed','live','later']
        statuses={'failed':dict(status='failed',reason='fixture'),'live':dict(status='watching'),'later':dict(status='complete',raw_bytes=100,verified_matches=1)}
        with patch.object(campaign,'ensure_watch'),patch.object(campaign,'watch',side_effect=lambda n:statuses[n]),patch.object(campaign.launch,'resource',return_value={'fits':True}),patch.object(campaign,'sha',return_value='fixture'):
            active,errors=campaign.collect(s,state);self.assertEqual(state['verified_matches'],0);self.assertEqual(active,['live']);self.assertTrue(errors)
            statuses['live']=dict(status='complete',raw_bytes=100,verified_matches=1);state['jobs'][first['id']]['resolved_failed_attempts']=['failed'];campaign.collect(s,state);self.assertEqual(state['jobs'][first['id']]['accepted_attempt'],'live');self.assertEqual(state['verified_matches'],1)


if __name__=='__main__':
    manifest=read(HERE/'build_manifest.json')
    assert manifest['campaign_sha256']==sha(HERE/'campaign.json')
    for name,pin in manifest['sources_sha256'].items():assert sha(HERE/name)==pin
    for name,pin in manifest['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Verify))
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',tests=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),local_model_ray_runs=0,native_runs=0,api_posts=0))
