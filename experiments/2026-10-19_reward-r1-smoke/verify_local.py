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


class ConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(HERE/'campaign.json')
        cls.notebook = read(ROOT/cls.spec['notebook'])
        tree = ast.parse(cls.notebook['cells'][0]['source'])
        cls.archive = ast.literal_eval(tree.body[1].value)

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


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ConnectionTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',test_cases=result.testsRun,
        build_manifest_sha256=sha(HERE/'build_manifest.json'),native_model_loads=0,local_ray_starts=0,
        gpu_tensor_checks='not_run',api_posts=0))
