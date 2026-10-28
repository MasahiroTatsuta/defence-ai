from pathlib import Path
import shutil,json,sys,tempfile,hashlib
root=Path.cwd();base=root/'experiments/2026-10-28_o1-gpu-retry';here=root/'experiments/2026-10-28_o1-gpu-numeric-retry';old=root/'experiments/2026-10-28_o1-through-zip'
here.mkdir();(here/'preflight').mkdir()
for p in base.glob('*.py'):shutil.copyfile(p,here/p.name)
for name in ('gpu_verify.py','prepare.py','checks.py'):shutil.copyfile(old/name,here/name)
for name in ('quota_initial.json','terminal_cache.json','STOP_NEW_POSTS.json'):shutil.copyfile(base/name,here/name)
sys.path.insert(0,str(root))
from kaggle_nb.shared_source import install_bundle,build_bundle,verify_bundle
ref=json.loads((base/'source_reference.json').read_bytes())
with tempfile.TemporaryDirectory(prefix='o1_numeric_sources_') as tmp:
 path=Path(tmp);install_bundle(base/'bundles/o1_learning_sources.zip',ref,path/'src',path/'receipt.json')
 files={name:path/'src'/name for name in ref['files']}
 files['gpu_verify.py']=here/'gpu_verify.py';files['helpers/fixed_batch_numeric.py']=root/'kaggle_nb/fixed_batch_numeric.py'
 new=build_bundle(files,here/'bundles/o1_learning_sources.zip');verify_bundle(here/'bundles/o1_learning_sources.zip',new)
assert [n for n in ref['files'] if ref['files'][n]!=new['files'][n]]==['gpu_verify.py']
(here/'source_reference.json').write_text(json.dumps(new,indent=2)+'\n')
v=json.loads((base/'preparation.json').read_bytes());v['source_reference_sha256']=hashlib.sha256((here/'source_reference.json').read_bytes()).hexdigest();v['based_on']=str(base.relative_to(root));(here/'preparation.json').write_text(json.dumps(v,indent=2)+'\n')
p=here/'launch.py';s=p.read_text().replace('from kaggle_nb.o1_gpu_budget import', 'from kaggle_nb.o1_gpu_budget_v2 import')
s=s.replace("ROOT/'experiments/2026-10-28_o1-gpu-first', HERE]", "ROOT/'experiments/2026-10-28_o1-gpu-first', ROOT/'experiments/2026-10-28_o1-gpu-retry', HERE]")
s=s.replace("'2026-10-28_o1-gpu-retry') for p", "'2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry') for p")
p.write_text(s)
p=here/'audit_first.py';s=p.read_text().replace("ROOT/'experiments/2026-10-28_o1-gpu-first',HERE]", "ROOT/'experiments/2026-10-28_o1-gpu-first',ROOT/'experiments/2026-10-28_o1-gpu-retry',HERE]").replace('future_seconds=25000','future_seconds=24400').replace('assert 1362.776<=used<=28800','assert 1903.045<=used<=28800');p.write_text(s)
p=here/'build.py';s=p.read_text().replace('timeout=1500,deadline=DEADLINE', "timeout=(900 if SPEC['mode']=='main' else 1500),deadline=DEADLINE").replace("time.monotonic()-START>1900", "time.monotonic()-START>1300");p.write_text(s)
p=here/'checks.py';s=p.read_text().replace('ROOT / "tests/test_fixed_batch_numeric.py"] +','ROOT / "tests/test_fixed_batch_numeric.py", ROOT / "kaggle_nb/o1_gpu_budget_v2.py", ROOT / "tests/test_o1_numeric_campaign.py"] +');p.write_text(s)
print('102 members; gpu_verify modified, helper added; prior 100 source members unchanged')
