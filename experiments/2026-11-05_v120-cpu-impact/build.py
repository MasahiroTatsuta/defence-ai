"""専用v1.2.0 Inputと保存4セルを生成。共有dist/Agent/既存Sourceを変更しない。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha

def prepare():
 audit=read(ROOT/'experiments/2026-11-05_simulator-v1.2.0-audit/manifest.json')
 archive=ROOT/audit['new_zip']['path'];assert sha(archive)==audit['new_zip']['sha256']
 d=dict(distribution_version='1.2.0',zip_sha256=sha(archive),requirements_sha256=read(ROOT/'kaggle_nb/distributions/v1.1.0.json')['requirements_sha256'],wheels={Path(n).name:v['new_sha256'] for n,v in audit['wheels'].items() if n.startswith('dist/linux/')})
 save(HERE/'distribution_manifest.json',d)
 target=ROOT/'zip_data/simulator_v1.2.0_kaggle_input.zip';expected={}
 with zipfile.ZipFile(archive) as source:
  for n in d['wheels']:expected['dist/linux/'+n]=source.read('dist/linux/'+n)
  expected['dist/linux/requirements.txt']=source.read('dist/linux/requirements.txt')
 expected['distribution_manifest.json']=(HERE/'distribution_manifest.json').read_bytes()
 if not target.exists():
  with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_STORED) as output:
   for n,b in sorted(expected.items()):output.writestr(n,b)
 with zipfile.ZipFile(target) as z:
  assert set(z.namelist())==set(expected)
  for n,b in expected.items():assert z.read(n)==b
 save(HERE/'input_manifest.json',dict(path=str(target.relative_to(ROOT)),sha256=sha(target),bytes=target.stat().st_size,files={n:hashlib.sha256(b).hexdigest() for n,b in expected.items()},dataset_slug='asrc-simulator-v120-20261105'))
 return target

FIRST='''import hashlib,json,os,shutil,sys,time,uuid
from pathlib import Path
from datetime import datetime,timezone
STARTED=time.monotonic()
DEADLINE=min(STARTED+JOB['session_seconds']-60,STARTED+(datetime.fromisoformat(SPEC['deadline_utc'])-datetime.now(timezone.utc)).total_seconds())
OUT=Path('/kaggle/working')/('v120_'+JOB['id']+'_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6]);OUT.mkdir()
HELPERS=OUT/'helpers';HELPERS.mkdir()
for n,s in HELPER_FILES.items():
 (HELPERS/n).write_text(s);assert hashlib.sha256((HELPERS/n).read_bytes()).hexdigest()==SPEC['helpers_sha256'][n]
sys.path.insert(0,str(HELPERS))
from runtime import run,save
from artifacts import VENV,find_inputs,probe_offline,extract_zip,read,sha
from distribution import select_distribution
state=dict(status='preparing',completed=[],performance_samples_added=0)
save(OUT/'spec.json',SPEC);save(OUT/'job.json',JOB);save(OUT/'summary.json',state)
assert not VENV.exists() and shutil.disk_usage(OUT).free>=12*1024**3
network=probe_offline()
bundles=[p.parent for p in find_inputs('/kaggle/input','bundle_manifest.json') if sha(p)==SPEC['bundle_manifest_sha256']]
assert len(bundles)==1;BUNDLE=bundles[0]
for n,pin in SPEC['bundle_files'].items():assert sha(BUNDLE/n)==pin,n
save(OUT/'input_bundle_manifest.json',read(BUNDLE/'bundle_manifest.json'))
DIST=select_distribution('/kaggle/input',SPEC['distribution']);save(OUT/'distribution_manifest.json',SPEC['distribution'])
REPO=Path('/tmp')/OUT.name;REPO.mkdir()
for n in SPEC['bundle_files']:
 if n.startswith('payload/eval/') and not n.startswith('payload/eval/SubmissionAgent/'):
  p=REPO/n.removeprefix('payload/eval/');p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BUNDLE/n,p)
for n,s in OVERLAY.items():
 p=REPO/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s);assert sha(p)==SPEC['overlay_sha256'][n]
zips=[p for p in find_inputs('/kaggle/input','R0.zip') if sha(p)==SPEC['zip_sha256']]
assert len(zips)==1
extract_zip(zips[0],REPO/'SubmissionAgent',SPEC['agent_files'],SPEC['zip_sha256'])
save(OUT/'r0_zip_binding.json',dict(sha256=sha(zips[0]),members=SPEC['agent_files'],network=network))
state['status']='inputs_checked';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'v1.2.0 Input SHA verified',flush=True)
'''
SECOND='''assert state['status']=='inputs_checked'
run([sys.executable,str(HELPERS/'restore_runtime.py'),str(BUNDLE/'runtime.tar.gz'),str(OUT/'input_bundle_manifest.json')],OUT/'restore.log',timeout=2700,deadline=DEADLINE)
PY=str(VENV/'bin/python')
env=dict(os.environ,MPLBACKEND='Agg',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join([str(REPO),str(HELPERS)]),PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
run([PY,'-m','pip','install','--no-index','--no-deps','--force-reinstall']+[str(DIST/n) for n in SPEC['distribution']['wheels']],OUT/'reinstall.log',timeout=900,deadline=DEADLINE,cwd=REPO,env=env)
run([PY,str(HELPERS/'check_runtime.py'),str(OUT/'environment.json'),str(OUT/'distribution_manifest.json'),str(DIST)],OUT/'environment.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
assert read(OUT/'environment.json')['distribution_version']=='1.2.0'
state['status']='ready';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'v1.2.0 installed native bytes verified',flush=True)
'''
THIRD='''assert state['status']=='ready'
try:
 for index,card in enumerate(JOB['cards']):
  dest=OUT/'matches'/str(index);dest.mkdir(parents=True);save(dest/'card.json',card)
  state.update(status='evaluating',active_match=index);save(OUT/'summary.json',state)
  e=dict(env,PYTHONHASHSEED=str(card['seed']))
  run([PY,'-B',str(HELPERS/'smoke_worker.py'),str(dest/'metrics.json'),str(card['seed']),'--myagent-module-path',card['agent'],'--opponent-module-path',card['opponent'],'--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',timeout=1800,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'check_result.py'),str(dest),str(dest/'card.json'),str(dest/'check.json')],dest/'check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)
  state['completed'].append(read(dest/'check.json'));save(OUT/'summary.json',state)
 state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
'''
FOURTH='''assert state['status']=='native_checked' and len(state['completed'])==len(JOB['cards'])
state['status']='complete_pending_api_recovery';save(OUT/'summary.json',state)
save(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'})
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_cap_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'complete; host all-output audit pending',flush=True)
'''

def notebook(job,dest,clock):
 if job['id']=='impact':
  from impact_build import notebook as impact_notebook
  return impact_notebook(job,dest,clock)
 return base_notebook(job,dest,clock)

def base_notebook(job,dest,clock):
 old=read(ROOT/'experiments/2026-11-04_pmix-cpu-resource/campaign.json');p=read(HERE/'plan.json');binding=read(ROOT/'experiments/2026-11-04_pmix-cpu-plan/publication/job01/recovered/files/pmix_candidates/candidate_input_manifest.json')['arms']['R0']
 assert binding['zip_sha256']==p['zip_sha256']
 overlay={n:(ROOT/n).read_text() for n in ['validate.py','src/fight.py','src/validator.py','src/utils.py','src/result_metrics.py']+[str(v.relative_to(ROOT)) for v in (ROOT/'common').glob('*.json')]}
 overlay['src/result_metrics.py']=overlay['src/result_metrics.py'].replace('1.1.0','1.2.0')
 helpers={f.name:f.read_text() for f in (HERE/'helpers').glob('*.py')}
 spec=dict(distribution=read(HERE/'distribution_manifest.json'),bundle_manifest_sha256=old['bundle_manifest_sha256'],bundle_files=old['bundle_files'],zip_sha256=p['zip_sha256'],agent_files=binding['members_sha256'],deadline_utc=clock['deadline_utc'],helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()},overlay_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in overlay.items()},kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai504'],dataset_inputs=['masahirotatsuta/'+read(HERE/'input_manifest.json')['dataset_slug']],docker_image=old['docker_image'])
 payload=dict(SPEC=spec,JOB=job,HELPER_FILES=helpers,OVERLAY=overlay);packed=base64.b64encode(gzip.compress(json.dumps(payload,ensure_ascii=False).encode(),mtime=0)).decode()
 sources=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+FIRST,SECOND,THIRD,FOURTH]
 for s in sources:ast.parse(s,feature_version=(3,10))
 dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',metadata={},id='v120-'+str(i),execution_count=None,outputs=[],source=s) for i,s in enumerate(sources)]))
 return spec

if __name__=='__main__':print(prepare())
