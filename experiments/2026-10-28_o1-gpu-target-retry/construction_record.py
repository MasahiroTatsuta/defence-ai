from pathlib import Path
import shutil,json,sys,tempfile,hashlib
root=Path.cwd();base=root/'experiments/2026-10-28_o1-gpu-numeric-retry';here=root/'experiments/2026-10-28_o1-gpu-target-retry';old=root/'experiments/2026-10-28_o1-through-zip'
here.mkdir();(here/'preflight').mkdir()
for p in base.glob('*.py'):shutil.copyfile(p,here/p.name)
for name in ('gpu_verify.py','prepare.py','checks.py'):shutil.copyfile(old/name,here/name)
for name in ('quota_initial.json','terminal_cache.json','STOP_NEW_POSTS.json'):shutil.copyfile(base/name,here/name)
sys.path.insert(0,str(root))
from kaggle_nb.shared_source import install_bundle,build_bundle,verify_bundle
ref=json.loads((base/'source_reference.json').read_bytes())
with tempfile.TemporaryDirectory(prefix='o1_target_sources_') as tmp:
 path=Path(tmp);install_bundle(base/'bundles/o1_learning_sources.zip',ref,path/'src',path/'receipt.json')
 files={name:path/'src'/name for name in ref['files']};files['gpu_verify.py']=here/'gpu_verify.py';files['helpers/fixed_batch_targets.py']=root/'kaggle_nb/fixed_batch_targets.py'
 new=build_bundle(files,here/'bundles/o1_learning_sources.zip');verify_bundle(here/'bundles/o1_learning_sources.zip',new)
assert [n for n in ref['files'] if ref['files'][n]!=new['files'][n]]==['gpu_verify.py']
(here/'source_reference.json').write_text(json.dumps(new,indent=2)+'\n')
v=json.loads((base/'preparation.json').read_bytes());v['source_reference_sha256']=hashlib.sha256((here/'source_reference.json').read_bytes()).hexdigest();v['based_on']=str(base.relative_to(root));(here/'preparation.json').write_text(json.dumps(v,indent=2)+'\n')
p=here/'launch.py';s=p.read_text().replace('from kaggle_nb.o1_gpu_budget_v2 import','from kaggle_nb.o1_gpu_budget_v3 import')
anchor='TERMINAL = {"complete", "error", "cancelAcknowledged"}'
s=s.replace(anchor,anchor+'''\nLEDGER_ROOTS=[ROOT/'experiments'/name for name in ('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry')]+[HERE]

def campaign_attempts():
    return [p for root in LEDGER_ROOTS for p in sorted((root/'runs').glob('*/job01/execution.json'))]

def storage_report(kind,exclude=None):
    from kaggle_nb.o1_retry_storage import retry_reservation
    ledger=collect(LEDGER_ROOTS,read(HERE/'quota_initial.json'),OWNER)
    paths=[p for p in campaign_attempts() if exclude is None or p.resolve()!=Path(exclude).resolve()]
    return retry_reservation(paths,ledger,kind)
''')
start=s.index('    ledger = collect(',s.index('def gpu_report'));end=s.index('\n',start)
s=s[:start]+'    ledger = collect(LEDGER_ROOTS, baseline, OWNER)'+s[end:]
start=s.index('    attempts = ',s.index('def _prepare'));end=s.index('    ordinal = ',start)
s=s[:start]+'''    attempts = campaign_attempts()
    storage = storage_report(kind)
    assert storage['fits'], 'GPU/source再試行保持枠1GiB超過'
'''+s[end:]
s=s.replace('    snap.mkdir(parents=True, exist_ok=False)','    snap.mkdir(parents=True, exist_ok=False)\n    save(snap/"storage-reservation.json", storage)')
anchor='    execution, spec = read(dest / "execution.json"), read(attempt / "spec.json")'
s=s.replace(anchor,anchor+'''\n    storage = storage_report(execution['kind'], exclude=dest/'execution.json')
    save(dest/'pre_post_storage.json', storage)
    assert storage['fits'], 'POST直前の再試行保持枠不足'
''')
p.write_text(s)
p=here/'audit_first.py';s=p.read_text().replace("ROOT/'experiments/2026-10-28_o1-gpu-retry',HERE]", "ROOT/'experiments/2026-10-28_o1-gpu-retry',ROOT/'experiments/2026-10-28_o1-gpu-numeric-retry',HERE]").replace('assert 1903.045<=used<=28800','assert 2430.944<=used<=28800');p.write_text(s)
p=here/'checks.py';s=p.read_text().replace('ROOT / "tests/test_fixed_batch_targets.py"] +', 'ROOT / "tests/test_fixed_batch_targets.py", ROOT / "kaggle_nb/o1_gpu_budget_v3.py", ROOT / "kaggle_nb/o1_retry_storage.py", ROOT / "tests/test_o1_retry_storage.py", ROOT / "tests/test_o1_target_campaign.py"] +');p.write_text(s)
print('103 members; target-role verifier and helper; 101 original members unchanged')
