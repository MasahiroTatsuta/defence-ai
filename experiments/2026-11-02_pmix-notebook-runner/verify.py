"""実API・ML無しでNotebook/監視/回収連結の回帰を検証。"""
import ast,json,subprocess,sys,tempfile
from pathlib import Path
from offset_clock import verify_clock
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
for p in H.glob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))
nb=json.loads((H/'notebook_template_v3.ipynb').read_text());assert len(nb['cells'])==4
for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
try:exec(nb['cells'][0]['source'],{});raise AssertionError('unbound notebook ran')
except RuntimeError as e:assert 'UNBOUND TEMPLATE' in str(e)
assert 'run_arms' in nb['cells'][2]['source'] and 'NATIVE_VERIFY' in nb['cells'][3]['source']
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'optimizer_steps.jsonl').write_text(''.join(json.dumps({'step':i,'started':101})+'\n' for i in range(1,33)));(p/'rollout_requests.jsonl').write_text(''.join(json.dumps({'index':i,'started':101})+'\n' for i in range(4,8)))
 report={'optimizer_updates':32,'issued_matches':4,'completed_matches':4,'elapsed_seconds':10};clock={'t0':100,'deadline':200}
 assert verify_clock(p,report,clock,4)['rollout_starts_checked']==4
 try:verify_clock(p,report,clock,0);raise AssertionError('incorrect offset accepted')
 except ValueError:pass
for name in ('test_monitor.py','test_recovery.py','test_integration.py'):
 subprocess.run([sys.executable,str(H/name)],check=True)
subprocess.run([sys.executable,str(ROOT/'experiments/2026-11-02_pmix-pipeline/verify.py')],check=True)
print('PASS: notebook syntax/guard, offset checks, simulated low-cost monitor, all-output fetch/audit')
