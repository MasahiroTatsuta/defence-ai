"""残21戦接続の回帰。stdlib/AST/mockのみ。"""
import ast
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from shared import HERE,ROOT,read,sha,save
sys.path.insert(0,str(HERE/'runtime'))
import run_cpu
import cpu_runtime
import check_block
import audit
import build

class Remaining(unittest.TestCase):
    def test_original_cards_binding_and_limits(self):
        old=read(build.ORIGINAL/'campaign.json');new=read(HERE/'campaign.json')
        self.assertEqual(new['cpu_binding'],old['cpu_binding'])
        for a,b in zip(old['jobs'],new['jobs']):
            for k in ('blocks','requires','phase','output_lease_bytes'):self.assertEqual(a[k],b[k])
        self.assertEqual(sum(sum(map(len,j['blocks'])) for j in new['jobs'][1:5]),21)
        self.assertEqual(new['action_seconds'],3.)
    def test_bootstrap_helpers_gate_and_full_timeout(self):
        s=read(HERE/'campaign.json')
        for j in s['jobs'][1:5]:
            n=read(ROOT/j['notebook']);self.assertEqual(len(n['cells']),4)
            t=ast.parse(n['cells'][0]['source'],feature_version=(3,10))
            assignments={x.targets[0].id:ast.literal_eval(x.value) for x in t.body[:4]}
            self.assertEqual(assignments['SPEC'],s);self.assertEqual(assignments['JOB'],j)
            self.assertEqual(assignments['RECOVERY_GATES'],{'cpu_smoke_001':s['first_recovery_gate']})
            self.assertEqual({n:hashlib.sha256(v.encode()).hexdigest() for n,v in assignments['HELPER_FILES'].items()},s['helpers_sha256'])
            self.assertIn(f"timeout={sum(map(len,j['blocks']))*1800+300}",n['cells'][2]['source'])
            for c in n['cells']:ast.parse(c['source'],feature_version=(3,10))
    def test_only_runner_helper_changed(self):
        a=read(build.ORIGINAL/'campaign.json')['helpers_sha256'];b=read(HERE/'campaign.json')['helpers_sha256']
        self.assertEqual([n for n in a if a[n]!=b[n]],['run_cpu.py'])
    def test_first_api_and_native_receipt_revalidated(self):
        self.assertEqual(build.first_gate(),read(HERE/'first_gate.json'))
    def test_original_first_triple_passes_shared_group_auditor(self):
        s=read(build.ORIGINAL/'campaign.json');root,=(build.FIRST/'job01/recovered/files').glob('r1_cpu_smoke_001_*')
        self.assertEqual(len(audit.verify_group(root/'run',s['jobs'][0]['blocks'][0],s,1)),3)
    def test_native_two_blocks_keep_both_receipts(self):
        s=read(HERE/'campaign.json');j=s['jobs'][1]
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run'
            with patch.object(run_cpu.sys,'platform','linux'),patch.object(run_cpu.sys,'version_info',(3,10)),patch.object(run_cpu,'materialize',return_value={}),patch.object(cpu_runtime,'run'),patch.object(check_block,'verify_block',side_effect=lambda d,g:dict(cards=g,status='passed')):
                run_cpu.run_job(out,Path(tmp),s,j,10**20)
            self.assertTrue((out/'block_001.json').exists());self.assertTrue((out/'block_002.json').exists())
            self.assertNotEqual(read(out/'block_001.json'),read(out/'block_002.json'))
            self.assertEqual(len(read(out/'summary.json')['completed_blocks']),2)
    def test_runner_rejects_performance_before_match(self):
        s=read(HERE/'campaign.json')
        with patch.object(run_cpu.sys,'platform','linux'),patch.object(run_cpu.sys,'version_info',(3,10)),patch.object(cpu_runtime,'run',side_effect=AssertionError('match must not start')):
            with self.assertRaises(ValueError):run_cpu.run_job(Path('/unused'),Path('/unused'),s,s['jobs'][5],10**20)
    def test_offline_first_gate_rejects_missing_input(self):
        s=read(HERE/'campaign.json');j=s['jobs'][1];n=read(ROOT/j['notebook']);t=ast.parse(n['cells'][0]['source'])
        tried=next(x for x in t.body if isinstance(x,ast.Try));start=next(i for i,x in enumerate(tried.body) if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='gate')
        proof=ast.Module(body=tried.body[start:start+5],type_ignores=[])
        with self.assertRaises(AssertionError):exec(compile(proof,'offline_gate','exec'),dict(SPEC=s,RECOVERY_GATES={'cpu_smoke_001':s['first_recovery_gate']},find_inputs=lambda *a:[],sha=sha))

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Remaining)
    result=unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():sys.exit(1)
    save(HERE/'verification.json',dict(status='passed',tests=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_runs=0,local_ml_ray_runs=0,api_posts=0))
