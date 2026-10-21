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
import transport


class Performance(unittest.TestCase):
    def setUp(self):
        self.temp_rate=tempfile.TemporaryDirectory();self.addCleanup(self.temp_rate.cleanup)
        rate_patch=patch.object(transport,'HERE',Path(self.temp_rate.name));rate_patch.start();self.addCleanup(rate_patch.stop)
        self.spec=read(HERE/'campaign.json');self.job=self.spec['jobs'][36]
        self.release=dict(job_id=self.job['id'],stage_gate_passed=True,first_pair_gate_passed=True,resource_reserved=True,
            recovery_gates={'cpu_smoke_001':self.spec['first_recovery_gate']},all_raw_lease_bytes=self.job['all_raw_lease_bytes'],
            stage_deadline_utc='2026-12-01T00:00:00+00:00')
    def slim(self):
        s=copy.deepcopy(self.spec);s['jobs']=[self.job];s['release']=copy.deepcopy(self.release);return s
    def test_design_cards_and_only_primary_authorized(self):
        planned=read(build.DESIGN/'jobs.json');actual=[c for j in self.spec['jobs'] for g in j['blocks'] for c in g];expected=[c for j in planned for g in j['pairs'] for c in g]
        self.assertEqual([{k:c[k] for k in expected[0]} for c in actual],expected);self.assertEqual(len(actual),840)
        self.assertEqual(len(self.spec['jobs']),73);self.assertEqual(self.spec['authorized_job_ids'],[j['id'] for j in self.spec['jobs'][36:]])
        self.assertEqual(self.spec['authorized_matches'],438);self.assertEqual(sum(sum(map(len,j['blocks'])) for j in self.spec['jobs'][36:]),438)
        self.assertEqual(self.spec['cpu_binding'],read(build.BASE/'campaign.json')['cpu_binding']);self.assertEqual(self.spec['helpers_sha256'],read(build.BASE/'campaign.json')['helpers_sha256'])

    def test_native_gates_and_reject_triples_wrong_arms_or_changed_cards(self):
        run_cpu.authorize(self.slim(),self.job)
        for field in ('stage_gate_passed','first_pair_gate_passed','resource_reserved'):
            bad=self.slim();bad['release'][field]=False
            with self.assertRaises(ValueError):run_cpu.authorize(bad,self.job)
        for change in ('triple','wrong_arm','seed'):
            bad=self.slim();job=bad['jobs'][0]=copy.deepcopy(self.job)
            if change=='triple':job['blocks'][0].append(dict(job['blocks'][0][0]))
            elif change=='wrong_arm':job['blocks'][0][1]['variant']='R1'
            else:job['blocks'][0][1]['seed']+=1
            with self.assertRaises(ValueError):run_cpu.authorize(bad,job)
    def test_complete_reservations_and_bad_caps(self):
        states={j['id']:dict(attempts=[]) for j in self.spec['jobs']};states.update(copy.deepcopy(self.spec['inherited_jobs']))
        report=gates.resource_reservation(self.spec,states);self.assertTrue(report['fits'])
        if self.spec.get('logging_reallocation'):
            previous=read(HERE/'incidents/363-log-lease/campaign.json')
            self.assertEqual(gates.resource_reservation(previous,states)['total_reserved_bytes'],self.spec['resource']['original_forecast_bytes'])
            self.assertGreater(report['total_reserved_bytes'],self.spec['resource']['original_forecast_bytes'])
        else:self.assertEqual(report['total_reserved_bytes'],self.spec['resource']['original_forecast_bytes'])
        bad=copy.deepcopy(self.spec);bad['resource']['cap_bytes']=1;self.assertFalse(gates.resource_reservation(bad,states)['fits'])
        with tempfile.TemporaryDirectory() as tmp,patch.object(gates,'HERE',Path(tmp)):
            states[self.job['id']]['attempts']=['earlier','later'];save(Path(tmp)/'earlier/job01/post_once.lock',{})
            r=gates.resource_reservation(self.spec,states);self.assertGreaterEqual(r['retry_reserved_or_retained_bytes'],self.job['all_raw_lease_bytes'])

    def test_incomplete_phase_and_failed_primary_cannot_pass(self):
        states={j['id']:dict(attempts=[]) for j in self.spec['jobs']}
        with tempfile.TemporaryDirectory() as tmp,patch.object(gates,'HERE',Path(tmp)):
            self.assertEqual(gates.prerequisites(self.spec,states,'primary'),'primary_001')
            with self.assertRaises(ValueError):gates.phase_report(self.spec,states,'primary')
            with self.assertRaises(ValueError):gates.prerequisites(self.spec,states,'extra')
            save(Path(tmp)/'gates/primary.json',dict(status='not_passed'))
            with self.assertRaises(ValueError):gates.prerequisites(self.spec,states,'extra')
        self.assertEqual(gates.comparison().decision(dict(phase='primary',status='passed')),'await_extra_no_adoption')
    def test_launcher_rejects_unrequested_job_before_any_api(self):
        import launch
        for job in (self.spec['jobs'][0],self.spec['jobs'][35]):
            with patch.object(launch,'frozen',return_value=self.spec),patch.object(launch,'token',side_effect=AssertionError('API forbidden')):
                with self.assertRaises(PermissionError):launch.preflight(job,{},'unused',Path('/unused'))

    def test_campaign_completes_primary_without_extra_post(self):
        import campaign
        for passed in (True,False):
            state=dict(status='running',phase='extra',phase_index=1,stage_deadlines=self.spec['fixed_stage_deadlines'],verified_matches=840,jobs={j['id']:dict(attempts=[]) for j in self.spec['jobs']})
            state['jobs'].update(copy.deepcopy(self.spec['inherited_jobs']))
            for j in self.spec['jobs'][36:]:state['jobs'][j['id']].update(accepted_attempt='fixture',verified_matches=sum(map(len,j['blocks'])))
            report=dict(phase='extra',status='passed' if passed else 'not_passed')
            with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign.launch,'frozen',return_value=self.spec),patch.object(campaign,'collect',return_value=([],[])),patch.object(campaign,'phase_report',return_value=report),patch.object(campaign,'sha',return_value='fixture'),patch.object(campaign.launch,'push',side_effect=AssertionError('post after all complete forbidden')),patch.object(campaign.sys,'platform','linux'):
                save(Path(tmp)/'state.json',state);save(Path(tmp)/'gates/primary.json',dict(phase='primary',status='passed'));campaign.main();done=read(Path(tmp)/'state.json')
                self.assertEqual(done['status'],'complete' if passed else 'not_passed');self.assertEqual(done['unstarted_matches'],0);self.assertTrue(done['performance_gate_evaluated']);self.assertFalse(done['R0_adopted'])

    def test_inheritance_and_deadline_are_exactly_preserved(self):
        complete,state,jobs=build.inherited();self.assertEqual(self.spec['fixed_stage_deadlines'],state['stage_deadlines']);self.assertEqual(self.spec['study_started_utc'],state['started_utc']);self.assertEqual(jobs,self.spec['inherited_jobs']);self.assertEqual(sum(j['verified_matches'] for j in jobs.values()),402)
        self.assertEqual(len(jobs),36);self.assertTrue(all(Path(j['accepted_attempt']).is_absolute() for j in jobs.values()));self.assertEqual(self.spec['new_native_matches'],438)
        first=jobs['extra_001'];self.assertEqual(len(first['attempts']),2);self.assertEqual(len(first['resolved_failed_attempts']),1);self.assertIn(first['resolved_failed_attempts'][0],first['attempts'])
        self.assertEqual(self.spec['resource']['baseline_bytes'],read(build.BASE/'campaign.json')['resource']['baseline_bytes'])

    def test_failed_attempt_never_counts_as_success_and_requires_explicit_resolution(self):
        import campaign
        spec=copy.deepcopy(self.spec);spec['jobs']=[self.job]
        states={self.job['id']:dict(attempts=['failed'])};state=dict(jobs=states)
        watches={'failed':dict(status='failed',reason='fixture failure')}
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(gates,'HERE',Path(tmp)),patch.object(campaign,'ensure_watch'),patch.object(campaign,'live_watch',side_effect=lambda n:watches[n]):
            active,errors=campaign.collect(spec,state)
            self.assertTrue(errors);self.assertEqual(state['verified_matches'],0)
            self.assertNotIn('accepted_attempt',states[self.job['id']])
            states[self.job['id']]['resolved_failed_attempts']=['failed']
            active,errors=campaign.collect(spec,state)
            self.assertFalse(errors);self.assertEqual(state['verified_matches'],0)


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
        watches={'earlier':dict(status='watching'),'later':dict(status='complete',raw_bytes=100,verified_matches=12)}
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(gates,'HERE',Path(tmp)),patch.object(campaign,'ensure_watch'),patch.object(campaign,'live_watch',side_effect=lambda n:watches[n]):
            campaign.collect(spec,state);self.assertNotIn('accepted_attempt',states[self.job['id']])
            save(Path(tmp)/'earlier/job01/recovery_report.json',{'status':'fixture'})
            watches['earlier']=dict(status='complete',raw_bytes=90,verified_matches=12)
            campaign.collect(spec,state);self.assertEqual(states[self.job['id']]['accepted_attempt'],'earlier')
            self.assertEqual(state['verified_matches'],12)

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
        with tempfile.TemporaryDirectory() as tmp,patch.object(watch,'alive',return_value=True),patch.object(watch.launch,'get',return_value={'status':'complete'}),patch.object(watch.launch,'token',return_value='placeholder'),patch.object(watch.launch,'recover',return_value=({'verified_matches':2},100)),patch.object(watch.subprocess,'Popen',side_effect=AssertionError('duplicate logger forbidden')):
            a=Path(tmp);save(a/'job01/execution.json',dict(slug='fixture'))
            save(a/'watch_state.json',dict(sse_pid=123,response_watch_pid=124))
            watch.main(a);state=read(a/'watch_state.json')
            self.assertEqual(state['status'],'complete');self.assertTrue(state['sse_adopted']);self.assertTrue(state['response_watch_adopted'])

    def test_primary_and_later_extra_refused_before_api_and_native(self):
        import launch
        for job in (self.spec['jobs'][0],self.spec['jobs'][35]):
            with patch.object(launch,'frozen',return_value=self.spec),patch.object(launch,'token',side_effect=AssertionError('API forbidden')):
                with self.assertRaises(PermissionError):launch.preflight(job,{},'unused',Path('/unused'))
            bad=copy.deepcopy(self.spec);bad['jobs']=[job];bad['release']=dict(self.release,job_id=job['id'])
            with self.assertRaises(ValueError):run_cpu.authorize(bad,job)
        run_cpu.authorize(self.slim(),self.job)

    def test_rate_limit_seconds_date_shared_between_status_and_sse(self):
        import io,urllib.request
        from urllib.error import HTTPError
        with patch.object(transport.time,'time',return_value=1000):
            with patch.object(transport.urllib.request,'urlopen',side_effect=HTTPError('fixture',429,'limit',{'Retry-After':'120'},None)):
                with self.assertRaises(HTTPError):transport.open_api(urllib.request.Request('https://example.invalid'))
            shared=read(Path(self.temp_rate.name)/'api_rate.json');self.assertEqual(shared['http429_count'],1)
            self.assertEqual(transport.delay_or_grant(1001),120);self.assertEqual(transport.delay_or_grant(1121),0)
            self.assertAlmostEqual(transport.delay_or_grant(1121),1.2)
        self.assertEqual(transport.retry_seconds('Thu, 01 Jan 1970 00:20:00 GMT',1000),200)
        self.assertEqual(transport.retry_seconds('invalid',1000),60)
        import follow,launch
        self.assertIs(follow.open_api,transport.open_api)
        self.assertIs(launch.get,transport.get)
        self.assertIs(transport.upstream.get,transport.get)

    def test_silence_does_not_reset_from_running_and_terminal_has_priority(self):
        import importlib.util
        path=ROOT/'kaggle_nb/response_watch.py';loader=importlib.util.spec_from_file_location('response_watch_test',path);m=importlib.util.module_from_spec(loader);loader.loader.exec_module(m)
        from datetime import datetime,timezone
        now=datetime(2026,10,21,0,6,tzinfo=timezone.utc);start='2026-10-21T00:00:00+00:00'
        self.assertEqual(m.assess(start,{},'running',now)['status'],'retry_required')
        self.assertEqual(m.assess(start,{},'complete',now)['status'],'terminal')
        self.assertEqual(m.assess(start,{'event_count':1,'last_event_utc':'2026-10-21T00:05:00+00:00'},'running',now)['status'],'responsive')

    def test_no_extra_performance_decision_with_first_pair(self):
        expected=[c for j in self.spec['jobs'] for g in j['blocks'] for c in g]
        rows=[dict(c,score=.8,error=None,verified=True) for c in self.job['blocks'][0]]
        with self.assertRaises(ValueError):gates.comparison().evaluate(rows,expected,'extra')
        self.assertEqual(gates.comparison().decision(dict(phase='primary',status='passed')),'await_extra_no_adoption')


    def test_retry_has_no_sixth_slot_and_terminal_get_precedes_any_repost(self):
        import campaign
        for slots in (1,5):
            names=['runs/a'+str(i) for i in range(slots)];local_spec=copy.deepcopy(self.spec);local_spec['authorized_job_ids']=[self.job['id']]
            state=dict(status='running',phase='extra',phase_index=1,stage_deadlines=self.spec['fixed_stage_deadlines'],verified_matches=402,jobs={j['id']:dict(attempts=[]) for j in self.spec['jobs']})
            state['jobs'].update(copy.deepcopy(self.spec['inherited_jobs']));state['jobs'][self.job['id']]['attempts']=names
            with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign.launch,'frozen',return_value=local_spec),patch.object(campaign,'collect',return_value=(names,[])),patch.object(campaign,'live_watch',return_value=dict(status='watching',retry_required=True)),patch.object(campaign.launch,'get',return_value=dict(status='complete')) as get,patch.object(campaign.launch,'token',return_value='placeholder'),patch.object(campaign,'start',side_effect=AssertionError('sixth slot or terminal retry forbidden')),patch.object(campaign.time,'sleep',side_effect=StopIteration),patch.object(campaign.sys,'platform','linux'):
                save(Path(tmp)/'state.json',state);save(Path(tmp)/'gates/primary.json',dict(status='passed'));save(Path(tmp)/names[-1]/'job01/execution.json',dict(slug='fixture'))
                with self.assertRaises(StopIteration):campaign.main()
                self.assertEqual(get.call_count,1 if slots==1 else 0)
                if slots==1:self.assertTrue((Path(tmp)/names[-1]/'retry_terminal_check.json').exists())

    def test_changed_deadline_rejected_without_post(self):
        import campaign
        state=dict(status='running',stage_deadlines={'confirmation':'2099-01-01T00:00:00+00:00'},jobs=copy.deepcopy(self.spec['inherited_jobs']))
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign.launch,'frozen',return_value=self.spec),patch.object(campaign.launch,'push',side_effect=AssertionError('POST forbidden')):
            save(Path(tmp)/'state.json',state)
            with self.assertRaises(AssertionError):campaign.main()


    def test_logging_reallocation_only_and_failed_originals_reserved(self):
        base=read(build.BASE/'campaign.json');current=copy.deepcopy(self.spec['jobs']);previous=copy.deepcopy(base['jobs'])
        for j in range(36,73):
            self.assertGreaterEqual(current[j]['output_lease_bytes']-previous[j]['output_lease_bytes'],2*1024**2)
            self.assertEqual(current[j]['all_raw_lease_bytes']-current[j]['output_lease_bytes'],1024**2)
            for key in ('output_lease_bytes','all_raw_lease_bytes','projected_seconds'):current[j][key]=previous[j][key]
        self.assertEqual(current,previous);self.assertEqual(self.spec['resource']['cap_bytes'],5*1024**3)
        for key in ('action_seconds','memory_gib','bundle_environment','cpu_binding','helpers_sha256','fixed_stage_deadlines'):self.assertEqual(self.spec[key],base[key])
        report=read(HERE/'budget_review.json');self.assertTrue(report['reservation']['fits']);self.assertEqual(report['total_explicit_safety_bytes'],37*2*1024**2)
        states={j['id']:dict(attempts=[]) for j in self.spec['jobs']};states.update(copy.deepcopy(self.spec['inherited_jobs']));reserve=gates.resource_reservation(self.spec,states)
        if self.spec.get('logging_reallocation'):
            self.assertTrue(reserve['fits'])
            self.assertEqual(report['logging_reallocation_sha256'],sha(HERE/'logging_reallocation.json'))
        else:self.assertEqual(reserve,report['reservation'])
        self.assertEqual(len(states['extra_001']['attempts']),2)

    def test_363_aggregate_growth_exhausted_last_worker_and_new_floor_covers_it(self):
        import reallocate_logging as repair
        evidence=read(repair.INCIDENT/'failure_audit.json')
        self.assertGreater(evidence['partial_match_file_bytes']+evidence['worker_safety_bytes'],evidence['worker_output_cap_bytes'])
        self.assertEqual(evidence['partial_success_samples_added'],0)
        before=read(repair.INCIDENT/'campaign.json');state=read(repair.INCIDENT/'state.json')
        after,changes,reserve=repair.revised(before,state)
        self.assertTrue(reserve['fits']);self.assertTrue(changes)
        for old,new in zip(before['jobs'],after['jobs']):
            if state['jobs'][old['id']].get('accepted_attempt'):self.assertEqual(old,new)
            else:
                self.assertGreaterEqual(new['output_lease_bytes'],repair.OUTPUT_FLOOR)
                copy_new=copy.deepcopy(new)
                for key in ('output_lease_bytes','all_raw_lease_bytes'):copy_new[key]=old[key]
                self.assertEqual(copy_new,old)
        after.pop('logging_reallocation');self.assertEqual({k:v for k,v in before.items() if k!='jobs'},{k:v for k,v in after.items() if k!='jobs'})

    def test_363_reallocation_keeps_all_prior_posted_specs_and_raw_inventory(self):
        import reallocate_logging as repair
        state=read(repair.INCIDENT/'state.json');original=read(repair.INCIDENT/'campaign.json')
        after,_,_=repair.revised(original,state)
        for name,pin in read(HERE/'build_manifest.json')['helpers_sha256'].items():self.assertEqual(sha(HERE/'runtime'/name),pin)
        failed=HERE/'runs/040_extra_005_a01';saved=read(failed/'spec.json')
        prior_job=next(j for j in original['jobs'] if j['id']=='extra_005')
        self.assertEqual({k:saved['jobs'][0][k] for k in prior_job},prior_job)
        self.assertGreater(next(j for j in after['jobs'] if j['id']=='extra_005')['output_lease_bytes'],saved['jobs'][0]['output_lease_bytes'])
        self.assertEqual(sha(failed/'job01/recovered/inventory.json'),read(repair.INCIDENT/'failure_audit.json')['inventory_sha256'])
        self.assertTrue((failed/'job01/post_once.lock').exists())

    def test_inherited_first_pair_opens_remaining_jobs_and_failure_ack_survives(self):
        import campaign
        state=dict(status='running',phase='extra',phase_index=1,stage_deadlines=self.spec['fixed_stage_deadlines'],verified_matches=402,jobs={j['id']:dict(attempts=[]) for j in self.spec['jobs']})
        state['jobs'].update(copy.deepcopy(self.spec['inherited_jobs']))
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign.launch,'frozen',return_value=self.spec),patch.object(campaign,'collect',return_value=([],[])),patch.object(campaign,'start',return_value=True) as start,patch.object(campaign.time,'sleep',side_effect=StopIteration),patch.object(campaign.sys,'platform','linux'):
            save(Path(tmp)/'state.json',state);save(Path(tmp)/'gates/primary.json',dict(status='passed'))
            with self.assertRaises(StopIteration):campaign.main()
            self.assertEqual(start.call_args.args[2]['id'],'extra_002')
        inherited=self.spec['inherited_jobs']['extra_001'];self.assertIn(inherited['attempts'][0],inherited['resolved_failed_attempts'])

    def test_resume_retains_actual_progress_without_resetting_300s_clock(self):
        import watch,follow,importlib.util
        from datetime import datetime,timezone
        loader=importlib.util.spec_from_file_location('timer_resume',ROOT/'kaggle_nb/response_watch.py');timer=importlib.util.module_from_spec(loader);loader.loader.exec_module(timer)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);old=dict(event_count=20,last_event_utc='2026-10-21T14:00:00+00:00',status='following')
            save(folder/'live/state.json',old);(folder/'live/events.jsonl').write_text('immutable\n')
            live=watch.prepare_live(folder);seed=follow.initial_progress(live,dict(event_count=0))
            self.assertEqual(seed['last_event_utc'],old['last_event_utc']);self.assertEqual(seed['event_count'],20)
            preserved,=folder.glob('live_previous_*');self.assertEqual(read(preserved/'state.json'),old)
            self.assertEqual((preserved/'events.jsonl').read_text(),'immutable\n')
            self.assertEqual(timer.assess('2026-10-21T13:00:00+00:00',seed,'running',datetime(2026,10,21,14,0,30,tzinfo=timezone.utc))['status'],'responsive')
            self.assertEqual(timer.assess('2026-10-21T13:00:00+00:00',seed,'running',datetime(2026,10,21,14,5,1,tzinfo=timezone.utc))['status'],'retry_required')

    def test_reviewed_failure_repair_requires_pinned_all_raw_and_never_adds_partial_scores(self):
        import campaign,audit
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign,'live_watch',return_value={'status':'failed'}),patch.object(audit,'inventory') as inv:
            p=Path(tmp);name='runs/failed';save(p/name/'job01/recovered/inventory.json',{})
            report=dict(status='failure_originals_verified_not_performance_samples',attempt=name,partial_success_samples_added=0,inventory_sha256=sha(p/name/'job01/recovered/inventory.json'))
            save(p/'proof.json',report);approval=dict(job_id=self.job['id'],attempt=name,audit_path='proof.json',audit_sha256=sha(p/'proof.json'));save(p/'repair_approvals.json',[approval])
            state=dict(verified_matches=450,jobs={self.job['id']:dict(attempts=[name])})
            campaign.apply_repairs(self.spec,state);campaign.apply_repairs(self.spec,state)
            self.assertEqual(state['verified_matches'],450);self.assertEqual(state['jobs'][self.job['id']]['resolved_failed_attempts'],[name]);self.assertTrue(state['jobs'][self.job['id']]['repair_retry_pending']);inv.assert_called_once()
            bad=dict(verified_matches=450,jobs={self.job['id']:dict(attempts=[name])});approval['audit_sha256']='0'*64;save(p/'repair_approvals.json',[approval])
            with self.assertRaises(AssertionError):campaign.apply_repairs(self.spec,bad)

    def test_failure_repair_cannot_acknowledge_live_or_accepted_attempt(self):
        import campaign
        with tempfile.TemporaryDirectory() as tmp,patch.object(campaign,'HERE',Path(tmp)),patch.object(campaign,'live_watch',return_value={'status':'watching'}):
            p=Path(tmp);name='runs/live';save(p/'repair_approvals.json',[dict(job_id=self.job['id'],attempt=name)])
            state=dict(jobs={self.job['id']:dict(attempts=[name])})
            with self.assertRaises(AssertionError):campaign.apply_repairs(self.spec,state)
            state['jobs'][self.job['id']]['accepted_attempt']=name
            with self.assertRaises(AssertionError):campaign.apply_repairs(self.spec,state)


if __name__=='__main__':
    manifest=read(HERE/'build_manifest.json')
    assert manifest['campaign_sha256']==sha(HERE/'campaign.json')
    for name,pin in manifest['sources_sha256'].items():assert sha(HERE/name)==pin,'rebuild required before testing: '+name
    for name,pin in manifest['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Performance))
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',tests=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_runs=0,api_posts=0,local_model_ray_runs=0))
