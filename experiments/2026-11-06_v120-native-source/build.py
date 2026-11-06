"""Source原本を独立Inputへ固定。native Notebookは小さい起動セルだけを保存。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha

DESIGN=ROOT/'experiments/2026-11-05_v120-performance-design'

def freeze():
 sealed=read(DESIGN/'design_manifest.json')
 for n,h in sealed['files_sha256'].items():assert sha(DESIGN/n)==h,n
 binding=read(DESIGN/'bindings.json');old=read(ROOT/'experiments/2026-11-04_pmix-cpu-resource/campaign.json')
 assert read(HERE/'seed_binding.json')['status']=='audited_reserved'
 files={'helpers/'+p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')}
 overlay=['validate.py','src/fight.py','src/validator.py','src/utils.py','src/result_metrics.py']+[str(p.relative_to(ROOT)) for p in (ROOT/'common').glob('*.json')]
 for n in overlay:
  b=(ROOT/n).read_bytes()
  if n=='src/result_metrics.py':b=b.replace(b'1.1.0',b'1.2.0')
  files['overlay/'+n]=b
 with zipfile.ZipFile(ROOT/binding['opponents']['B26']['path']) as z:
  assert sha(ROOT/binding['opponents']['B26']['path'])==binding['opponents']['B26']['zip_sha256']
  files['opponent_checkpoint.json']=z.read('checkpoint.json')
 for arm,pin in binding['weights'].items():
  assert sha(ROOT/pin['path'])==pin['zip_sha256']
  with zipfile.ZipFile(ROOT/pin['path']) as z:
   assert z.testzip() is None and {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==pin['members_sha256']
 spec=dict(scope='v120_native_qualification12_only',distribution=binding['distribution'],bindings=binding,
  bundle_manifest_sha256=old['bundle_manifest_sha256'],bundle_files=old['bundle_files'],docker_image=binding['docker_image'],
  kernel_inputs=[binding['runtime_kernel_ref'],binding['opponents']['B26']['kernel_ref'],binding['opponents']['C0']['kernel_ref'],binding['candidate_kernel_ref']],
  dataset_inputs=[binding['dataset_ref']],design_manifest_sha256=sha(DESIGN/'design_manifest.json'),seed_binding_sha256=sha(HERE/'seed_binding.json'),
  files_sha256={n:hashlib.sha256(v).hexdigest() for n,v in files.items()},strict_replay_required=True,
  archived_input_proofs={k:v for k,v in old['archived_input_proofs'].items() if k!='masahirotatsuta/defence-ai294'})
 files['source_spec.json']=(json.dumps(spec,ensure_ascii=False,indent=2)+'\n').encode()
 dest=HERE/'v120_native_source.zip'
 assert not dest.exists(),'Source is immutable; revisions need new preserved Source'
 with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(files.items()):
   zi=zipfile.ZipInfo(n,date_time=(2026,11,6,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 save(HERE/'source_manifest.json',dict(status='frozen_before_native_scores',source_sha256=sha(dest),bytes=dest.stat().st_size,members_sha256={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},spec=spec))
 return spec

FIRST='''import base64,gzip,hashlib,json,os,shutil,sys,time,uuid,zipfile
from pathlib import Path
from datetime import datetime,timezone
STARTED=time.monotonic()
DEADLINE=min(STARTED+JOB['session_seconds']-60,STARTED+(datetime.fromisoformat(CLOCK['deadline_utc'])-datetime.now(timezone.utc)).total_seconds())
OUT=Path('/kaggle/working')/('v120n_'+JOB['id']+'_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6]);OUT.mkdir()
REPO=Path('/tmp')/OUT.name;REPO.mkdir()
seen=set();candidates=[]
for d,dirs,names in os.walk('/kaggle/input',followlinks=True):
 ident=os.stat(d);key=(ident.st_dev,ident.st_ino)
 if key in seen:dirs[:]=[];continue
 seen.add(key)
 if 'v120_native_source.zip' in names:
  p=Path(d)/'v120_native_source.zip'
  if hashlib.sha256(p.read_bytes()).hexdigest()==SOURCE['source_sha256']:candidates.append(p)
assert len(candidates)==1
with zipfile.ZipFile(candidates[0]) as z:
 assert set(z.namelist())==set(SOURCE['members_sha256']) and len(z.namelist())==len(SOURCE['members_sha256'])
 for n,h in SOURCE['members_sha256'].items():
  assert not Path(n).is_absolute() and '..' not in Path(n).parts
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  p=REPO/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
HELPERS=REPO/'helpers';sys.path.insert(0,str(HELPERS))
from runtime import run,save
from artifacts import VENV,find_inputs,probe_offline,extract_zip,read,sha
from distribution import select_distribution
SPEC=read(REPO/'source_spec.json')
assert SPEC==SOURCE['spec']
state=dict(status='preparing',completed=[],performance_samples_added=0)
save(OUT/'source_binding.json',SOURCE);save(OUT/'job.json',JOB);save(OUT/'summary.json',state)
assert not VENV.exists() and shutil.disk_usage(OUT).free>=12*1024**3
network=probe_offline();save(OUT/'offline_probe.json',network)
bundles=[p.parent for p in find_inputs('/kaggle/input','bundle_manifest.json') if sha(p)==SPEC['bundle_manifest_sha256']];assert len(bundles)==1;BUNDLE=bundles[0]
for n,pin in SPEC['bundle_files'].items():assert sha(BUNDLE/n)==pin,n
save(OUT/'input_bundle_manifest.json',read(BUNDLE/'bundle_manifest.json'))
DIST=select_distribution('/kaggle/input',SPEC['distribution']);save(OUT/'distribution_manifest.json',SPEC['distribution'])
for n in SPEC['bundle_files']:
 if n.startswith('payload/eval/') and not n.startswith('payload/eval/SubmissionAgent/'):
  p=REPO/n.removeprefix('payload/eval/');p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BUNDLE/n,p)
for n in SPEC['files_sha256']:
 if n.startswith('overlay/'):
  p=REPO/n.removeprefix('overlay/');p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(REPO/n,p)
def project(arm):
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 pin=SPEC['bindings']['weights'][arm];zs=[p for p in find_inputs('/kaggle/input',arm+'.zip') if sha(p)==pin['zip_sha256']];assert len(zs)==1
 extract_zip(zs[0],target,pin['members_sha256'],pin['zip_sha256'])
project(JOB['cards'][0]['variant'])
op=SPEC['bindings']['opponents']['B26'];opdir=REPO/'OpponentAgent';opdir.mkdir()
for n,h in op['members_sha256'].items():
 if n=='model.pth':
  paths=sorted(p for p in find_inputs('/kaggle/input','Learner-26.pth') if sha(p)==h);assert paths,'B26 fixed SHA missing'
  shutil.copy2(paths[0],opdir/n)
 elif n=='checkpoint.json':shutil.copy2(REPO/'opponent_checkpoint.json',opdir/n)
 else:shutil.copy2(REPO/'SubmissionAgent'/n,opdir/n)
 assert sha(opdir/n)==h,n
save(OUT/'package_bindings.json',dict(focal=SPEC['bindings']['weights'],opponent=op))
state['status']='inputs_checked';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'Source/Input SHA verified',flush=True)
'''

SECOND='''assert state['status']=='inputs_checked'
run([sys.executable,str(HELPERS/'restore_runtime.py'),str(BUNDLE/'runtime.tar.gz'),str(OUT/'input_bundle_manifest.json')],OUT/'restore.log',timeout=2700,deadline=DEADLINE)
PY=str(VENV/'bin/python')
env=dict(os.environ,MPLBACKEND='Agg',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join([str(REPO),str(HELPERS)]),PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
run([PY,'-m','pip','install','--no-index','--no-deps','--force-reinstall']+[str(DIST/n) for n in SPEC['distribution']['wheels']],OUT/'reinstall.log',timeout=900,deadline=DEADLINE,cwd=REPO,env=env)
run([PY,str(HELPERS/'check_runtime.py'),str(OUT/'environment.json'),str(OUT/'distribution_manifest.json'),str(DIST)],OUT/'environment.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
state['status']='ready';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'v1.2.0 installed native bytes verified',flush=True)
'''

THIRD='''assert state['status']=='ready'
try:
 for card in JOB['cards']:
  project(card['variant']);dest=OUT/'matches'/card['card_id'];dest.mkdir(parents=True);save(dest/'card.json',card)
  state.update(status='evaluating',active_match=card['card_id']);save(OUT/'summary.json',state)
  e=dict(env,PYTHONHASHSEED=str(card['seed']))
  run([PY,'-B',str(HELPERS/'native_worker.py'),str(dest),'--myagent-module-path','SubmissionAgent','--opponent-module-path','OpponentAgent','--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',timeout=1800,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'check_result.py'),str(dest),str(dest/'card.json'),str(dest/'check.json')],dest/'check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'replay.py'),str(dest/'calls.jsonl.gz'),str(dest/'replay.json')],dest/'replay.log',timeout=JOB['replay_seconds_each'],deadline=DEADLINE,cwd=REPO,env=e)
  assert sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())<=8*1024**2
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
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'complete; all-output host audit pending',flush=True)
'''

def notebook(job,dest,clock):
 source=read(HERE/'source_manifest.json');spec=dict(source['spec'])
 if job['id']=='source':
  packed=base64.b64encode((HERE/'v120_native_source.zip').read_bytes()).decode()
  cells=["import base64,hashlib,json\nfrom pathlib import Path\np=Path('/kaggle/working/v120_native_source.zip')\nb=base64.b64decode("+repr(packed)+")\nassert hashlib.sha256(b).hexdigest()=="+repr(source['source_sha256'])+"\np.write_bytes(b)\n", "manifest="+repr(source)+"\nPath('/kaggle/working/source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\\n')\n", "assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['source_sha256']\n", "print('OUT Source publication complete; API recovery pending',flush=True)\n"]
 else:
  ref=read(HERE/'source_completion.json')['kernel_ref'];spec['kernel_inputs']=spec['kernel_inputs']+[ref]
  # Source SPECは原本のまま、実行Input一覧だけhost specで追加する。
  payload=dict(JOB=job,CLOCK=clock,SOURCE=source)
  packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
  cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+FIRST,SECOND,THIRD,FOURTH]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',metadata={},id='v120n-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze()
