"""S3 実ZIP7：S3探索・独立追試と同じ s3_source.zip（bytes一致を確認）と計測器（＋C0相手のc0_reference）をNotebookへ埋め込む（新Source kernelのPOSTはしない）。
自軍は、提出用ZIP（learnerr0_s3_v120_20261202_candidate.zip、actual_zip.json）をKaggle側で同一SHAに再現し、その展開物だけを使う。
相手はR0・S1a・P1・W1・D2・W2・Q1・L2・E1・Q2の実ZIP7と同じ H4・BenchMark・C0・自己対戦（自己対戦は展開した提出用ZIPの複製）。
凍結部分（q2_submission〜freeze）はS3探索dir（experiments/2026-12-01_s3-exploration）の build.py と同じ処理、Notebook部分はQ2実ZIP7（experiments/2026-11-30_q2-zip7）の notebook() の腕名を替えたもの。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
PARENT=ROOT/'experiments/2026-11-15_g1-exploration'
Q2SRC=ROOT/'experiments/2026-11-30_q2-source'
S3SRC=ROOT/'experiments/2026-12-01_s3-source'
Q2ZIP7=ROOT/'experiments/2026-11-30_q2-zip7'
Q2_ACTUAL=Q2ZIP7/'actual_zip.json'
ARMS=('Q2','S3')
SHARED=('R8ContestPyAgentSample01.py','s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py')
OWN_FILES={'Q2':['s1_adapter.py','s1_arm.py'],'S3':['s1_adapter.py','s1_arm.py','s3_reference.py']}
from stage import PHASE
PREFIX={'actual_ZIP':'s3z_'}[PHASE]
S3_ACTUAL=HERE/'actual_zip.json'
EXPLORATION=ROOT/'experiments/2026-12-01_s3-exploration'




def q2_submission():
 """相手Q2の提出用ZIP：Q2実ZIP7の合格（analysis.json）と、そのZIPのSHA・bytesを確かめてから使う。"""
 actual=read(Q2_ACTUAL);a=read(Q2ZIP7/'analysis.json');assert a['verdict']=='actual_ZIP7_passed' and a['actual_zip']['sha256']==actual['zip_sha256']
 path=Q2ZIP7/actual['name'];assert sha(path)==actual['zip_sha256'] and path.stat().st_size==actual['bytes']
 return actual,path


def template(name):
 t=ast.parse((BASE/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def candidate_members():
 p1=read(Q2SRC/'candidate_manifest.json');w=read(S3SRC/'candidate_manifest.json')
 assert read(Q2SRC/'local_checks.json')['status']=='passed' and read(S3SRC/'local_checks.json')['status']=='passed'
 assert p1['base_members_sha256']==w['base_members_sha256'] and p1['base_zip_sha256']==w['base_zip_sha256']
 arms={'Q2':dict(strikers=1,flags=dict(p1['arms']['Q2']['flags'],ESCORT_RANGE_BY_ALTITUDE=None,STRIKER_HOLD_ALTITUDE_M=None),zip=Q2SRC/'Q2_candidate.zip',info=p1['arms']['Q2']),
       'S3':dict(strikers=1,flags=w['arms']['S3']['flags'],zip=S3SRC/'S3_candidate.zip',info=w['arms']['S3'])}
 return arms,p1


def freeze():
 """Q2とS3の候補ZIPを読み、共通のagent本体・s1/p1/w1/d2/n1/w2/q1/l1/l2/e1/q2_reference、腕ごとのファイルを s3_source.zip へ固定する。"""
 assert read(HERE/'s3_seed_binding.json')['status']=='audited_reserved'
 arms,s1=candidate_members();files={};arm_files={}
 for arm,a in arms.items():
  assert sha(a['zip'])==a['info']['sha256']
  with zipfile.ZipFile(a['zip']) as zz:
   m={n:zz.read(n) for n in zz.namelist()};assert {n:hashlib.sha256(b).hexdigest() for n,b in m.items()}==a['info']['members_sha256']
  for n in SHARED:assert files.setdefault('agent/'+n,m[n])==m[n],(arm,n)
  own=[n for n in m if n not in s1['base_members_sha256'] and n not in SHARED]
  assert sorted(own)==OWN_FILES[arm],(arm,own)
  for n in own:files['arms/'+arm+'/'+n]=m[n]
  arm_files[arm]=sorted(own)
 # 土台Q2は提出用ZIPと同じ26ファイル
 actual,_=q2_submission();assert actual['members_sha256']==arms['Q2']['info']['members_sha256']
 target=HERE/'s3_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(files.items()):
   zi=zipfile.ZipInfo(name,date_time=(2026,12,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'s3_helpers.zip';assert not helpers.exists()
 with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 g1=read(PARENT/'source_manifest.json')['G1']
 S3=dict(status='S3_and_Q2_candidates_embedded_in_Notebook',sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
  candidate=dict(arms={a:dict(strikers=v['strikers'],flags=v['flags'],members_sha256=v['info']['members_sha256'],zip_sha256=v['info']['sha256'],arm_files=arm_files[a]) for a,v in arms.items()},
   base_members_sha256=s1['base_members_sha256'],base_zip_sha256=s1['base_zip_sha256']),
  base=g1['base'],origin=['experiments/2026-11-30_q2-source (Q2, arm Q2 = Q2 submission ZIP members)','experiments/2026-12-01_s3-source (S3)'])
 save(HERE/'source_manifest.json',dict(status='fixed_S3_Agent_plus_Notebook_measurement_only',S3=S3,Q2_actual=actual,helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'s3_seed_binding.json')))
 assert sha(target)==sha(EXPLORATION/'s3_source.zip'),'Q2/S3 Agent bytes must equal the exploration/confirmation freeze'
 assert sha(HERE/'s3_seed_binding.json')==sha(EXPLORATION/'s3_seed_binding.json')


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json')
 base=fixed['S3']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
s3_blob=base64.b64decode(S3_B64);assert hashlib.sha256(s3_blob).hexdigest()==FIXED['S3']['sha256']
S3AGENT={};S3ARMS={}
with zipfile.ZipFile(BytesIO(s3_blob)) as z:
 assert set(z.namelist())==set(FIXED['S3']['members']) and len(z.namelist())==len(FIXED['S3']['members'])
 for n,h in FIXED['S3']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  parts=n.split('/')
  if parts[0]=='agent':S3AGENT[parts[1]]=b
  else:S3ARMS.setdefault(parts[1],{})[parts[2]]=b
save(OUT/'fixed_S3_Source_binding.json',FIXED)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 if any(c['opponent']=='C0' for c in job['cards']):assert 'c0_reference.py' in fixed['helpers_members'],'C0 install helper must be frozen before POST'
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
import io
candidate=FIXED['S3']['candidate']
def make_actual(members):
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
  for name,data in sorted(members.items()):
   assert name and '/' not in name and name not in ('.','..')
   info=zipfile.ZipInfo(name,date_time=tuple(ACTUAL['date_time']));info.create_system=3
   info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
 return output.getvalue()
def assemble(arm,target):
 assert arm in ('Q2','S3')
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/'BaseR0',target)
 for n,b in S3AGENT.items():(target/n).write_bytes(b)
 assert sorted(S3ARMS[arm])==candidate['arms'][arm]['arm_files']
 for n,b in S3ARMS[arm].items():(target/n).write_bytes(b)
 pins=candidate['arms'][arm]['members_sha256']
 assert {p.name for p in target.iterdir() if p.is_file()}==set(pins) and all(p.is_file() for p in target.iterdir())
 for n,h in pins.items():assert sha(target/n)==h,n
 return pins
def project(arm):
 # 実ZIP7：S3の27ファイルを組み、提出用ZIPのbytesをHostと同じ手順で作ってSHA一致を確認し、そのZIPを展開したAgentだけで対戦する
 assert arm=='S3' and JOB['phase']=='actual_ZIP'
 build=REPO/'S3Build';pins=assemble('S3',build);assert pins==ACTUAL['members_sha256']
 data=make_actual({p.name:p.read_bytes() for p in build.iterdir() if p.is_file()});shutil.rmtree(build)
 assert hashlib.sha256(data).hexdigest()==ACTUAL['zip_sha256'] and len(data)==ACTUAL['bytes'] and len(data)<64*1024**2
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 target.mkdir();actual=REPO/'actual_submission.zip';actual.write_bytes(data)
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
 assert card['opponent'] in ('H4','BenchMark','C0')
 return opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
"""
 first=first[:start]+projection+first[end:]
 third=template('THIRD').replace("project(card['variant']);dest=","began=time.monotonic();project(card['variant']);op_module=select_opponent(card);dest=")
 third=third.replace("native_worker.py","s1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'s1_check.py'),str(dest)],dest/'s1_check.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 actual=read(S3_ACTUAL);assert sha(HERE/actual['name'])==actual['zip_sha256'] and (HERE/actual['name']).stat().st_size==actual['bytes'] and actual['members_sha256']==fixed['S3']['candidate']['arms']['S3']['members_sha256']
 payload=dict(JOB=job,ACTUAL=actual,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),HELPER_B64=base64.b64encode((HERE/'s3_helpers.zip').read_bytes()).decode(),S3_B64=base64.b64encode((HERE/'s3_source.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id=PREFIX.replace('_','-')+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze();print('frozen')
