"""探索接続・相手別契約・可逆source・資源・固定N段階ゲートの軽量検査。"""
import ast,base64,copy,gzip,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'implementation'));sys.path.insert(1,str(HERE/'implementation/build/runtime'))
from contract import validate_card,native_only,expected_projection
from checks import check_case,comparison,check_job
from evidence import encoded
from evaluate import evaluate
import build,launch,campaign,resources

original=(ROOT/'experiments/2026-10-26_d1-inference-first/verify_local.py').read_text()
for node in ast.parse(original).body:
    if not isinstance(node,ast.FunctionDef) or node.name not in ('stream','fixture'):continue
    text=ast.get_source_segment(original,node).replace("own='Red'","own=card['color']")
    text=text.replace("projection_sha256={'PoolFocal':plan['variants'][card['variant']],'PoolOpponent':read(HERE/'implementation/binding.json')['packages']['B26']['members']}","projection_sha256=expected_projection(card,plan,read(HERE/'implementation/binding.json'))")
    text=text.replace("factory_seconds_by_package={'PoolFocal':[.01],'PoolOpponent':[.01]}","factory_seconds_by_package={'PoolFocal':[.01],('H4' if card['opponent']=='H4' else 'Agents.BenchMark' if card['opponent']=='BenchMark' else 'PoolOpponent'):[.01]}")
    text=text.replace("policy_kind='L50'","policy_kind=('L50' if color==card['color'] or card['opponent'] in ('C0','A25','B26') else card['opponent'])")
    text=text.replace("for label,variant in [('PoolFocal',card['variant']),('PoolOpponent','F')]:","for label,variant in [('PoolFocal',card['variant'])]+([('PoolOpponent','F')] if 'PoolOpponent' in metric['projection_sha256'] else []):")
    text=text.replace("projection_sha256={'PoolFocal':plan['variants'][card['variant']],'PoolOpponent':read(HERE/'implementation/binding.json')['packages']['B26']['members']}","projection_sha256=expected_projection(card,plan,read(HERE/'implementation/binding.json'))")
    text=text.replace("for label,mode in [('PoolFocal',plan['policy_deterministic'][card['variant']]),('PoolOpponent',False)]:","for label,mode in [('PoolFocal',plan['policy_deterministic'][card['variant']])]+([('PoolOpponent',False)] if 'PoolOpponent' in metric['projection_sha256'] else []):")
    exec(compile(text,'synthetic_fixture','exec'),globals())


