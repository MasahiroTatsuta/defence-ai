"""接続/4セル/失敗原本保持のstdlib検査。ML/native/モデルロードなし。"""
import ast
import base64
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import urllib.error
import zipfile
from common import HERE, ROOT, read, save, sha
import audit
import build
import launch
from recover import codes
from model_recipe import constructor_config


class ConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(HERE/'campaign.json')
        cls.notebook = read(ROOT/cls.spec['notebook'])
        tree = ast.parse(cls.notebook['cells'][0]['source'])
        cls.archive = ast.literal_eval(tree.body[1].value)

    def report_function(self, source, counts, entered):
        tree=ast.parse(source)
        runtime=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='runtime_classes')
        cls=next(n for n in runtime.body if isinstance(n,ast.ClassDef))
        node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='report')
        class Lock:
            def __enter__(self):entered.append(True)
            def __exit__(self,*args):pass
        class Clock:
            value=0
            def monotonic(self):self.value+=1;return self.value
            def sleep(self,seconds):self.value+=seconds
        clock=Clock();rows=iter(counts);last=[counts[-1]]
        def remote():
            last[0]=next(rows,last[0]);return dict(records=last[0],untrainable_records=0)
        namespace=dict(raise_if_failed=lambda *args:None,ray=SimpleNamespace(get=lambda v,**kw:v),
            time=clock,save=lambda *args:None,arm_dir=lambda:Path('/stub'))
        exec(compile(ast.Module(body=[node],type_ignores=[]),'actual report method','exec'),namespace)
        learner=SimpleNamespace(pool_mutex=Lock(),pool=dict(mode='smoke'),num_returned_episodes=4,num_episodes=4,
            model_epoch=1,trainer=SimpleNamespace(steps=32,pool_finished=SimpleNamespace(wait=lambda seconds:True),
                pool_clock=dict(deadline=1800),replay_buffer=SimpleNamespace(pool_report=SimpleNamespace(remote=remote))))
        return namespace['report'],learner

    def test_old_12_record_report_reproduced_and_drain_requires_16(self):
        old=(build.SOURCE/'helpers/pool_hooks.py').read_text()
        entered=[];fn,learner=self.report_function(old,[12,16],entered)
        self.assertEqual(fn(learner)['replay']['records'],12)
        self.assertEqual(entered,[])
        entered=[];fn,learner=self.report_function((HERE/'pool_hooks.py').read_text(),[12,16],entered)
        self.assertEqual(fn(learner)['replay']['records'],16)
        self.assertEqual(entered,[True])

    def test_missing_or_excess_replay_is_never_accepted(self):
        for count in (12,17):
            fn,learner=self.report_function((HERE/'pool_hooks.py').read_text(),[count],[])
            with self.assertRaises(RuntimeError):fn(learner)

    def test_shutdown_patch_changes_only_report_and_payload_is_bound(self):
        original=ast.parse((build.SOURCE/'helpers/pool_hooks.py').read_text())
        changed=ast.parse((HERE/'pool_hooks.py').read_text())
        def find(tree):
            runtime=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='runtime_classes')
            return next(n for n in runtime.body if isinstance(n,ast.ClassDef))
        old_cls,new_cls=find(original),find(changed)
        old_report=next(n for n in old_cls.body if isinstance(n,ast.FunctionDef) and n.name=='report')
        new_cls.body=[old_report if isinstance(n,ast.FunctionDef) and n.name=='report' else n for n in new_cls.body]
        self.assertEqual(ast.dump(original),ast.dump(changed))
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(self.archive))) as z:
            self.assertEqual(z.read('helpers/pool_hooks.py'),(HERE/'pool_hooks.py').read_bytes())

    def test_four_cells_python310(self):
        self.assertEqual(len(codes(self.notebook)),4)
        for cell in self.notebook['cells']:
            ast.parse(cell['source'],feature_version=(3,10))

    def test_payload_full_source_hashes_and_input_weight_omitted(self):
        import hashlib
        raw = base64.b64decode(self.archive)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),self.spec['archive_sha256'])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertNotIn('repo/C0/model.pth',z.namelist())
            manifest = json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['output_sha256'],self.spec['prepared_files_sha256'])
            for name, digest in manifest['output_sha256'].items():
                if name != 'repo/C0/model.pth':
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),digest)
            self.assertIn('module/r8_contest_sample/__init__.py',z.namelist())
            self.assertEqual(z.read('run_smoke.py'),(HERE/'run_smoke.py').read_bytes())

    def test_configs_factor_only_and_same_fixed_opponents(self):
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(self.archive))) as z:
            normalized = []
            for arm, alpha in [('R0',1),('R1',0)]:
                cfg = json.loads(z.read('smoke/'+arm+'/config.json'))
                self.assertEqual(cfg['pool']['arm'],'B')
                self.assertEqual(cfg['pool']['seed'],26111000)
                self.assertEqual(cfg['train_args']['Learner']['r1_replay_seed'],26115001)
                self.assertEqual(cfg['train_args']['Learner'].pop('actor_return_weight'),alpha)
                cfg.pop('save_dir')
                normalized.append(cfg)
            self.assertEqual(*normalized)

    def cells(self, folder, fail_weight=False, gpu_name='Tesla T4'):
        spec = dict(self.spec,runtime_root=str(folder/'output'))
        if fail_weight:
            spec['initial_weight_sha256'] = '0'*64
        commands = []
        def run(command, logfile, **kwargs):
            commands.append((command,kwargs))
            logfile.write_text('stub execution; no native code\n')
            if 'environment_check.py' in str(command[2] if len(command)>2 else ''):
                save(folder/'output/environment.json',dict(status='passed'))
            if any(str(x).endswith('run_smoke.py') for x in command):
                save(folder/'output/smoke_result.json',dict(status='passed'))
            if any(str(x).endswith('native_verify.py') for x in command):
                save(folder/'output/native_verification.json',dict(status='passed'))
        modules = dict(artifacts=SimpleNamespace(find_inputs=lambda *args:[build.SOURCE/'inventory.json']),
            distribution=SimpleNamespace(select_distribution=lambda *args:folder/'dist'),
            runtime=SimpleNamespace(run=run))
        namespace = dict(SPEC=spec,ARCHIVE=self.archive)
        tree = ast.parse(self.notebook['cells'][0]['source'])
        first = ast.Module(body=tree.body[2:],type_ignores=[])
        with patch.dict(sys.modules,modules),patch.object(sys,'path',list(sys.path)),patch(
                'subprocess.check_output',return_value=gpu_name+', GPU-test-uuid\n'):
            exec(compile(first,'actual first cell','exec'),namespace)
            for cell in self.notebook['cells'][1:]:
                exec(compile(cell['source'],'actual dependent cell','exec'),namespace)
        return namespace,commands

    def test_all_four_actual_cells_with_stubbed_external_boundaries(self):
        with tempfile.TemporaryDirectory(prefix='r1_smoke_cells_') as d:
            namespace, commands = self.cells(Path(d))
            self.assertEqual(namespace['state']['status'],'passed_pending_api_recovery')
            self.assertFalse(namespace['state']['main_started'])
            self.assertEqual(len(commands),4)
            self.assertEqual(commands[-1][1]['env']['CUDA_VISIBLE_DEVICES'],'')
            self.assertIn('/module',commands[1][1]['env']['PYTHONPATH'])
            output = Path(d)/'output'
            audit.inventory(output,'evidence_inventory.json',{'evidence_inventory.json','completion.json'})

    def test_wrong_input_weight_stops_before_native_and_keeps_evidence(self):
        with tempfile.TemporaryDirectory(prefix='r1_smoke_bad_input_') as d:
            with self.assertRaises(AssertionError):
                self.cells(Path(d),fail_weight=True)
            output = Path(d)/'output'
            self.assertEqual(read(output/'summary.json')['status'],'failed')
            self.assertTrue((output/'evidence_inventory.json').is_file())
            self.assertFalse((output/'setup.log').exists())

    def test_non_t4_is_not_accepted(self):
        with tempfile.TemporaryDirectory(prefix='r1_smoke_bad_gpu_') as d:
            with self.assertRaises(AssertionError):
                self.cells(Path(d),gpu_name='A100')
            self.assertEqual(read(Path(d)/'output/summary.json')['status'],'failed')

    def test_inventory_corruption_missing_extra_rejected(self):
        for mode in ('changed','missing','extra'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root/'one').write_text('raw witness')
                save(root/'evidence_inventory.json',dict(one=dict(bytes=(root/'one').stat().st_size,sha256=sha(root/'one'))))
                audit.inventory(root,'evidence_inventory.json',{'evidence_inventory.json'})
                if mode=='changed':(root/'one').write_text('changed')
                elif mode=='missing':(root/'one').unlink()
                else:(root/'extra').write_text('extra')
                with self.assertRaises(ValueError):
                    audit.inventory(root,'evidence_inventory.json',{'evidence_inventory.json'})

    def test_launch_unknown_acceptance_keeps_lock_and_does_not_resend(self):
        with tempfile.TemporaryDirectory(prefix='r1_smoke_post_once_') as d:
            root = Path(d)
            dest = root/'job01'
            dest.mkdir()
            spec = dict(self.spec,notebook='notebook.ipynb')
            save(root/'notebook.ipynb',self.notebook)
            save(root/'campaign.json',spec)
            save(dest/'execution.json',dict(slug='defence-ai-test',campaign_sha256=sha(root/'campaign.json'),notebook_sha256=sha(root/'notebook.ipynb')))
            with patch.object(launch,'HERE',root),patch.object(launch,'ROOT',root),patch.object(launch,'pins',return_value=spec),patch.object(
                launch,'verified_tls'),patch.object(launch,'token',return_value='test-credential-placeholder'),patch.object(
                launch.subprocess,'run'),patch.object(launch.urllib.request,'urlopen',side_effect=urllib.error.URLError('connection lost')) as post:
                with self.assertRaises(urllib.error.URLError):launch.push()
                self.assertTrue((dest/'post_once.lock').exists())
                self.assertEqual(read(dest/'post.json')['status'],'acceptance_unknown')
                with self.assertRaises(FileExistsError):launch.push()
                self.assertEqual(post.call_count,1)
            self.assertNotIn('test-credential-placeholder',(dest/'request.json').read_text())

    def test_owned_ray_watchdog_module_path_and_no_main(self):
        source = (HERE/'run_smoke.py').read_text()
        self.assertIn("from arm_runner import run as run_arm",source)
        self.assertIn("root / 'module'",source)
        self.assertIn("POOL_NOTEBOOK_DEADLINE",source)
        self.assertNotIn("'main'",source)
        self.assertIn("main_training_started=False",source)

    def test_gpu_code_not_imported_locally(self):
        self.assertNotIn('torch',sys.modules)
        self.assertNotIn('ray',sys.modules)
        self.assertNotIn('numpy',sys.modules)

    def test_actual_nn_constructor_reproduces_and_fixes_duplicate_output_layers(self):
        source = build.SOURCE/'repo/C0/R8ContestTorchNNSampleForHandyRL.py'
        tree = ast.parse(source.read_text())
        cls = next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='R8ContestTorchNNSampleForHandyRL')
        init = next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
        index = next(i for i,n in enumerate(init.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='self.critic_heads')
        actual_heads = ast.Module(body=init.body[index:],type_ignores=[])
        pristine = read(build.SOURCE/'repo/C0/model_config.json')
        pristine_before = copy.deepcopy(pristine)
        runtime = dict(custom_classes={'marker':'runtime'},auxiliary_task_truth_space={'marker':1})
        class Space(dict):
            @property
            def spaces(self):return self
        action = (Space({k:SimpleNamespace(n=7) for k in pristine['actor']}),)
        distribution = SimpleNamespace(get_param_dim=lambda space:7)
        distribution.getActionDistributionClass = lambda space:distribution
        def construct(config):
            obj = SimpleNamespace(model_config=copy.deepcopy(config),merged_dim=128,embed_dim=128,
                                  entity_embeds={'parent':True,'enemy':True},action_dist_class=distribution)
            layer = lambda cfg:SimpleNamespace(config=copy.deepcopy(cfg))
            namespace = dict(self=obj,ac_space=action,GenericLayers=layer,SetTransformerWithQuery=layer,TransformerDecoder=layer)
            exec(compile(actual_heads,'actual NN constructor head AST','exec'),namespace)
            return obj.model_config
        captured = construct(dict(pristine,**runtime))
        duplicate = construct(captured)
        repaired = construct(constructor_config(pristine,captured))
        for group in ('critic','actor'):
            for name in pristine[group]:
                n = len(pristine[group][name]['layers'])
                self.assertEqual(len(captured[group][name]['layers']),n+1)
                self.assertEqual(len(duplicate[group][name]['layers']),n+2)
                self.assertEqual(len(repaired[group][name]['layers']),n+1)
        self.assertEqual(pristine,pristine_before)
        self.assertEqual(repaired['custom_classes'],runtime['custom_classes'])

    def test_pristine_config_is_training_spec_and_failed_raw_is_preserved(self):
        pristine = read(build.SOURCE/'repo/C0/model_config.json')
        self.assertEqual(pristine,read(build.SOURCE/'training_spec.json')['model_config'])
        old = HERE.parent/'2026-10-19_reward-r1-smoke'
        failure = read(old/'failure_analysis.json')
        self.assertEqual(sha(old/'job01/recovered/inventory.json'),failure['archive_inventory_sha256'])
        log = next((old/'job01/recovered/files').glob('*/smoke/R0/fixed_batch_check.log')).read_text()
        self.assertIn('critic_return_head.Linear4.weight',log)
        self.assertIn('actor_target_head.Linear2.weight',log)
        self.assertEqual(self.spec['prepared_files_sha256']['repo/handyrl/train.py'],
                         read(old/'campaign.json')['prepared_files_sha256']['repo/handyrl/train.py'])

    def test_incomplete_constructor_metadata_rejected(self):
        pristine = read(build.SOURCE/'repo/C0/model_config.json')
        with self.assertRaises(ValueError):constructor_config(pristine,{})
        with self.assertRaises(ValueError):constructor_config({},dict(custom_classes={},auxiliary_task_truth_space={}))


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ConnectionTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',test_cases=result.testsRun,
        build_manifest_sha256=sha(HERE/'build_manifest.json'),native_model_loads=0,local_ray_starts=0,
        gpu_tensor_checks='not_run',api_posts=0))
