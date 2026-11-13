"""Source655のAgent bytesと固定seedを維持し、計測器だけNotebookへ埋め込む。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
PARENT=ROOT/'experiments/2026-11-13_g1-source'


def template(name):
 t=ast.parse((BASE/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def freeze():
 assert read(HERE/'local_checks.json')['status']=='passed' and read(HERE/'seed_binding.json')['status']=='audited_reserved'
 assert read(HERE/'seed_prePOST_closure.json')['status']=='passed'
 source=read(PARENT/'source_manifest.json');assert sha(PARENT/'g1_source.zip')==source['sha256']
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};target=HERE/'g1_native_helpers.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 save(HERE/'source_manifest.json',dict(status='fixed_Source655_Agent_plus_Notebook_measurement_only',G1=source,helpers_SHA256=sha(target),helpers_bytes=target.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'seed_binding.json'),protocol_SHA256=sha(HERE/'protocol.json')))
 cards=read(PARENT/'cards.json');lookup={c['card_id']:c for c in cards};jobs=[]
 for j in read(PARENT/'prepared_jobs.json')['jobs']:
  if j['phase'] not in ('native','resource'):continue
  job=dict(j);job['cards']=[lookup[n] for n in j['cards']];job['requires']=[n for n in j['requires'] if n!='source'];job.update(all_raw_cap_bytes=job['retention_MiB']*1024**2,output_cap_bytes=job['retention_MiB']*1024**2-1024**2,replay_seconds_each=600)
  jobs.append(job)
 assert len(jobs)==9 and sum(len(j['cards']) for j in jobs)==32
 save(HERE/'plan.json',dict(status='prepared_native_resource_only',jobs=jobs,normal_matches=32,normal_jobs=9,new_Source_POST=0,performance_released=False))


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json')
 if any(c['opponent']=='C0' for c in job['cards']):assert 'c0_reference.py' in fixed['helpers_members'],'C0 install helper must be frozen before POST'
 g1=fixed['G1'];base=g1['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531','masahirotatsuta/defence-ai655']
 first=template('FIRST').replace("'v120n_'","'g1n_'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
hits=[p for p in find_inputs('/kaggle/input','g1_source.zip') if sha(p)==FIXED['G1']['sha256']];assert len(hits)==1
G1CODE=REPO/'G1Code';G1CODE.mkdir();(G1CODE/'__init__.py').write_text('')
with zipfile.ZipFile(hits[0]) as z:
 assert set(z.namelist())==set(FIXED['G1']['members']) and len(z.namelist())==len(FIXED['G1']['members'])
 for n,h in FIXED['G1']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  if n.startswith('agent/'):(G1CODE/Path(n).name).write_bytes(b)
save(OUT/'fixed_G1_Source_binding.json',FIXED)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
candidate=FIXED['G1']['spec']['candidate']
def project(arm):
 assert arm in ('R0','G1')
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/'BaseR0',target)
 if arm=='G1':
  for n in ('R8ContestPyAgentSample01.py','g1_adapter.py','g1_reference.py'):shutil.copy2(G1CODE/n,target/n)
 pins=candidate['members_sha256'] if arm=='G1' else candidate['base_members_sha256']
 assert {p.name for p in target.iterdir() if p.is_file()}==set(pins)
 for n,h in pins.items():assert sha(target/n)==h,n
 return pins

def select_opponent(card):
 if card['opponent']=='self':
  target=REPO/'OpponentAgent'
  if target.exists():shutil.rmtree(target)
  shutil.copytree(REPO/'SubmissionAgent',target)
  return 'OpponentAgent'
 return opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
"""
 first=first[:start]+projection+first[end:]
 third=template('THIRD').replace("project(card['variant']);dest=","began=time.monotonic();project(card['variant']);op_module=select_opponent(card);dest=")
 third=third.replace("native_worker.py","g1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'g1_check.py'),str(dest)],dest/'g1_check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),HELPER_B64=base64.b64encode((HERE/'g1_native_helpers.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='g1n-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze()
