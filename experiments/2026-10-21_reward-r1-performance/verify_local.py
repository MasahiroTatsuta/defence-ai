"""stdlib/AST/mockのみ。予算・段階拒否・実準備セル・採否接続の回帰。"""
import ast
import copy
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from common import HERE,ROOT,read,save,sha
import build,gates
sys.path.insert(0,str(HERE/'runtime'))
import run_cpu,c0_reference,cpu_runtime,check_block,artifacts


class Performance(unittest.TestCase):
    def setUp(self):
        self.spec=read(HERE/'campaign.json');self.job=self.spec['jobs'][0]
        self.release=dict(job_id=self.job['id'],stage_gate_passed=True,first_triple_gate_passed=True,resource_reserved=True,
            recovery_gates={'cpu_smoke_001':self.spec['first_recovery_gate']},all_raw_lease_bytes=self.job['all_raw_lease_bytes'],
            stage_deadline_utc='2026-12-01T00:00:00+00:00')
    def slim(self):
        s=copy.deepcopy(self.spec);s['jobs']=[self.job];s['release']=copy.deepcopy(self.release);return s
    def test_original1770_and_independent_seeds_preserved(self):
        old=read(build.BASE/'campaign.json')['jobs'][1:]
        self.assertEqual([c for j in old for g in j['blocks'] for c in g],[c for j in self.spec['jobs'] for g in j['blocks'] for c in g])
        self.assertEqual(len(self.spec['jobs']),152)
        self.assertTrue(all(3<=sum(map(len,j['blocks']))<=12 for j in self.spec['jobs']))
        self.assertTrue(all(sum(map(len,next(j for j in self.spec['jobs'] if j['phase']==phase)['blocks']))==3 for phase in gates.PHASES))
        for key,pin in read(build.BASE/'campaign.json')['helpers_sha256'].items():
            if key!='run_cpu.py':self.assertEqual(pin,self.spec['helpers_sha256'][key])
        self.assertEqual(self.spec['cpu_binding'],read(build.BASE/'campaign.json')['cpu_binding'])
    def test_native_release_rejects_each_closed_gate_and_unbound_card(self):
        s=self.slim();run_cpu.authorize(s,self.job)
        for field in ('stage_gate_passed','first_triple_gate_passed','resource_reserved'):
            bad=copy.deepcopy(s);bad['release'][field]=False
            with self.assertRaises(ValueError):run_cpu.authorize(bad,self.job)
        bad=copy.deepcopy(self.job);bad['blocks'][0][0]['seed']+=1
        with self.assertRaises(ValueError):run_cpu.authorize(s,bad)
        bad=self.slim();bad['jobs'][0]=copy.deepcopy(self.job);bad['jobs'][0]['blocks']*=5
        with self.assertRaises(ValueError):run_cpu.authorize(bad,bad['jobs'][0])
    def test_reservation_counts_every_future_card_and_failed_duplicate(self):
        states={j['id']:dict(attempts=[]) for j in self.spec['jobs']}
        first=gates.resource_reservation(self.spec,states)
        self.assertEqual(first['total_reserved_bytes'],self.spec['resource']['original_forecast_bytes'])
        with tempfile.TemporaryDirectory() as tmp,patch.object(gates,'HERE',Path(tmp)):
            states[self.job['id']]['attempts']=['a1','a2']
            save(Path(tmp)/'a1/job01/post_once.lock',{})
            extra=gates.resource_reservation(self.spec,states)
            self.assertGreaterEqual(extra['retry_reserved_or_retained_bytes'],self.job['all_raw_lease_bytes'])
            bad=copy.deepcopy(self.spec);bad['resource']['cap_bytes']=1
            self.assertFalse(gates.resource_reservation(bad,states)['fits'])
    def test_stage_rejects_absent_failed_gate_and_missing_first(self):
        states={j['id']:dict(attempts=[]) for j in self.spec['jobs']}
        with tempfile.TemporaryDirectory() as tmp,patch.object(gates,'HERE',Path(tmp)):
            self.assertEqual(gates.prerequisites(self.spec,states,'exploration_primary'),self.job['id'])
            with self.assertRaises(ValueError):gates.prerequisites(self.spec,states,'exploration_extra')
            save(Path(tmp)/'gates/exploration_primary.json',dict(status='not_passed'))
            with self.assertRaises(ValueError):gates.prerequisites(self.spec,states,'exploration_extra')
            with self.assertRaises(ValueError):gates.phase_report(self.spec,states,'exploration_primary')
    def test_compare_connection_rejects_incomplete_nan_duplicates_zero_se(self):
        mod=gates.comparison();keys=sorted(mod.planned('exploration','primary'));rows=[]
        seeds=sorted({k[1] for k in keys})
        for stage,seed,op,color,variant in keys:
            rows.append(dict(stage=stage,seed=seed,opponent=op,color=color,variant=variant,
                score=0.7+seeds.index(seed)*0.001 if variant=='R1' else 0.4,error=False,verified=True,offline=True,cold=True,
                action_max_seconds=1,peak_rss_gib=1,artifact_sha256='0'*64))
        self.assertEqual(mod.evaluate(rows,'exploration','primary')['status'],'passed')
        for broken in (rows[:-1],rows+[rows[0]], [dict(r,score=float('nan')) if i==0 else r for i,r in enumerate(rows)]):
            with self.assertRaises(ValueError):mod.evaluate(broken,'exploration','primary')
        constant=[dict(r,score=0.7 if r['variant']=='R1' else 0.4) for r in rows]
        self.assertEqual(mod.evaluate(constant,'exploration','primary')['status'],'not_passed')
        harmful=[dict(r,score=0.1+seeds.index(r['seed'])*0.001) if r['variant']=='R1' else r for r in rows]
        self.assertEqual(mod.evaluate(harmful,'exploration','primary')['status'],'not_passed')
    def test_generated_four_cells_bound_release_global_deadline_and_c0_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);job=dict(self.job,notebook=str(tmp/'notebook.ipynb'),run_prefix='test_')
            slim=build.notebook(self.spec,job,self.release,tmp);nb=read(tmp/'notebook.ipynb')
            values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body[:4]}
            self.assertEqual(values['SPEC'],slim);self.assertEqual(values['JOB'],job)
            self.assertEqual({n:hashlib.sha256(v.encode()).hexdigest() for n,v in values['HELPER_FILES'].items()},self.spec['helpers_sha256'])
            self.assertIn("datetime.fromisoformat(SPEC['release']['stage_deadline_utc'])",nb['cells'][0]['source'])
            self.assertIn("REPO/'SubmissionAgent'",nb['cells'][0]['source']);self.assertIn("install('/kaggle/input',REPO/'FinalL50',SPEC)",nb['cells'][0]['source'])
            self.assertEqual(len(nb['cells']),4)
            for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
    def test_real_prepare_tail_restores_all_dependencies_and_reference_sha(self):
        first=ROOT/'experiments/2026-10-20_reward-r1-cpu-first/job01/recovered/files';source,=first.iterdir()
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);spec=copy.deepcopy(self.spec);bundle=tmp/'bundle';bundle.mkdir()
            with zipfile.ZipFile(ROOT/spec['archives']['H4']['path']) as z:
                for n in z.namelist():
                    p=bundle/'payload/eval/H4'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
            b=bundle/'payload/eval/Agents/BenchMark/__init__.py';b.parent.mkdir(parents=True);b.write_text('fixture=True\n')
            shutil.copyfile(source/'submission'/spec['l50_zip_name'],bundle/'source.zip')
            spec['bundle_files']={str(p.relative_to(bundle)):sha(p) for p in (bundle/'payload').rglob('*') if p.is_file()}
            spec.update(zip_name='source.zip',zip_sha256=sha(bundle/'source.zip'),agent_files=spec['l50_files'])
            build.notebook(spec,self.job,self.release,tmp);nb=read(tmp/'notebook.ipynb');out=tmp/'output';out.mkdir();repo=tmp/'repo';repo.mkdir()
            body=next(n.body for n in ast.parse(nb['cells'][0]['source']).body if isinstance(n,ast.Try))
            start=next(i for i,n in enumerate(body) if ast.unparse(n)=='REPO.mkdir()')+1
            namespace=dict(SPEC=spec,BUNDLE=bundle,REPO=repo,OUT=out,read=read,save=save,sha=sha,shutil=shutil,state={},network={},DIST=tmp,extract_zip=artifacts.extract_zip)
            with patch.object(artifacts,'find_inputs',return_value=[source/'evidence_inventory.json']):
                exec(compile(ast.Module(body=body[start:],type_ignores=[]),'actual_new_prepare','exec'),namespace)
            for name in ('SubmissionAgent','H4','Agents/BenchMark'):self.assertTrue((repo/name/'__init__.py').exists())
            self.assertEqual({p.name:sha(p) for p in (repo/'FinalL50').iterdir()},spec['l50_files'])
            self.assertFalse(list(out.rglob('*.zip')))
    def test_run_all_groups_and_mac_guard(self):
        s=self.slim()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run'
            with patch.object(run_cpu.sys,'platform','linux'),patch.object(run_cpu.sys,'version_info',(3,10)),patch.object(run_cpu,'materialize',return_value={}),patch.object(cpu_runtime,'run'),patch.object(check_block,'verify_block',side_effect=lambda d,g:dict(cards=g,status='passed')):
                run_cpu.run_job(out,Path(tmp),s,self.job,10**20)
            self.assertEqual(read(out/'summary.json')['completed_blocks'],[g[0]['block_id'] for g in self.job['blocks']])
        with patch.object(run_cpu.sys,'platform','darwin'),patch.object(cpu_runtime,'run',side_effect=AssertionError('native forbidden')):
            with self.assertRaises(RuntimeError):run_cpu.run_job(Path('/unused'),Path('/unused'),s,self.job,10**20)
    def test_duplicate_waits_for_earlier_attempt_and_selects_without_scores(self):
        import campaign
        spec=copy.deepcopy(self.spec);spec['jobs']=[self.job]
        states={self.job['id']:dict(attempts=['earlier','later'])};state=dict(jobs=states)
        watches={'earlier':dict(status='watching'),'later':dict(status='complete',raw_bytes=100,verified_matches=3)}
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(gates,'HERE',Path(tmp)),patch.object(campaign,'ensure_watch'),patch.object(campaign,'live_watch',side_effect=lambda n:watches[n]):
            campaign.collect(spec,state);self.assertNotIn('accepted_attempt',states[self.job['id']])
            save(Path(tmp)/'earlier/job01/recovery_report.json',{'status':'fixture'})
            watches['earlier']=dict(status='complete',raw_bytes=90,verified_matches=3)
            campaign.collect(spec,state);self.assertEqual(states[self.job['id']]['accepted_attempt'],'earlier')
            self.assertEqual(state['verified_matches'],3)
    def test_failed_phase_gate_stops_before_extra_and_confirmation_post(self):
        import campaign
        spec=copy.deepcopy(self.spec);spec['jobs']=[self.job]
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign.launch,'frozen',return_value=spec),patch.object(campaign,'collect',return_value=([],[])),patch.object(campaign,'phase_report',return_value={'status':'not_passed'}),patch.object(campaign.launch,'push',side_effect=AssertionError('POST forbidden')),patch.object(campaign.time,'sleep'),patch.object(campaign.sys,'platform','linux'):
            save(Path(tmp)/'state.json',dict(status='running',phase='exploration_primary',phase_index=0,stage_deadlines={},jobs={self.job['id']:dict(accepted_attempt='fixture',attempts=[])}))
            campaign.main();self.assertEqual(read(Path(tmp)/'state.json')['status'],'not_passed')
    def test_owner_listing_empty_slug_uses_canonical_ref_for_live_status(self):
        import launch
        rows=[dict(ref='masahirotatsuta/defence-ai301',slug='',currentVersionNumber=1,lastRunTime='fixture',enableGpu=False)]
        with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'HERE',Path(tmp)),patch.object(launch,'listing',return_value=rows),patch.object(launch,'get',return_value={'status':'complete'}) as get:
            owned,active=launch.live_slots('placeholder',Path(tmp));self.assertEqual(active,[])
            self.assertIn('kernelSlug=defence-ai301',get.call_args.args[0])
    def test_live_missing_session_is_not_a_success_and_other_errors_block(self):
        import launch
        from urllib.error import HTTPError
        rows=[dict(ref='masahirotatsuta/draft',slug='',currentVersionNumber=0,lastRunTime='',enableGpu=False)]
        for code in (404,403):
            with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'HERE',Path(tmp)),patch.object(launch,'listing',return_value=rows),patch.object(launch,'get',side_effect=HTTPError('fixture',code,'fixture',{},None)):
                if code==403:
                    with self.assertRaises(ConnectionError):launch.live_slots('placeholder',Path(tmp))
                else:
                    owned,active=launch.live_slots('placeholder',Path(tmp));self.assertEqual(active,[])
                    self.assertEqual(read(Path(tmp)/'live_status_observations.json')[0]['status']['status'],'not_found')
    def test_live_rate_limit_stops_remaining_queries_and_keeps_partial_cache(self):
        import launch
        from urllib.error import HTTPError
        rows=[dict(ref='masahirotatsuta/fixture'+str(i),slug='',currentVersionNumber=1,lastRunTime='',enableGpu=False) for i in range(3)]
        with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'HERE',Path(tmp)),patch.object(launch,'listing',return_value=rows),patch.object(launch.time,'sleep'),patch.object(launch,'get',side_effect=[{'status':'complete'},HTTPError('fixture',429,'fixture',{},None)]) as get:
            with self.assertRaises(ConnectionError):launch.live_slots('placeholder',Path(tmp))
            self.assertEqual(get.call_count,2);self.assertEqual(len(read(Path(tmp)/'terminal_cache.json')),1)
    def test_archived_input404_requires_exact_saved_manifest_not_fake_complete(self):
        import io,launch
        from urllib.error import HTTPError
        spec=copy.deepcopy(self.spec);data=b'{"fixture":true}';spec['bundle_manifest_sha256']=hashlib.sha256(data).hexdigest()
        spec['archived_input_proofs']={spec['kernel_inputs'][0]:[dict(suffix='/bundle_manifest.json',sha256=spec['bundle_manifest_sha256'])]}
        files=[dict(fileName='bundle/bundle_manifest.json',url='placeholder')]
        with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'get',side_effect=HTTPError('fixture',404,'fixture',{},None)),patch.object(launch,'fetch_files',return_value=(files,None)),patch.object(launch.urllib.request,'urlopen',side_effect=lambda *a,**k:io.BytesIO(data)):
            out=Path(tmp);result=launch.input_status(spec,spec['kernel_inputs'][0],'placeholder',out)
            self.assertEqual(result['status'],'archived_saved_output_verified');self.assertNotEqual(result['status'],'complete')
            self.assertNotIn('url',read(out/'defence-ai226_output-list.json')[0])
            bad=copy.deepcopy(spec);bad['archived_input_proofs'][spec['kernel_inputs'][0]][0]['sha256']='0'*64
            with self.assertRaises(ValueError):launch.input_status(bad,bad['kernel_inputs'][0],'placeholder',out)
            with self.assertRaises(HTTPError):launch.input_status(spec,spec['kernel_inputs'][1],'placeholder',out)
    def test_post_guard_pins_four_inputs_and_never_posts_twice(self):
        import io,json,launch
        with tempfile.TemporaryDirectory() as tmp,patch.object(launch,'ROOT',Path(tmp)),patch.object(launch,'frozen'),patch.object(launch,'token',return_value='placeholder'),patch.object(launch,'current',return_value={'status':'running'}),patch.object(launch.subprocess,'run') as git,patch.object(launch.urllib.request,'urlopen',side_effect=lambda *a,**k:io.BytesIO(b'{"versionNumber":1,"kernelId":1}')) as post:
            a=Path(tmp)/'attempt';save(a/'spec.json',self.spec);save(a/'release.json',self.release);save(a/'notebook.ipynb',{'cells':[]})
            save(a/'job01/execution.json',dict(slug='fixture',notebook_sha256=sha(a/'notebook.ipynb'),spec_sha256=sha(a/'spec.json'),release_sha256=sha(a/'release.json')))
            launch.push(a)
            args=git.call_args.args[0]
            self.assertEqual(args[5:],['attempt/notebook.ipynb','attempt/spec.json','attempt/release.json','attempt/job01/execution.json'])
            with self.assertRaises(FileExistsError):launch.push(a)
            self.assertEqual(post.call_count,1)
    def test_watch_reuses_live_loggers_and_uses_sdk_status_query_fields(self):
        import urllib.parse,watch,launch
        self.assertEqual(urllib.parse.parse_qs(launch.query('fixture')),dict(userName=['masahirotatsuta'],kernelSlug=['fixture']))
        with tempfile.TemporaryDirectory() as tmp,patch.object(watch,'alive',return_value=True),patch.object(watch.launch,'get',return_value={'status':'complete'}),patch.object(watch.launch,'token',return_value='placeholder'),patch.object(watch.launch,'recover',return_value=({'verified_matches':3},100)),patch.object(watch.subprocess,'Popen',side_effect=AssertionError('duplicate logger forbidden')):
            a=Path(tmp);save(a/'job01/execution.json',dict(slug='fixture'))
            save(a/'watch_state.json',dict(sse_pid=123,response_watch_pid=124))
            watch.main(a);state=read(a/'watch_state.json')
            self.assertEqual(state['status'],'complete');self.assertTrue(state['sse_adopted']);self.assertTrue(state['response_watch_adopted'])


if __name__=='__main__':
    manifest=read(HERE/'build_manifest.json')
    assert manifest['campaign_sha256']==sha(HERE/'campaign.json')
    for name,pin in manifest['sources_sha256'].items():assert sha(HERE/name)==pin,'rebuild required before testing: '+name
    for name,pin in manifest['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Performance))
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',tests=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_runs=0,api_posts=0,local_model_ray_runs=0))
