"""12戦実行・参照元・未解放境界のstdlib/AST/mock回帰。"""
import ast
import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from shared import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'runtime'))
import run_cpu,c0_reference,cpu_runtime,check_block

class CPU12(unittest.TestCase):
    def test_twelve_diagnostics_and_unchanged_performance_plan(self):
        s=read(HERE/'campaign.json');job=s['jobs'][0]
        self.assertEqual(sum(map(len,job['blocks'])),12)
        cards=[c for g in job['blocks'] for c in g]
        self.assertEqual(sum(c['opponent']=='BenchMark' for c in cards),6)
        self.assertEqual({c['seed'] for c in cards},{26110102})
        self.assertTrue(all(c['stage']=='resource_diag' for c in cards))
        plan=read(ROOT/'experiments/2026-10-20_reward-r1-budget-and-zips/batch12_proposal.json')
        self.assertEqual([c for j in s['jobs'][1:] for g in j['blocks'] for c in g], [c for p in plan['phases'] for j in p['jobs'] for g in j for c in g])
        self.assertEqual(len(s['jobs'][1:]),152)
        self.assertTrue(all(not j['execution_connected'] for j in s['jobs'][1:]))
    def test_performance_and_overlarge_jobs_rejected(self):
        s=read(HERE/'campaign.json')
        for j in s['jobs'][1:]:
            with self.assertRaises(ValueError):run_cpu.authorize(s,j)
        mutated=copy.deepcopy(s);mutated['jobs'][0]['blocks']*=2
        with self.assertRaises(ValueError):run_cpu.authorize(mutated,mutated['jobs'][0])
    def test_actual_reference_install_matches_thirteen_original_files(self):
        s=read(HERE/'campaign.json');inputs=ROOT/'experiments/2026-10-20_reward-r1-cpu-first/job01/recovered/files'
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'FinalL50';proof=c0_reference.install(inputs,target,s)
            self.assertEqual({p.name:sha(p) for p in target.iterdir()},s['cpu_binding']['c0_members'])
            self.assertFalse(proof['zip_created_in_output'])
            self.assertFalse(list(Path(tmp).rglob('*.zip')))
            bad=copy.deepcopy(s);bad['l50_zip_sha256']='0'*64
            with self.assertRaises(ValueError):c0_reference.install(inputs,Path(tmp)/'Bad',bad)
    def test_no_missing_reference_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):c0_reference.install(tmp,Path(tmp)/'out',read(HERE/'campaign.json'))
    def test_only_orchestration_helper_changes(self):
        old=read(ROOT/'experiments/2026-10-20_reward-r1-cpu-rest/campaign.json');s=read(HERE/'campaign.json')
        self.assertEqual([n for n in old['helpers_sha256'] if old['helpers_sha256'][n]!=s['helpers_sha256'][n]],['run_cpu.py'])
        self.assertEqual(set(s['helpers_sha256'])-set(old['helpers_sha256']),{'c0_reference.py'})
        self.assertEqual(s['cpu_binding'],old['cpu_binding'])
    def test_actual_four_cells_and_reference_in_bootstrap(self):
        s=read(HERE/'campaign.json');nb=read(ROOT/s['jobs'][0]['notebook'])
        values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body[:4]}
        self.assertEqual(values['SPEC'],s);self.assertEqual(values['JOB'],s['jobs'][0])
        self.assertEqual({n:hashlib.sha256(b.encode()).hexdigest() for n,b in values['HELPER_FILES'].items()},s['helpers_sha256'])
        self.assertIn("install('/kaggle/input',REPO/'FinalL50',SPEC)",nb['cells'][0]['source'])
        self.assertNotIn("OUT/'submission'",nb['cells'][0]['source'].split('STARTED=',1)[-1])
        self.assertIn('timeout=21900',nb['cells'][2]['source'])
        for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
    def test_four_groups_retained_and_full_reserve(self):
        s=read(HERE/'campaign.json');j=s['jobs'][0]
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run'
            with patch.object(run_cpu.sys,'platform','linux'),patch.object(run_cpu.sys,'version_info',(3,10)),patch.object(run_cpu,'materialize',return_value={}),patch.object(cpu_runtime,'run'),patch.object(check_block,'verify_block',side_effect=lambda d,g:dict(cards=g,status='passed')):
                run_cpu.run_job(out,Path(tmp),s,j,10**20)
            self.assertEqual(len(list(out.glob('block_*.json'))),4)
            self.assertEqual(len(read(out/'summary.json')['completed_blocks']),4)
    def test_native_guard_prevents_mac_match_execution(self):
        s=read(HERE/'campaign.json')
        with patch.object(run_cpu.sys,'platform','darwin'),patch.object(cpu_runtime,'run',side_effect=AssertionError('native forbidden')):
            with self.assertRaises(RuntimeError):run_cpu.run_job(Path('/unused'),Path('/unused'),s,s['jobs'][0],10**20)

if __name__=='__main__':
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(CPU12))
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',tests=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_runs=0,api_posts=0,local_model_ray_runs=0))
