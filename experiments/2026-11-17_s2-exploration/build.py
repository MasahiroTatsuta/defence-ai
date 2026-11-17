"""S2探索720（native18と同一のs2_source.zip・helpers・source_manifest.jsonをbytesのまま複製して使う。freezeはnative dirで実施済みで、ここでは再実行しない）。
native18の説明：S2a〜S2dと基準S1aのAgent bytesを s2_source.zip に固定し、計測器と一緒にNotebookへ埋め込む（新Source kernelのPOSTはしない）。
相手S1aは、提出用ZIP（learnerr0_s1a_v120_20261115_experimental.zip）をKaggle側で同一SHAに再現し、その展開物だけを使う。
計測・検査の流れはS1a実ZIP7（experiments/2026-11-15_s1a-zip7）と同じ。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
PARENT=ROOT/'experiments/2026-11-15_g1-exploration'
S1SRC=ROOT/'experiments/2026-11-14_s1-source'
S2SRC=ROOT/'experiments/2026-11-16_s2-source'
S1A_ACTUAL=ROOT/'experiments/2026-11-15_s1a-zip7/actual_zip.json'
S1A_SUBMISSION=ROOT/'submissions/learnerr0_s1a_v120_20261115_experimental.zip'
ARMS=('S1a','S2a','S2b','S2c','S2d')
SHARED=('R8ContestPyAgentSample01.py','s1_reference.py')


def template(name):
 t=ast.parse((BASE/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def candidate_members():
 s1=read(S1SRC/'candidate_manifest.json');s2=read(S2SRC/'candidate_manifest.json')
 assert read(S1SRC/'local_checks.json')['status']=='passed' and read(S2SRC/'local_checks.json')['status']=='passed'
 assert s1['base_members_sha256']==s2['base_members_sha256'] and s1['base_zip_sha256']==s2['base_zip_sha256']
 arms={'S1a':dict(strikers=1,flags=dict(ALTITUDE_HOLD=None,HOLD_ALTITUDE_M=None,FORCE_ESCORT_SHOT=None),zip=S1SRC/'S1a_candidate.zip',info=s1['arms']['S1a'])}
 for arm in ARMS[1:]:
  info=s2['arms'][arm];arms[arm]=dict(strikers=1,flags=info['flags'],zip=S2SRC/(arm+'_candidate.zip'),info=info)
 return arms,s1


def freeze():
 """S1aとS2a〜S2dの候補ZIPを読み、共通のagent本体とs1_reference、腕ごとのファイルを s2_source.zip へ固定する。"""
 assert read(HERE/'s2_seed_binding.json')['status']=='audited_reserved'
 arms,s1=candidate_members();files={};arm_files={}
 for arm,a in arms.items():
  assert sha(a['zip'])==a['info']['sha256']
  with zipfile.ZipFile(a['zip']) as zz:
   m={n:zz.read(n) for n in zz.namelist()};assert {n:hashlib.sha256(b).hexdigest() for n,b in m.items()}==a['info']['members_sha256']
  for n in SHARED:assert files.setdefault('agent/'+n,m[n])==m[n],(arm,n)
  own=[n for n in m if n not in s1['base_members_sha256'] and n not in SHARED]
  assert sorted(own)==(['s1_adapter.py','s1_arm.py'] if arm=='S1a' else ['s1_adapter.py','s1_arm.py','s2_reference.py']),(arm,own)
  for n in own:files['arms/'+arm+'/'+n]=m[n]
  arm_files[arm]=sorted(own)
 # 基準S1aは提出用ZIPと同じ16ファイル
 actual=read(S1A_ACTUAL);assert actual['members_sha256']==arms['S1a']['info']['members_sha256'] and sha(S1A_SUBMISSION)==actual['zip_sha256']
 target=HERE/'s2_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(files.items()):
   zi=zipfile.ZipInfo(name,date_time=(2026,11,17,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'s2_native_helpers.zip';assert not helpers.exists()
 with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 g1=read(PARENT/'source_manifest.json')['G1']
 S2=dict(status='S2_and_S1a_candidates_embedded_in_Notebook',sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
  candidate=dict(arms={a:dict(strikers=v['strikers'],flags=v['flags'],members_sha256=v['info']['members_sha256'],zip_sha256=v['info']['sha256'],arm_files=arm_files[a]) for a,v in arms.items()},
   base_members_sha256=s1['base_members_sha256'],base_zip_sha256=s1['base_zip_sha256']),
  base=g1['base'],origin=['experiments/2026-11-14_s1-source (S1a)','experiments/2026-11-16_s2-source (S2a-S2d)'])
 save(HERE/'source_manifest.json',dict(status='fixed_S2_Agent_plus_Notebook_measurement_only',S2=S2,S1a_actual=actual,helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'s2_seed_binding.json')))


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json')
 base=fixed['S2']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'s2e_'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
s2_blob=base64.b64decode(S2_B64);assert hashlib.sha256(s2_blob).hexdigest()==FIXED['S2']['sha256']
S2AGENT={};S2ARMS={}
with zipfile.ZipFile(BytesIO(s2_blob)) as z:
 assert set(z.namelist())==set(FIXED['S2']['members']) and len(z.namelist())==len(FIXED['S2']['members'])
 for n,h in FIXED['S2']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  parts=n.split('/')
  if parts[0]=='agent':S2AGENT[parts[1]]=b
  else:S2ARMS.setdefault(parts[1],{})[parts[2]]=b
save(OUT/'fixed_S2_Source_binding.json',FIXED)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
import io
candidate=FIXED['S2']['candidate']
def make_actual(members):
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
  for name,data in sorted(members.items()):
   assert name and '/' not in name and name not in ('.','..')
   info=zipfile.ZipInfo(name,date_time=tuple(ACTUAL['date_time']));info.create_system=3
   info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
 return output.getvalue()
def assemble(arm,target):
 assert arm in ('S1a','S2a','S2b','S2c','S2d')
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/'BaseR0',target)
 for n,b in S2AGENT.items():(target/n).write_bytes(b)
 assert sorted(S2ARMS[arm])==candidate['arms'][arm]['arm_files']
 for n,b in S2ARMS[arm].items():(target/n).write_bytes(b)
 pins=candidate['arms'][arm]['members_sha256']
 assert {p.name for p in target.iterdir() if p.is_file()}==set(pins) and all(p.is_file() for p in target.iterdir())
 for n,h in pins.items():assert sha(target/n)==h,n
 return pins
def project(arm):return assemble(arm,REPO/'SubmissionAgent')

def select_opponent(card):
 if card['opponent']!='S1a':return opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
 # 相手S1a：提出用ZIPのbytesをHostと同じ手順で作り、SHA一致を確認してから、そのZIPを展開した一式だけを相手にする
 build=REPO/'S1aBuild';pins=assemble('S1a',build);assert pins==ACTUAL['members_sha256']
 data=make_actual({p.name:p.read_bytes() for p in build.iterdir() if p.is_file()});shutil.rmtree(build)
 assert hashlib.sha256(data).hexdigest()==ACTUAL['zip_sha256'] and len(data)==ACTUAL['bytes']
 target=REPO/'OpponentAgent'
 if target.exists():shutil.rmtree(target)
 target.mkdir();actual=REPO/'opponent_S1a_submission.zip';actual.write_bytes(data)
 with zipfile.ZipFile(actual) as z:
  names=z.namelist();assert z.testzip() is None and sorted(names)==sorted(pins) and len(names)==len(set(names)) and all(Path(n).name==n for n in names)
  for n in names:(target/n).write_bytes(z.read(n))
 assert {p.name for p in target.iterdir()}==set(pins)
 for n,h in pins.items():assert sha(target/n)==h,n
 save(OUT/'opponent_S1a_binding.json',dict(status='OpponentAgent_extracted_from_S1a_submission_ZIP_bytes',zip_sha256=ACTUAL['zip_sha256'],bytes=len(data),members_sha256=pins,zip_copied_to_output=False))
 return 'OpponentAgent'
"""
 first=first[:start]+projection+first[end:]
 third=template('THIRD').replace("project(card['variant']);dest=","began=time.monotonic();project(card['variant']);op_module=select_opponent(card);dest=")
 third=third.replace("native_worker.py","s1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'s1_check.py'),str(dest)],dest/'s1_check.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 actual=fixed['S1a_actual'];assert sha(S1A_SUBMISSION)==actual['zip_sha256'] and actual['members_sha256']==fixed['S2']['candidate']['arms']['S1a']['members_sha256']
 payload=dict(JOB=job,ACTUAL=actual,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),HELPER_B64=base64.b64encode((HERE/'s2_native_helpers.zip').read_bytes()).decode(),S2_B64=base64.b64encode((HERE/'s2_source.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='s2e-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':raise SystemExit('freeze was done in experiments/2026-11-17_s2-native; copied bytes are used here')
