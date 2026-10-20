"""本学習接続のstdlib/stub回帰。ML/Ray/native/モデル/pickleの読込みなし。"""
import ast
import base64
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile
from common import HERE, ROOT, read, save, sha
import audit
import build
import contract

sys.path.insert(0, str(build.SOURCE / 'helpers'))
import run_main
import native_main


class MainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(HERE / 'campaign.json')
        cls.nb = read(ROOT / cls.spec['notebook'])
        cls.encoded = ast.literal_eval(ast.parse(cls.nb['cells'][0]['source']).body[1].value)
        cls.temp = tempfile.TemporaryDirectory(prefix='r1_main_contract_')
        cls.root = Path(cls.temp.name) / 'output'
        cls.root.mkdir()
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(cls.encoded))) as archive:
            archive.extractall(cls.root)
        cls.prior = Path(read(audit.SMOKE / 'job01/recovery_report.json')['run_root'])
        for arm in ('R0', 'R1'):
            target = cls.root / 'smoke' / arm
            cfg = (target / 'config.json').read_bytes()
            shutil.copytree(cls.prior / 'smoke' / arm, target, dirs_exist_ok=True)
            (target / 'config.json').write_bytes(cfg)
        for name in ('environment.json', 'native_verification.json', 'smoke_result.json'):
            shutil.copyfile(cls.prior / name, cls.root / name)
        shutil.copyfile(build.SOURCE / 'repo/C0/model.pth', cls.root / 'repo/C0/model.pth')
        save(cls.root / 'campaign.json', cls.spec)
        save(cls.root / 'prior_input_check.json', dict(status='passed', fixture_only=True))
        cls.uuid = read(cls.root / 'environment.json')['gpu_uuid']
        certificates, native = {}, {}
        binding = read(cls.root / 'binding.json')
        for arm in ('R0', 'R1'):
            folder = cls.root / 'main' / arm
            save(folder / 'clock.json', dict(t0=10.0, deadline=10810.0, mode='main'))
            report = dict(status='finished', completed_matches=16, issued_matches=16, optimizer_updates=1300,
                          epoch=4, elapsed_seconds=10810.0, gpu_uuid=cls.uuid, normal_shutdown=True,
                          replay=dict(records=64, untrainable_records=0))
            save(folder / 'arm_report.json', report)
            save(folder / 'process_end.json', dict(normal_shutdown=True, elapsed_seconds=10811.0))
            save(folder / 'ready.json', read(cls.prior / 'smoke' / arm / 'ready.json'))
            save(folder / 'replay_drain.json', dict(status='passed', expected_records=64, records=64,
                                                   feed_serialized=True, untrainable_records=0))
            (folder / 'optimizer_steps.jsonl').write_text(''.join(json.dumps(dict(step=i, started=100+i))+'\n' for i in range(1, 1301)))
            issued = []
            for i in range(16):
                ep = copy.deepcopy(read(cls.prior / 'smoke' / arm / 'episodes' / f'{i%4:04d}' / 'episode.json'))
                info = ep['generation']
                info.update(index=i, seed=26120000+i, scenario_sha256='fixture-scenario-'+str(i))
                ep.update(generation=info, initial_state_sha256='fixture-physical-'+str(i), steps=1)
                epdir = folder / 'episodes' / f'{i:04d}'
                epdir.mkdir(parents=True)
                blob = b'fixture bytes; deliberately never deserialized'
                (epdir / '0000.bz2').write_bytes(blob)
                ep['blocks'] = [dict(file='0000.bz2', bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(), steps=1, audit_passed=True)]
                save(epdir / 'episode.json', ep)
                save(folder / 'initial_contexts' / f'{i:04d}.json', dict(seed=26120000+i, expected_seed=26120000+i))
                issued.append(info)
            (folder / 'issued.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in issued))
            (folder / 'rollout_requests.jsonl').write_text(''.join(json.dumps(dict(index=i, started=30+i))+'\n' for i in range(16)))
            (folder / 'weight_loads').mkdir()
            (folder / 'weight_loads/fixture.jsonl').write_text(json.dumps(dict(outer_optimizer=False))+'\n')
            checkpoints = folder / 'training/policies/checkpoints'
            checkpoints.mkdir(parents=True)
            chosen = None
            for epoch, updates, elapsed, eligible in [(3, 1200, 10790.0, True), (4, 1300, 10801.0, False)]:
                path = checkpoints / f'Learner-{epoch}.pth'
                path.write_bytes(('synthetic non-tensor candidate '+arm+str(epoch)).encode())
                record = dict(path=str(Path(cls.spec['runtime_root']) / path.relative_to(cls.root)),
                              sha256=sha(path), epoch=epoch, optimizer_updates=updates, elapsed_seconds=elapsed, eligible=eligible)
                save(path.with_suffix('.json'), record)
                if eligible:
                    chosen = record
            certificate = dict(status='passed', arm=arm, initial_weight_sha256=cls.spec['initial_weight_sha256'],
                model_config_sha256=binding['c0_members']['model_config.json'], agent_config_sha256=binding['c0_members']['agent_config.json'],
                selection='last_atomic_checkpoint_before_deadline', full_state_dict_checked=True, cpu_load=True,
                all_finite=True, changed_from_initial=True, normal_shutdown=True, bound_before_cpu_scores=True,
                elapsed_seconds=report['elapsed_seconds'], selected_elapsed_seconds=chosen['elapsed_seconds'],
                optimizer_updates=chosen['optimizer_updates'], epoch=chosen['epoch'], completed_matches=16,
                checkpoint='training/policies/checkpoints/Learner-3.pth', sha256=chosen['sha256'])
            save(folder / 'candidate_certificate.json', certificate)
            certificates[arm] = certificate
            native[arm] = dict(completed_matches=16, selected_optimizer_updates=1200, selected_epoch=3,
                               checkpoint_sha256=chosen['sha256'], strict_cpu_load=True, replay_witnesses_reexpanded=True)
        save(cls.root / 'candidate_pair.json', dict(status='passed', selection_uses_scores=False, arms=certificates))
        save(cls.root / 'main_verification.json', dict(status='passed', main_started=True, gpu_uuid=cls.uuid,
                                                     arms=native, matched_initial_scenarios=list(range(16))))
        save(cls.root / 'main_processes.json', dict(status='passed', order=['R0', 'R1'], gpu_uuid=cls.uuid, main_training_runs=2,
            fresh_initial_weights_only=True, selection_uses_scores=False, elapsed_seconds=21900.0))
        save(cls.root / 'summary.json', dict(status='passed_pending_api_recovery', main_started=True, elapsed_seconds=23300.0))
        cls.refresh()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def refresh(cls):
        entries = {str(p.relative_to(cls.root)): dict(bytes=p.stat().st_size, sha256=sha(p))
                   for p in cls.root.rglob('*') if p.is_file() and p.name not in ('completion.json', 'evidence_inventory.json')}
        save(cls.root / 'evidence_inventory.json', entries)
        save(cls.root / 'completion.json', dict(status=read(cls.root / 'summary.json')['status'],
                                              inventory_sha256=sha(cls.root / 'evidence_inventory.json')))

    def mutate(self, name, change):
        path = self.root / name
        original = path.read_bytes()
        try:
            value = read(path)
            change(value)
            save(path, value)
            self.refresh()
            with self.assertRaises(ValueError):
                audit.audit(self.root, self.spec)
        finally:
            path.write_bytes(original)
            self.refresh()

    def test_complete_synthetic_main_contract(self):
        result = audit.audit(self.root, self.spec)
        self.assertEqual(result['verified_matches'], 40)
        self.assertEqual(result['arms']['R0']['selected_optimizer_updates'], 1200)
        self.assertEqual(result['local_model_loads'], 0)

    def test_main_rejects_partial_replay(self):
        self.mutate('main/R0/arm_report.json', lambda x: x['replay'].update(records=60))

    def test_actual_main_report_waits_for_64_records_and_rejects_loss(self):
        tree = ast.parse((HERE/'pool_hooks.py').read_text())
        runtime = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'runtime_classes')
        cls = next(n for n in runtime.body if isinstance(n, ast.ClassDef))
        report = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'report')
        from contextlib import nullcontext
        for counts, succeeds in [([60, 64], True), ([60]*30, False), ([65], False)]:
            ticks = iter(range(100))
            rows = iter(counts)
            last = [counts[-1]]
            saved = []
            def remote():
                last[0] = next(rows, last[0])
                return dict(records=last[0], untrainable_records=0)
            namespace = dict(raise_if_failed=lambda *a:None, ray=SimpleNamespace(get=lambda x, **k:x),
                time=SimpleNamespace(monotonic=lambda:next(ticks), sleep=lambda x:None),
                arm_dir=lambda:Path('/stub'), save=lambda p, v:saved.append(v))
            exec(compile(ast.Module(body=[report], type_ignores=[]), 'actual report', 'exec'), namespace)
            learner = SimpleNamespace(pool_mutex=nullcontext(), pool=dict(mode='main'), num_returned_episodes=16,
                num_episodes=16, model_epoch=3, trainer=SimpleNamespace(steps=1000, pool_clock=dict(deadline=10800),
                    pool_finished=SimpleNamespace(wait=lambda x:True), replay_buffer=SimpleNamespace(pool_report=SimpleNamespace(remote=remote))))
            if succeeds:
                self.assertEqual(namespace['report'](learner)['replay']['records'], 64)
                self.assertEqual(saved[0]['expected_records'], 64)
            else:
                with self.assertRaises(RuntimeError): namespace['report'](learner)

    def test_actual_release_retains_owners_after_original_worker_shutdown(self):
        import gc
        import weakref
        tree = ast.parse((HERE/'pool_hooks.py').read_text())
        runtime = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'runtime_classes')
        cls = next(n for n in runtime.body if isinstance(n, ast.ClassDef))
        release = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'release')
        old = ast.parse((build.SOURCE/'repo/handyrl/train.py').read_text())
        base = next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == 'Learner')
        shutdown = next(n for n in base.body if isinstance(n, ast.FunctionDef) and n.name == 'notifyWorkerShutdown')
        class Owner:
            @property
            def run(self): return SimpleNamespace(remote=lambda:None)
        for fixed in (False, True):
            code = copy.deepcopy(release)
            if not fixed:
                code.body = [n for n in code.body if not (isinstance(n, ast.Assign) and any(
                    isinstance(t, ast.Attribute) and t.attr == 'pool_worker_keepalive' for t in n.targets))]
            namespace = dict(time=SimpleNamespace(monotonic=lambda:100., time=lambda:100.),
                random=SimpleNamespace(seed=lambda *a:None), np=SimpleNamespace(random=SimpleNamespace(seed=lambda *a:None)),
                torch=SimpleNamespace(manual_seed=lambda *a:None), arm_dir=lambda:Path('/stub'),
                save=lambda *a:None, stamp=lambda:'fixture')
            exec(compile(ast.Module(body=[code, shutdown], type_ignores=[]),'actual owner lifetime','exec'), namespace)
            learner = SimpleNamespace(workers={i:Owner() for i in (1,2)}, pool=dict(seed=42,mode='smoke'),
                trainer=SimpleNamespace(pool_release=SimpleNamespace(set=lambda:None)),
                count_active_worker=lambda:0, shutdown_flag=False)
            refs = [weakref.ref(owner) for owner in learner.workers.values()]
            namespace['release'](learner,1800)
            for i in (1,2): namespace['notifyWorkerShutdown'](learner,i)
            gc.collect()
            self.assertEqual(learner.workers,{})
            self.assertEqual([ref() is not None for ref in refs],[fixed,fixed])
            if fixed:
                self.assertEqual(len(learner.pool_worker_keepalive),2)
            del learner
            gc.collect()
            self.assertTrue(all(ref() is None for ref in refs))

    def test_main_rejects_short_clock(self):
        self.mutate('main/R0/clock.json', lambda x: x.update(deadline=10809.0))

    def test_main_rejects_incomplete_or_unchanged_training(self):
        for key, value in [('completed_matches', 15), ('optimizer_updates', 999), ('epoch', 2), ('elapsed_seconds', 10799.9)]:
            self.mutate('main/R0/arm_report.json', lambda x, k=key, v=value: x.update({k: v}))

    def test_main_rejects_gpu_mismatch(self):
        self.mutate('main/R1/arm_report.json', lambda x: x.update(gpu_uuid='another GPU'))

    def test_candidate_pair_cannot_use_scores(self):
        self.mutate('candidate_pair.json', lambda x: x.update(selection_uses_scores=True))

    def test_candidate_metadata_must_bind_c0(self):
        self.mutate('main/R0/candidate_certificate.json', lambda x: x.update(initial_weight_sha256='0'*64))

    def test_native_cpu_load_cannot_be_missing(self):
        self.mutate('main_verification.json', lambda x: x['arms']['R1'].update(strict_cpu_load=False))

    def test_late_checkpoint_cannot_replace_predeadline_candidate(self):
        self.mutate('candidate_pair.json', lambda x: x['arms']['R0'].update(sha256='late-checkpoint'))

    def test_missing_rollout_is_rejected_even_with_new_inventory(self):
        file = self.root / 'main/R0/episodes/0000/0000.bz2'
        data = file.read_bytes()
        try:
            file.unlink(); self.refresh()
            with self.assertRaises(ValueError): audit.audit(self.root, self.spec)
        finally:
            file.write_bytes(data); self.refresh()

    def test_missing_checkpoint_requires_prune_receipt(self):
        file = self.root / 'main/R0/training/policies/checkpoints/Learner-4.pth'
        data = file.read_bytes()
        try:
            file.unlink(); self.refresh()
            with self.assertRaises(ValueError): audit.audit(self.root, self.spec)
        finally:
            file.write_bytes(data); self.refresh()

    def test_budget_and_refresh_boundaries(self):
        baseline = dict(quotaRefreshTime='same', gpuQuota=dict(timeUsed=dict(seconds=1000)))
        current = dict(quotaRefreshTime='same', gpuQuota=dict(timeUsed=dict(seconds=3487, nanos=720000000), timeReserved={}, totalTimeAllowed=dict(seconds=108000)))
        self.assertEqual(contract.budget(baseline, current)['execution_budget_seconds'], 26312)
        for key, value in [('timeReserved', dict(seconds=1)), ('timeUsed', dict(seconds=6000))]:
            bad = copy.deepcopy(current); bad['gpuQuota'][key] = value
            with self.assertRaises(ValueError): contract.budget(baseline, bad)
        with self.assertRaises(ValueError): contract.budget(baseline, dict(current, quotaRefreshTime='new'))

    def test_clock_roundoff_only_and_selection_minima(self):
        clock = dict(t0=100.01, deadline=100.01+10800)
        contract.duration(clock, 10800)
        with self.assertRaises(ValueError): contract.duration(dict(t0=100., deadline=10900.001), 10800)
        rows = [dict(eligible=True, elapsed_seconds=10790., optimizer_updates=1000, epoch=3),
                dict(eligible=False, elapsed_seconds=10801., optimizer_updates=999999, epoch=9)]
        self.assertEqual(contract.select(rows, clock)['epoch'], 3)
        rows[0]['optimizer_updates'] = 999
        with self.assertRaises(ValueError): contract.select(rows, clock)

    def test_final_quota_checks_startup_shutdown_and_refresh(self):
        baseline = dict(quotaRefreshTime='same', gpuQuota=dict(timeUsed=dict(seconds=1000)))
        final = dict(quotaRefreshTime='same', gpuQuota=dict(timeUsed=dict(seconds=29800), timeReserved={}))
        self.assertEqual(contract.verify_final_budget(baseline, final, 'same'), 28800)
        for key, value in [('timeUsed', dict(seconds=29801)), ('timeReserved', dict(seconds=1))]:
            bad = copy.deepcopy(final); bad['gpuQuota'][key] = value
            with self.assertRaises(ValueError): contract.verify_final_budget(baseline, bad, 'same')
        with self.assertRaises(ValueError): contract.verify_final_budget(baseline, dict(final, quotaRefreshTime='new'), 'same')

    def test_unresponsive_old_job_cannot_double_spend_three_hour_pair_budget(self):
        contract.require_prior_jobs_terminal({'old':dict(status='cancelAcknowledged')})
        for status in ('queued', 'running'):
            with self.assertRaises(ValueError): contract.require_prior_jobs_terminal({'old':dict(status=status)})

    def test_frozen_pair_diff_and_no_smoke_weights_for_main(self):
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(self.encoded))) as archive:
            configs = [json.loads(archive.read('main/'+a+'/config.json')) for a in ('R0', 'R1')]
            for cfg, alpha in zip(configs, (1, 0)):
                self.assertEqual(cfg['pool']['seed'], 26120000)
                self.assertEqual(cfg['pool']['seconds'], 10800)
                self.assertEqual(cfg['pool']['arm'], 'B')
                self.assertFalse(cfg['train_args']['Learner']['r1_capture_smoke'])
                self.assertEqual(cfg['train_args']['Learner'].pop('actor_return_weight'), alpha)
                cfg.pop('save_dir')
            self.assertEqual(*configs)
            self.assertNotIn('repo/C0/model.pth', archive.namelist())
            for name in ('gpu_verify.py', 'model_recipe.py', 'run_smoke.py'):
                self.assertEqual(archive.read(name), (audit.SMOKE/name).read_bytes())

    def cells(self, bad_prior=False, insufficient=False):
        with tempfile.TemporaryDirectory(prefix='r1_main_cells_') as temp:
            spec = dict(self.spec, runtime_root=str(Path(temp)/'output'))
            if insufficient: spec['execution_budget_seconds'] = contract.PAIR_MINIMUM+contract.CLOSE_SECONDS
            commands = []
            def run(command, logfile, **kwargs):
                commands.append(command)
                logfile.write_text('stub only; no native execution\n')
                if any(str(x).endswith('environment_check.py') for x in command): save(Path(spec['runtime_root'])/'environment.json', dict(status='passed'))
                if any(str(x).endswith('run_smoke.py') for x in command): save(Path(spec['runtime_root'])/'smoke_result.json', dict(status='passed'))
                if any(str(x).endswith('native_smoke.py') for x in command): save(Path(spec['runtime_root'])/'native_verification.json', dict(status='passed'))
                if any(str(x).endswith('native_main.py') for x in command):
                    for name in ('main_verification.json', 'candidate_pair.json'): save(Path(spec['runtime_root'])/name, dict(status='passed'))
            def find(*args):
                return [build.SOURCE/'inventory.json'] if args[-1]=='inventory.json' else ([] if bad_prior else [self.prior/'evidence_inventory.json'])
            modules = dict(artifacts=SimpleNamespace(find_inputs=find), distribution=SimpleNamespace(select_distribution=lambda *a:Path(temp)),
                           runtime=SimpleNamespace(run=run))
            namespace = dict(SPEC=spec, ARCHIVE=self.encoded)
            tree = ast.parse(self.nb['cells'][0]['source'])
            with patch.dict(sys.modules, modules), patch.object(sys, 'path', list(sys.path)), patch('subprocess.check_output', return_value='Tesla T4, GPU-fixture\n'):
                try:
                    exec(compile(ast.Module(body=tree.body[2:], type_ignores=[]), 'first actual cell', 'exec'), namespace)
                    for cell in self.nb['cells'][1:]: exec(compile(cell['source'], 'actual dependent cell', 'exec'), namespace)
                except AssertionError:
                    if not (bad_prior or insufficient): raise
                else:
                    self.assertFalse(bad_prior or insufficient)
                    self.assertEqual(namespace['state']['status'], 'passed_pending_api_recovery')
                if bad_prior or insufficient:
                    self.assertFalse(any(any(str(x).endswith('run_main.py') for x in c) for c in commands))
                    self.assertFalse(namespace['state']['main_started'])
                return len(commands)

    def test_all_four_actual_cells_with_native_boundaries_stubbed(self):
        self.assertEqual(self.cells(), 6)

    def test_first_cell_bootstrap_in_isolated_python_reproduces_original_failure(self):
        # -Iで親テストのHERE/sys.modulesを持ち込まない。実prior_inputを読む。
        driver = r'''
import ast,json,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
payload=json.load(sys.stdin)
with tempfile.TemporaryDirectory(prefix='r1_bootstrap_isolated_') as temp:
    spec=dict(payload['spec'],runtime_root=str(Path(temp)/'output'))
    def find(*args):
        return [Path(payload['source'])/'inventory.json'] if args[-1]=='inventory.json' else [Path(payload['prior'])/'evidence_inventory.json']
    sys.modules.update(artifacts=SimpleNamespace(find_inputs=find),
        distribution=SimpleNamespace(select_distribution=lambda *a:Path(temp)),
        runtime=SimpleNamespace(run=lambda *a,**kw:None))
    import subprocess
    subprocess.check_output=lambda *a,**kw:'Tesla T4, GPU-fixture\n'
    namespace=dict(SPEC=spec,ARCHIVE=payload['archive'])
    tree=ast.parse(payload['cell'])
    try:
        exec(compile(ast.Module(body=tree.body[2:],type_ignores=[]),'isolated actual first cell','exec'),namespace)
    except ModuleNotFoundError as exc:
        assert payload['expect_failure'] and exc.name=='prior_input'
        assert namespace['state']['main_started'] is False
    else:
        assert not payload['expect_failure']
        assert Path(sys.modules['prior_input'].__file__)==Path(spec['runtime_root'])/'prior_input.py'
        receipt=json.loads((Path(spec['runtime_root'])/'prior_input_check.json').read_text())
        assert receipt['status']=='passed' and receipt['files_checked']>400
        assert namespace['state']['status']=='inputs_checked'
    assert 'torch' not in sys.modules and 'ray' not in sys.modules
'''
        for original_failure in (True, False):
            cell = self.nb['cells'][0]['source']
            if original_failure:
                marker = '    sys.path.insert(0,str(OUT))\n'
                self.assertEqual(cell.count(marker), 1)
                cell = cell.replace(marker, '')
            payload = dict(spec=self.spec, archive=self.encoded, source=str(build.SOURCE),
                           prior=str(self.prior), cell=cell, expect_failure=original_failure)
            result = subprocess.run([sys.executable, '-I', '-B', '-c', driver], input=json.dumps(payload),
                                    text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_wrong_prior_input_stops_before_any_training(self):
        self.assertEqual(self.cells(bad_prior=True), 0)

    def test_too_little_time_stops_before_fresh_smoke_and_main(self):
        self.assertEqual(self.cells(insufficient=True), 2)

    def test_fresh_smoke_cap_preserves_full_main_and_verification_reserve(self):
        for available, expected in ((2000,1800),(1500,1500)):
            with tempfile.TemporaryDirectory() as temp:
                out=Path(temp); calls=[]
                def run(command,logfile,**kwargs):
                    calls.append(kwargs)
                    if any(str(c).endswith('native_smoke.py') for c in command):
                        save(out/'native_verification.json',dict(status='passed'))
                namespace=dict(state=dict(status='environment_checked'),
                    DEADLINE=100+contract.PAIR_MINIMUM+available, time=SimpleNamespace(monotonic=lambda:100),
                    OUT=out, REPO=out, PY='stub', env={}, run=run, snapshot=lambda:None, json=json)
                exec(compile(build.THIRD,'actual bounded smoke cell','exec'),namespace)
                self.assertEqual(namespace['state']['status'],'fresh_smoke_verified')
                self.assertEqual(namespace['state']['fresh_smoke_budget_seconds'],expected)
                self.assertEqual(calls[0]['timeout'],expected)
                self.assertEqual(calls[0]['deadline'],100+expected)
                self.assertGreaterEqual(namespace['DEADLINE']-calls[0]['deadline'],contract.PAIR_MINIMUM)
                self.assertEqual(calls[1]['deadline'],calls[0]['deadline'])
                self.assertEqual(calls[1]['timeout'],600)

    def test_main_runtime_is_guarded_locally(self):
        if sys.platform != 'linux':
            with self.assertRaises(RuntimeError): native_main.verify(self.root)
            with self.assertRaises(RuntimeError): run_main.run_pair(self.root)
        self.assertNotIn('torch', sys.modules)
        self.assertNotIn('ray', sys.modules)

    def test_monitor_recovers_terminal_and_closes_all_sidecars(self):
        monitor = build.module('main_monitor_fixture', HERE/'watch.py')
        class Child:
            def __init__(self, pid): self.pid=pid; self.returncode=None
            def poll(self): return self.returncode
            def terminate(self): self.returncode=-15
            def kill(self): self.returncode=-9
            def wait(self, **kwargs): return self.returncode
        children=[]
        def popen(*args, **kwargs):
            child=Child(10000+len(children)); children.append(child); return child
        for unresponsive in (False, True):
            children.clear()
            with tempfile.TemporaryDirectory() as temp:
                folder=Path(temp)
                save(folder/'job01/execution.json', dict(slug='fixture-only'))
                if unresponsive: save(folder/'response_watch/retry_request.json', dict(status='retry_required'))
                sequence=iter(['running','complete'] if unresponsive else ['complete'])
                fake_api=SimpleNamespace(API='https://fixture.invalid', token=lambda:'placeholder',
                                         get=lambda *args:dict(status=next(sequence)))
                with patch.dict(sys.modules, fetch_kernel=fake_api), patch.object(monitor,'HERE',folder),\
                     patch.object(monitor.subprocess,'Popen',side_effect=popen),\
                     patch.object(monitor.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as recover,\
                     patch.object(monitor.time,'sleep',return_value=None), patch.object(sys,'path',list(sys.path)):
                    self.assertEqual(monitor.main(),0)
                final=read(folder/'watch_state.json')
                self.assertEqual(final['status'],'complete')
                self.assertFalse(final['active_session'])
                self.assertTrue(all(c.returncode is not None for c in children))
                self.assertEqual(recover.call_count,1)
                self.assertEqual(recover.call_args.args[0][-1],'recover')
                if unresponsive: self.assertTrue(final['retry_required'])

    def test_run_pair_waits_for_both_full_arms(self):
        with patch.object(sys, 'platform', 'linux'), patch.object(run_main.time, 'monotonic', return_value=100), patch.dict('os.environ', POOL_NOTEBOOK_DEADLINE='30000'):
            with patch.object(run_main, 'run') as call:
                run_main.run_pair(self.root)
                self.assertEqual(call.call_count, 2)
                for invoked in call.call_args_list:
                    self.assertEqual(invoked.kwargs['timeout'], 11220)
                    self.assertNotIn('POOL_R1_CAPTURE_BATCH_PATH', invoked.kwargs['env'])
            with patch.dict('os.environ', POOL_NOTEBOOK_DEADLINE='20000'), patch.object(run_main, 'run') as call:
                with self.assertRaises(TimeoutError): run_main.run_pair(self.root)
                call.assert_not_called()
        # 実runnerの出力はfixture内だけ。元の合成時計へ戻す。
        save(self.root/'main_processes.json', dict(status='passed', order=['R0','R1'], gpu_uuid=self.uuid, main_training_runs=2,
            fresh_initial_weights_only=True, selection_uses_scores=False, elapsed_seconds=21900.0))
        self.refresh()


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(MainTests))
    if not result.wasSuccessful(): sys.exit(1)
    save(HERE/'verification.json', dict(status='passed', test_cases=result.testsRun, build_manifest_sha256=sha(HERE/'build_manifest.json'),
        native_model_loads=0, local_ray_starts=0, new_gpu_runs=0, api_posts=0, fixture_scope='synthetic main ledgers plus copied verified smoke witnesses; no native main evidence'))