class Tests(unittest.TestCase):
    def test_fixed160_equal_design_and_no_diagnostics(self):
        p=read(HERE/'implementation/plan.json');self.assertEqual(len(p['cards']),162)
        original=[c for j in read(HERE/'full_design_jobs.json') if j['phase']=='exploration' for g in j['groups'] for c in g]
        self.assertEqual({c['card_id'] for c in p['cards'] if c['stage'] in ('main','guard')},{c['card_id'] for c in original})
        byid={c['card_id']:c for c in original}
        for c in p['cards']:
            validate_card(c,p)
            if c['stage'] in ('main','guard'):
                for key,value in byid[c['card_id']].items():self.assertEqual(c[key],value)
        with self.assertRaises(ValueError):validate_card(dict(p['cards'][0],seed=26400000),p)

    def test_pilot16_is_subset_and_staged_gate(self):
        s=read(HERE/'campaign.json');p=[j for j in s['jobs'] if j['kind']=='pilot'];self.assertEqual(sum(len(j['cards']) for j in p),18)
        self.assertEqual({(c['opponent'],c['color']) for j in p for c in j['cards'] if c['stage']=='guard'},{(o,c) for o in ['H4','C0','A25','BenchMark'] for c in ['Red','Blue']})
        self.assertEqual(p[0]['requires'],[]);self.assertTrue(all(j['requires']==['pilot_01'] for j in p[1:]))
        main=[j for j in s['jobs'] if j['kind']=='main'];self.assertEqual(sum(len(j['cards']) for j in main),80)
        self.assertEqual(set(main[0]['requires']),{j['id'] for j in p})
        self.assertEqual(sum(len(j['cards']) for j in s['jobs'] if j['kind']=='guard'),64)

    def test_all_opponents_native_health_and_actual_focal_score(self):
        plan=read(HERE/'implementation/plan.json')
        for opponent in ['H4','C0','A25','B26','BenchMark']:
            indices=[i for i,c in enumerate(plan['cards']) if c['opponent']==opponent][:2]
            with tempfile.TemporaryDirectory() as tmp:
                a,b=sorted([fixture(Path(tmp),i) for i in indices],key=lambda p:read(p/'card.json')['variant']!='F')
                r=comparison(a,b);self.assertEqual(r['status'],'passed');self.assertEqual(r['focal_color'],read(a/'card.json')['color'])
                self.assertEqual(r['checked'][0]['nn_calls'],2 if opponent in ('C0','A25','B26') else 1)
                if opponent=='H4':self.assertEqual(r['checked'][0]['nn_calls'],1)

    def test_actual_candidate_and_no_new_forward(self):
        p=read(HERE/'package.json');self.assertEqual(sha(ROOT/p['path']),p['zip_sha256']);self.assertEqual(sha(p['desktop_path']),p['zip_sha256'])
        old=ROOT/'experiments/2026-10-26_d1-inference-first/implementation/build/runtime'
        for name in ['mission_hooks.py','mission_truth.py','factory_probe.py','cold_gate.py','evidence.py']:
            self.assertEqual(sha(HERE/'implementation/build/runtime'/name),sha(old/name))

    def test_lossless_source_payload_four_cells(self):
        s=read(HERE/'campaign.json');state=dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']});r=launch.resource(s,state)
        release=dict(gates=s['inherited_input_gates'],allocation=dict(status='reserved',plan_sha256=s['plan_sha256'],build_manifest_sha256=s['implementation_build_sha256'],components=r['components'],total_reserved_bytes=r['total_reserved_bytes'],deadline_utc=s['stage_deadline_utc']))
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);build.notebook(s,s['jobs'][0],release,folder);n=read(folder/'notebook.ipynb');self.assertEqual(len(n['cells']),4)
            tree=ast.parse(n['cells'][0]['source']);data_node=tree.body[1].value.args[0].args[0].args[0]
            data=json.loads(gzip.decompress(base64.b64decode(ast.literal_eval(data_node))))
            self.assertEqual(data['SPEC'],s);self.assertEqual(data['JOB'],s['jobs'][0]);self.assertEqual(data['GATES'],s['inherited_input_gates'])
            self.assertEqual({k:hashlib.sha256(v.encode()).hexdigest() for k,v in data['IMPLEMENTATION_FILES'].items()},s['implementation_files'])
            self.assertEqual({k:hashlib.sha256(v.encode()).hexdigest() for k,v in data['HELPER_FILES'].items()},s['helpers_sha256'])

    def test_reserve_all_future_and_failures_bounded(self):
        s=read(HERE/'campaign.json');state=dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']});r=resources.reserve(s,state)
        self.assertTrue(r['fits']);self.assertEqual(sum(r['components'].values()),r['total_reserved_bytes'])
        self.assertEqual(r['components']['future'],s['budget']['confirmation_future_forecast_bytes']+128*1024**2)
        for j in s['jobs']:
            self.assertLessEqual(len(j['cards']),14);self.assertEqual(j['failure_native_cap_bytes']+3*1024**2,j['all_raw_lease_bytes']+j['failure_extra_bytes'])
        self.assertLessEqual(5*s['jobs'][0]['failure_extra_bytes'],128*1024**2)
        bad=copy.deepcopy(state);bad['jobs'][s['jobs'][0]['id']]['attempts']=['missing%d'%i for i in range(50)]
        self.assertFalse(resources.reserve(s,bad)['fits'])

    def test_lowered_allocation_refused(self):
        j=read(HERE/'campaign.json')['jobs'][0]
        with self.assertRaises(AssertionError):resources.job_bound(j,dict(jobs={j['id']:dict(all_raw_lease_bytes=j['all_raw_lease_bytes']-1)}))

    def test_fixedN_stats_and_no_partial_guard_gate(self):
        cards=read(HERE/'implementation/plan.json')['cards'];main=[c for c in cards if c['stage']=='main'];rows=[dict(c,score=.4 if c['variant']=='F' else .6+.001*(c['seed']%3),verified=True,error=None) for c in main]
        self.assertEqual(evaluate(rows,cards,'R','exploration','main')['status'],'passed')
        with self.assertRaises(ValueError):evaluate(rows[:-1],cards,'R','exploration','main')
        with self.assertRaises(ValueError):evaluate([dict(c,score=.5,verified=True,error=None) for c in cards if c['job_id'].startswith('pilot') and c['stage']=='guard'],cards,'R','exploration','guard')
        zero=[dict(r,score=.5) for r in rows];self.assertEqual(evaluate(zero,cards,'R','exploration','main')['status'],'not_passed')

    def test_metadata_and_no_local_native_ML(self):
        s=read(HERE/'campaign.json');rel=dict(gates=s['inherited_input_gates']);m=dict(currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=s['docker_image'],datasetDataSources=[s['dataset_input']],kernelDataSources=s['kernel_inputs']+[g['kernel_ref'] for g in rel['gates'].values()],language='python',kernelType='notebook')
        launch.metadata_matches(m,s,rel)
        with self.assertRaises(AssertionError):launch.metadata_matches(dict(m,enableGpu=True),s,rel)
        with self.assertRaises(RuntimeError):native_only()
        self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))

    def test_frozen_source_and_python310(self):
        m=read(HERE/'build_manifest.json')
        for k,v in m['sources_sha256'].items():self.assertEqual(sha(HERE/k),v)
        for k,v in m['implementation_files'].items():self.assertEqual(sha(HERE/'implementation'/k),v)
        for p in HERE.rglob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))

    def test_string_dependency_gate_and_receipts(self):
        s=read(HERE/'campaign.json');state=dict(jobs={j['id']:dict(attempts=[]) for j in s['jobs']});job=s['jobs'][1]
        self.assertFalse(campaign.eligible(job,s,state,[]))
        for j in s['jobs']:self.assertTrue(set(j['requires'])<=set(state['jobs']))
        old=launch.HERE
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/'runs/prior';save(a/'job01/recovered/inventory.json',{});save(a/'verified_rows.json',[dict(verified=True)])
            report=dict(status='api_and_all_files_verified',archive_inventory_sha256=sha(a/'job01/recovered/inventory.json'),verified_rows_file=str(a/'verified_rows.json'),verified_rows_sha256=sha(a/'verified_rows.json'))
            save(a/'job01/recovery_report.json',report)
            state['jobs']['pilot_01'].update(accepted_attempt='runs/prior',accepted_report_sha256=sha(a/'job01/recovery_report.json'))
            self.assertTrue(campaign.eligible(job,s,state,[]));self.assertFalse(campaign.eligible(job,s,state,['a','b']))
            try:
                launch.HERE=root;self.assertEqual(set(launch.dependency_proofs(job,state)),{'pilot_01'})
                save(a/'verified_rows.json',[])
                with self.assertRaises(AssertionError):launch.dependency_proofs(job,state)
            finally:launch.HERE=old

    def test_complete_four_card_resource_job_and_missing_case_rejection(self):
        job=read(HERE/'campaign.json')['jobs'][0];plan=read(HERE/'implementation/plan.json')
        self.assertEqual(len(job['cards']),4)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            paths=[fixture(root,plan['cards'].index(c)) for c in job['cards']]
            checked=check_job(root,job)
            self.assertEqual((checked['verified_matches'],checked['verified_pairs']),(4,2))
            bad=read(paths[0]/'PoolFocal_policy_probe.json')
            bad['actual_isDeterministic']=not bad['actual_isDeterministic'];save(paths[0]/'PoolFocal_policy_probe.json',bad)
            with self.assertRaises(ValueError):check_job(root,job)

    def test_blue_and_every_guard_opponent_contract(self):
        plan=read(HERE/'implementation/plan.json')
        for opponent in ('H4','C0','A25','BenchMark'):
            for color in ('Red','Blue'):
                indices=[i for i,c in enumerate(plan['cards']) if c['opponent']==opponent and c['color']==color][:2]
                with tempfile.TemporaryDirectory() as tmp:
                    a,b=sorted([fixture(Path(tmp),i) for i in indices],key=lambda p:read(p/'card.json')['variant']!='F')
                    value=comparison(a,b)
                    self.assertEqual(value['focal_color'],color);self.assertEqual(value['config_differences'],[])
                    self.assertEqual(value['policy_deterministic'],{'F':False,'D1':True})

    def test_resource_rows_not_performance_and_all_frozen_pairs_fit_notebook(self):
        plan=read(HERE/'implementation/plan.json');spec=read(HERE/'campaign.json')
        resource=[c for c in plan['cards'] if c['stage']=='resource']
        self.assertEqual(len(resource),2)
        main=[dict(c,score=.5,verified=True,error=None) for c in plan['cards'] if c['stage']=='main']
        with self.assertRaises(ValueError):evaluate(main+[dict(resource[0],score=1.,verified=True,error=None)],plan['cards'],'R','exploration','main')
        for job in spec['jobs']:
            self.assertLessEqual(len(job['cards'])*1800+900,28800-900)
        fixed=read(ROOT/'experiments/2026-10-26_d1-inference-first/next_comparison_spec.json')['cards']
        byid={c['card_id']:c for c in fixed}
        for c in plan['cards']:
            if c['stage'] in ('main','guard'):
                for k,v in byid[c['card_id']].items():self.assertEqual(c[k],v)


if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    save(HERE/'verification.json',dict(status='passed' if r.wasSuccessful() else 'failed',tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),build_manifest_sha256=sha(HERE/'build_manifest.json'),synthetic_only_not_performance=True,local_ml_ray_runs=0))
    sys.exit(not r.wasSuccessful())
