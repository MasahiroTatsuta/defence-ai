"""残10接続の追加回帰。syntheticは性能標本にしない。"""
import ast,copy,gzip,hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'implementation'));sys.path.insert(1,str(HERE/'implementation/build/runtime'))
from contract import validate_card,native_only
from checks import check_case,comparison
from evidence import encoded
import checks,build,launch,campaign

source=(ROOT/'experiments/2026-10-23_rcap-first-cpu/verify_local.py').read_text()
tree=ast.parse(source)
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in ('stream','fixture'):
        text=ast.get_source_segment(source,node).replace("own='Red'","own=card['color']")
        exec(compile(text,'inherited_synthetic_fixture','exec'),globals())


class Tests(unittest.TestCase):
    def test_inherited_four_bound(self):
        p=read(HERE/'inherited_gate.json');self.assertEqual(p['verified_matches'],4);self.assertEqual(p['status'],'passed')
        self.assertEqual(sum(v['raw_files'] for v in p['checks']),350)
        self.assertEqual(p['completion_sha256'],sha(ROOT/'experiments/2026-10-23_rcap-first-cpu/completion.json'))

    def test_ten_cards_and_no_reexecution_or_performance(self):
        p=read(HERE/'implementation/plan.json');self.assertEqual(len(p['cards']),10);self.assertEqual(len({c['card_id'] for c in p['cards']}),10)
        for c in p['cards']:validate_card(c,p);self.assertEqual(c['measurement'],'baseline')
        for k,v in [('seed',26400100),('color','Unknown'),('opponent','H4'),('variant','Pmix')]:
            with self.assertRaises(ValueError):validate_card(dict(p['cards'][0],**{k:v}),p)
        with self.assertRaises(ValueError):validate_card(dict(p['cards'][0],seed=26400000,color='Red'),p)

    def test_fixed_order_balance_and_pairs(self):
        s=read(HERE/'campaign.json');orders=[['F','Rcap']]+[[c['variant'] for c in j['cards']] for j in s['jobs']]
        self.assertEqual(sum(o[0]=='F' for o in orders),3)
        for j in s['jobs']:
            a,b=j['cards'];self.assertEqual({a['variant'],b['variant']},{'F','Rcap'})
            self.assertTrue(all(a[k]==b[k] for k in ['seed','color','opponent','pair_id','job_id']))

    def pair(self,root):
        paths=[fixture(root,i) for i in (0,1)];return sorted(paths,key=lambda p:read(p/'card.json')['variant']!='F')

    def test_blue_actual_focal_score_orientation(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=self.pair(Path(tmp));checked=[check_case(a),check_case(b)]
            for path,blue in [(a,.8),(b,.6)]:
                result=read(path/'0/validation_results.json');result['details']['0']['scores']={'Red':1-blue,'Blue':blue};save(path/'0/validation_results.json',result)
            with patch.object(checks,'check_case',side_effect=checked):r=comparison(a,b)
            self.assertEqual(r['focal_color'],'Blue');self.assertEqual(r['focal_scores'],dict(F=.8,Rcap=.6));self.assertAlmostEqual(r['score_difference_diagnostic_only'],-.2)

    def test_same_cpu_initial_and_single_config_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=self.pair(Path(tmp));r=comparison(a,b);self.assertTrue(r['initial_physical_exact']);self.assertEqual(len(r['config_differences']),1)
            metric=read(b/'metrics.json');metric['cpu_identity']='wrong';save(b/'metrics.json',metric)
            with self.assertRaises(ValueError):comparison(a,b)

    def test_actual_zip_and_unchanged_worker(self):
        p=read(HERE/'package.json');self.assertEqual(sha(ROOT/p['path']),p['zip_sha256']);self.assertEqual(sha(p['desktop_path']),p['zip_sha256'])
        old=ROOT/'experiments/2026-10-23_rcap-first-cpu/implementation'
        for name in ['pool_worker.py','mission_hooks.py','mission_truth.py','factory_probe.py','range_package.py','compress_records.py']:
            self.assertEqual(sha(HERE/'implementation/build/runtime'/name),sha(old/'build/runtime'/name))

    def test_resource_whole_future_and_overflow(self):
        s=read(HERE/'campaign.json');state=dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']});r=launch.resource(s,state)
        self.assertTrue(r['fits']);self.assertEqual(r['total_reserved_bytes'],5092983152);self.assertEqual(sum(r['components'].values()),r['total_reserved_bytes'])
        state['jobs']['rest_001']['attempts']=['missing'+str(i) for i in range(40)];self.assertFalse(launch.resource(s,state)['fits'])
        self.assertEqual(s['normal_parallel'],2);self.assertEqual(s['self_live_max'],3)

    def test_saved_cells_bind_every_source_and_both_initial_gates(self):
        s=read(HERE/'campaign.json');r=launch.resource(s,dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']}))
        release=dict(gates=s['inherited_input_gates'],allocation=dict(status='reserved',plan_sha256=s['plan_sha256'],build_manifest_sha256=s['implementation_build_sha256'],total_reserved_bytes=r['total_reserved_bytes'],components=r['components'],deadline_utc=s['stage_deadline_utc']))
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);build.notebook(s,s['jobs'][0],release,folder);n=read(folder/'notebook.ipynb');self.assertEqual(len(n['cells']),4)
            bound={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(n['cells'][0]['source']).body[:6]}
            self.assertEqual(bound['GATES'],s['inherited_input_gates'])
            self.assertEqual({k:hashlib.sha256(v.encode()).hexdigest() for k,v in bound['IMPLEMENTATION_FILES'].items()},s['implementation_files'])
            self.assertEqual({k:hashlib.sha256(v.encode()).hexdigest() for k,v in bound['HELPER_FILES'].items()},s['helpers_sha256'])

    def test_metadata_rejects_missing_gates_or_gpu(self):
        s=read(HERE/'campaign.json');release=dict(gates=s['inherited_input_gates']);m=dict(currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=s['docker_image'],datasetDataSources=[s['dataset_input']],kernelDataSources=s['kernel_inputs']+[g['kernel_ref'] for g in release['gates'].values()],language='python',kernelType='notebook')
        launch.metadata_matches(m,s,release)
        for k,v in [('enableGpu',True),('enableInternet',True),('kernelDataSources',s['kernel_inputs'])]:
            with self.assertRaises(AssertionError):launch.metadata_matches(dict(m,**{k:v}),s,release)

    def test_preflight_folders_not_reused(self):
        old=campaign.HERE
        with tempfile.TemporaryDirectory() as tmp:
            try:
                campaign.HERE=Path(tmp);(Path(tmp)/'runs/001_rest_001_a01').mkdir(parents=True)
                self.assertEqual(campaign.next_attempt_name(read(HERE/'campaign.json')['jobs'][0],dict(attempts=[])),'runs/001_rest_001_a02')
            finally:campaign.HERE=old

    def test_bindings_syntax_and_local_ML_guard(self):
        m=read(HERE/'build_manifest.json')
        for k,v in m['sources_sha256'].items():self.assertEqual(sha(HERE/k),v)
        for k,v in m['implementation_files'].items():self.assertEqual(sha(HERE/'implementation'/k),v)
        for p in HERE.rglob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))
        with self.assertRaises(RuntimeError):native_only()
        self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))


if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    save(HERE/'verification.json',dict(status='passed' if r.wasSuccessful() else 'failed',tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),build_manifest_sha256=sha(HERE/'build_manifest.json'),synthetic_only_not_performance=True,local_ml_ray_runs=0))
    sys.exit(not r.wasSuccessful())
