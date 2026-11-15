"""S1のAgent bytes（2026-11-14_s1-source）を維持し、Agentと計測器をNotebookへ埋め込む。実ZIP7：提出用ZIPをKaggle側で同一SHAに再現し、その展開物で対戦する。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
PARENT=ROOT/'experiments/2026-11-15_g1-exploration'
SRC=ROOT/'experiments/2026-11-14_s1-source'


def template(name):
 t=ast.parse((BASE/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def freeze():
 """S1候補（2026-11-14_s1-source）のAgent bytesをs1_source.zipへ固定し、Notebookへ埋め込む。新Source kernelのPOSTはしない。"""
 assert read(HERE/'seed_binding.json')['status']=='audited_reserved'
 cand=read(SRC/'candidate_manifest.json');assert read(SRC/'local_checks.json')['status']=='passed' and read(SRC/'legal_replay.json')['status']=='passed'
 files={}
 for arm,info in cand['arms'].items():
  z=SRC/(arm+'_candidate.zip');assert sha(z)==info['sha256']
  with zipfile.ZipFile(z) as zz:
   m={n:zz.read(n) for n in zz.namelist()};assert {n:hashlib.sha256(b).hexdigest() for n,b in m.items()}==info['members_sha256']
  for n in ('R8ContestPyAgentSample01.py','s1_reference.py','s1_adapter.py'):
   assert files.setdefault('agent/'+n,m[n])==m[n]
  files['arms/'+arm+'/s1_arm.py']=m['s1_arm.py']
 target=HERE/'s1_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(files.items()):
   zi=zipfile.ZipInfo(name,date_time=(2026,11,14,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'s1_native_helpers.zip';assert not helpers.exists()
 with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 g1=read(PARENT/'source_manifest.json')['G1']
 S1=dict(status='S1_candidates_embedded_in_Notebook',sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
  candidate=dict(arms={a:dict(strikers=v['strikers'],members_sha256=v['members_sha256'],zip_sha256=v['sha256']) for a,v in cand['arms'].items()},base_members_sha256=cand['base_members_sha256'],base_zip_sha256=cand['base_zip_sha256']),
  base=g1['base'],origin='experiments/2026-11-14_s1-source')
 save(HERE/'source_manifest.json',dict(status='fixed_S1_Agent_plus_Notebook_measurement_only',S1=S1,helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'seed_binding.json')))


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json')
 if any(c['opponent']=='C0' for c in job['cards']):assert 'c0_reference.py' in fixed['helpers_members'],'C0 install helper must be frozen before POST'
 base=fixed['S1']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'s1n_'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
s1_blob=base64.b64decode(S1_B64);assert hashlib.sha256(s1_blob).hexdigest()==FIXED['S1']['sha256']
S1CODE=REPO/'S1Code';S1CODE.mkdir();(S1CODE/'__init__.py').write_text('');S1ARMS={}
with zipfile.ZipFile(BytesIO(s1_blob)) as z:
 assert set(z.namelist())==set(FIXED['S1']['members']) and len(z.namelist())==len(FIXED['S1']['members'])
 for n,h in FIXED['S1']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  if n.startswith('agent/'):(S1CODE/Path(n).name).write_bytes(b)
  else:S1ARMS[n.split('/')[1]]=b
(S1CODE/'s1_arm.py').write_bytes(S1ARMS['S1a'])
save(OUT/'fixed_S1_Source_binding.json',FIXED)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
import io
candidate=FIXED['S1']['candidate']
def make_actual(members):
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
  for name,data in sorted(members.items()):
   assert name and '/' not in name and name not in ('.','..')
   info=zipfile.ZipInfo(name,date_time=tuple(ACTUAL['date_time']));info.create_system=3
   info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
 return output.getvalue()
def project(arm):
 assert arm in ('R0','S1a','S1b')
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/'BaseR0',target)
 if arm!='R0':
  for n in ('R8ContestPyAgentSample01.py','s1_adapter.py','s1_reference.py'):shutil.copy2(S1CODE/n,target/n)
  (target/'s1_arm.py').write_bytes(S1ARMS[arm])
 pins=candidate['arms'][arm]['members_sha256'] if arm!='R0' else candidate['base_members_sha256']
 assert {p.name for p in target.iterdir() if p.is_file()}==set(pins)
 for n,h in pins.items():assert sha(target/n)==h,n
 if JOB['phase']=='actual_ZIP' and arm!='R0':
  # 提出用ZIPのbytesをHostと同じ手順で作り、SHA一致を確認してから、そのZIPを展開したAgentだけで対戦する
  assert arm=='S1a' and pins==ACTUAL['members_sha256']
  data=make_actual({p.name:p.read_bytes() for p in target.iterdir() if p.is_file()})
  assert hashlib.sha256(data).hexdigest()==ACTUAL['zip_sha256'] and len(data)==ACTUAL['bytes'] and len(data)<64*1024**2
  actual=REPO/'actual_submission.zip';actual.write_bytes(data);shutil.rmtree(target);target.mkdir()
  with zipfile.ZipFile(actual) as z:
   names=z.namelist();assert z.testzip() is None and sorted(names)==sorted(pins) and len(names)==len(set(names)) and all(Path(n).name==n for n in names)
   for n in names:(target/n).write_bytes(z.read(n))
  assert {p.name for p in target.iterdir()}==set(pins) and all(p.is_file() for p in target.iterdir())
  for n,h in pins.items():assert sha(target/n)==h,n
  save(OUT/'actual_ZIP_binding.json',dict(status='SubmissionAgent_extracted_from_actual_ZIP_bytes',zip_sha256=ACTUAL['zip_sha256'],bytes=len(data),members_sha256=pins,zip_copied_to_output=False))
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
 third=third.replace("native_worker.py","s1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'s1_check.py'),str(dest)],dest/'s1_check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 actual=read(HERE/'actual_zip.json');assert actual['members_sha256']==fixed['S1']['candidate']['arms']['S1a']['members_sha256'] and sha(HERE/actual['name'])==actual['zip_sha256']
 payload=dict(JOB=job,ACTUAL=actual,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),HELPER_B64=base64.b64encode((HERE/'s1_native_helpers.zip').read_bytes()).decode(),S1_B64=base64.b64encode((HERE/'s1_source.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='s1n-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze()
