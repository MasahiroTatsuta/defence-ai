"""V3（experiments/2026-12-05_v3-design/design.md 3〜4章）：4腕（L2・G2H〈提出ZIP〉、T1・L1H〈候補ZIP〉）を、配布BenchMarkの args.json だけを Random にした相手BMR（V1と同じbytes）と、
V1と同じNotebook・計測（s1_worker・d1_replay・check_result）に、G2探索と同じ規則の全行再計算（s1_check → l2_verify／g2_verify／t1_verify）を足して対戦させる。新Source kernelのPOSTはしない。
腕は Kaggle側で R0の13ファイル（Source531から検証済みで展開）に各腕の追加・変更ファイルを足して組み、全memberのSHAを照合する。
提出ZIPの2腕（L2・G2H）は、提出ZIPと同じ手順（無圧縮・名前順・固定時刻）でZIPを作り直し、提出ZIPのSHAと一致することをjobの初めに確かめる。
freeze（python3 -B build.py）は1回だけ行う。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
S3E=ROOT/'experiments/2026-12-01_s3-exploration'
DIST=ROOT/'zip_data/simulator_dist_v1.2.0.zip'
ARMS=('L2','G2H','T1','L1H')
OPPONENTS=('BMR',)
SOURCES={
 'L2':dict(path='submissions/learnerr0_l2_v120_20261128_experimental.zip',zip7='experiments/2026-11-28_l2-zip7',submitted=True),
 'G2H':dict(path='submissions/learnerr0_g2h_v120_20261204_experimental.zip',zip7='experiments/2026-12-04_g2h-zip7',submitted=True),
 'T1':dict(path='experiments/2026-12-05_t1-source/T1_candidate.zip',zip7=None,submitted=False,source_dir='experiments/2026-12-05_t1-source'),
 'L1H':dict(path='experiments/2026-12-03_g2-source/L1H_candidate.zip',zip7=None,submitted=False,source_dir='experiments/2026-12-03_g2-source')}
R0_READY_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
PREFIX='v3s_'


def make_actual(members,date):
 """提出ZIPと同じ手順（無圧縮・名前順・固定時刻・flat）。experiments/2026-12-02_s3-zip7/package_actual.py と同じ。"""
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
  for name,data in sorted(members.items()):
   assert name and '/' not in name and name not in ('.','..')
   info=zipfile.ZipInfo(name,date_time=tuple(date));info.create_system=3
   info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
 return output.getvalue()


def template(name):
 t=ast.parse((BASE/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def arm_zip_sha(arm):
 s=SOURCES[arm]
 if arm=='R0':return R0_READY_SHA
 if s['zip7']:
  a=read(ROOT/s['zip7']/'analysis.json');z=read(ROOT/s['zip7']/'actual_zip.json')
  assert a['verdict']=='actual_ZIP7_passed' and a['actual_zip']['sha256']==z['zip_sha256'];return z['zip_sha256']
 # 候補ZIP（T1・L1H）：作成した source dir の manifest と、手元検査（adapter の local_checks、Host検査器の verify_checks）の合格
 d=ROOT/s['source_dir'];m=read(d/'candidate_manifest.json')
 assert read(d/'local_checks.json')['status']=='passed' and read(d/'verify_checks.json')['status']=='passed',arm
 return m['arms'][arm]['sha256']


def opponent_files():
 """配布v1.2.0のBenchMark 3ファイル（Source531のbindingと同じSHA）から、BMR・BMAで書き換えるbytesを作る"""
 base=read(S3E/'source_manifest.json')['S3']['base']['spec']['bindings']['opponents']['BenchMark']['members_sha256']
 with zipfile.ZipFile(DIST) as z:files={n:z.read('Agents/BenchMark/'+n) for n in base}
 assert {n:hashlib.sha256(b).hexdigest() for n,b in files.items()}==base
 args=files['args.json'].decode();assert args.count('"Fixed"')==1
 config=files['config.json'].decode();old='"dPrioritizedAdvance":-1,';assert config.count(old)==2 and config.index(old)<config.index('"Random"')
 bma=config.replace(old,'"dPrioritizedAdvance":2.0,',1);assert json.loads(bma)['Fixed']['dPrioritizedAdvance']==2.0 and json.loads(bma)['Random']==json.loads(config)['Random']
 assert {k:v for k,v in json.loads(bma)['Fixed'].items() if k!='dPrioritizedAdvance'}=={k:v for k,v in json.loads(config)['Fixed'].items() if k!='dPrioritizedAdvance'}
 bmr=args.replace('"Fixed"','"Random"');assert json.loads(bmr)=={'type':'Random'}
 over={'BMR':{'args.json':bmr.encode()}}   # V3はBMRだけ（V1の BMR と同じbytes）
 return dict(base_members_sha256=base,overrides={o:{n:dict(sha256=hashlib.sha256(b).hexdigest(),b64=base64.b64encode(b).decode()) for n,b in v.items()} for o,v in over.items()},
  members_sha256={o:{n:(hashlib.sha256(over[o][n]).hexdigest() if n in over[o] else h) for n,h in base.items()} for o in OPPONENTS})


def arm_members():
 r0=read(S3E/'source_manifest.json')['S3']['candidate']['base_members_sha256']
 out={}
 for arm in ARMS:
  p=ROOT/SOURCES[arm]['path'];assert sha(p)==arm_zip_sha(arm),arm
  with zipfile.ZipFile(p) as z:
   m={n:z.read(n) for n in z.namelist()};date=list(z.infolist()[0].date_time)
  pins={n:hashlib.sha256(b).hexdigest() for n,b in m.items()}
  assert all(n in pins for n in r0),arm  # 各腕はR0の13ファイルを含む（R8ContestPyAgentSample01.py は腕で置き換わる）
  own={n:b for n,b in m.items() if r0.get(n)!=pins[n]}
  if arm=='R0':assert pins==r0 and not own
  else:assert 'R8ContestPyAgentSample01.py' in own and 's1_adapter.py' in own and 's1_arm.py' in own
  if SOURCES[arm]['submitted']:assert hashlib.sha256(make_actual(m,date)).hexdigest()==sha(p),arm  # 提出ZIPの手順で同じbytesになる
  out[arm]=dict(members_sha256=pins,own=own,date_time=date,zip_sha256=sha(p),submitted=SOURCES[arm]['submitted'],source=SOURCES[arm]['path'])
 return out


def arm_flags(own):
 t=ast.parse(own['s1_arm.py'].decode());return {n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)}


def freeze():
 assert read(HERE/'v3_seed_binding.json')['status']=='audited_reserved'
 arms=arm_members();files={}
 for arm,a in arms.items():
  for n,b in a['own'].items():files['arms/'+arm+'/'+n]=b
 # V3の4腕はすべてS1を持つので、R0腕の合法入力のsnapshot用の S1Code は置かない（Notebookの S1Code は空のpackageのまま）
 target=HERE/'v3_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(files.items()):
   zi=zipfile.ZipInfo(name,date_time=(2026,12,3,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'v3_helpers.zip';assert not helpers.exists()
 with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 base=read(S3E/'source_manifest.json')['S3']['base']
 save(HERE/'v3_opponents.json',opponent_files())
 save(HERE/'source_manifest.json',dict(status='fixed_V3_arms_and_opponent_Notebook_measurement_with_rule_check',
  V3=dict(sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
   arms={a:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),date_time=v['date_time'],zip_sha256=v['zip_sha256'],submitted=v['submitted'],source=v['source'],
     flags=arm_flags(v['own']),strikers=arm_flags(v['own'])['STRIKERS']) for a,v in arms.items()},
   base=base,base_members_sha256=read(S3E/'source_manifest.json')['S3']['candidate']['base_members_sha256']),
  opponents_SHA256=sha(HERE/'v3_opponents.json'),helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'v3_seed_binding.json'),
  judge=dict(path='experiments/2026-12-05_v3-design/judge.py',SHA256=sha(ROOT/'experiments/2026-12-05_v3-design/judge.py')),
  design=dict(path='experiments/2026-12-05_v3-design/design.md',SHA256=sha(ROOT/'experiments/2026-12-05_v3-design/design.md'))))


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json');opp=read(HERE/'v3_opponents.json');assert sha(HERE/'v3_opponents.json')==fixed['opponents_SHA256']
 base=fixed['V3']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
v1_blob=base64.b64decode(V3_B64);assert hashlib.sha256(v1_blob).hexdigest()==FIXED['V3']['sha256']
V1ARMS={};S1CODE=REPO/'S1Code';S1CODE.mkdir();(S1CODE/'__init__.py').write_text('')
with zipfile.ZipFile(BytesIO(v1_blob)) as z:
 assert set(z.namelist())==set(FIXED['V3']['members']) and len(z.namelist())==len(FIXED['V3']['members'])
 for n,h in FIXED['V3']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  parts=n.split('/')
  if parts[0]=='arms':V1ARMS.setdefault(parts[1],{})[parts[2]]=b
  else:assert parts[0]=='s1code' and len(parts)==2;(S1CODE/parts[1]).write_bytes(b)
save(OUT/'fixed_V3_Source_binding.json',FIXED);save(OUT/'v3_opponents.json',OPPONENTS_SPEC)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
import io
arms=FIXED['V3']['arms']
def make_actual(members,date):
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
  for name,data in sorted(members.items()):
   assert name and '/' not in name and name not in ('.','..')
   info=zipfile.ZipInfo(name,date_time=tuple(date));info.create_system=3
   info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
 return output.getvalue()
def assemble(arm,target):
 assert arm in arms
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/'BaseR0',target)
 own=V1ARMS.get(arm,{});assert sorted(own)==arms[arm]['own_files']
 for n,b in own.items():(target/n).write_bytes(b)
 pins=arms[arm]['members_sha256']
 assert {p.name for p in target.iterdir() if p.is_file()}==set(pins) and all(p.is_file() for p in target.iterdir())
 for n,h in pins.items():assert sha(target/n)==h,n
 return pins
def project(arm):return assemble(arm,REPO/'SubmissionAgent')
# 提出ZIPの2腕（L2・G2H）は提出ZIPと同じbytesになることを、jobの初めに確かめる（T1・L1Hは候補ZIPのmemberで照合）
bindings={}
for arm,a in arms.items():
 build=REPO/'ArmBuild';pins=assemble(arm,build)
 data=make_actual({p.name:p.read_bytes() for p in build.iterdir() if p.is_file()},a['date_time']);shutil.rmtree(build)
 same=hashlib.sha256(data).hexdigest()==a['zip_sha256']
 if a['submitted']:assert same,arm
 bindings[arm]=dict(members_sha256=pins,submitted=a['submitted'],zip_sha256=a['zip_sha256'],rebuilt_zip_sha256=hashlib.sha256(data).hexdigest(),rebuilt_equals_submitted_zip=same)
save(OUT/'arm_bindings.json',dict(status='arms_assembled_and_bound',arms=bindings,zip_copied_to_output=False))
def select_opponent(card):
 # 配布BenchMark（Source531のbindingどおりのSHA）を土台に、BMR・BMAは設定ファイルだけを固定bytesへ置き換える
 module=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,'BenchMark');assert module=='Agents/BenchMark'
 o=card['opponent'];assert o in OPPONENTS_SPEC['members_sha256']
 for n,h in OPPONENTS_SPEC['base_members_sha256'].items():assert sha(REPO/module/n)==h,n
 if o=='BMF':return module
 target=REPO/'OpponentAgent'
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/module,target)
 for n,v in OPPONENTS_SPEC['overrides'][o].items():(target/n).write_bytes(base64.b64decode(v['b64']))
 assert {p.name for p in target.iterdir() if p.is_file()}==set(OPPONENTS_SPEC['members_sha256'][o])
 for n,h in OPPONENTS_SPEC['members_sha256'][o].items():assert sha(target/n)==h,(o,n)
 return 'OpponentAgent'
"""
 first=first[:start]+projection+first[end:]
 third=template('THIRD').replace("project(card['variant']);dest=","began=time.monotonic();project(card['variant']);op_module=select_opponent(card);dest=")
 third=third.replace("native_worker.py","s1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'s1_check.py'),str(dest)],dest/'s1_check.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 assert third.count('op_module')==2 and 's1_worker.py' in third and 'd1_replay.py' in third and 's1_check.py' in third and 'timing.json' in third
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,OPPONENTS_SPEC=opp,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),
  HELPER_B64=base64.b64encode((HERE/'v3_helpers.zip').read_bytes()).decode(),V3_B64=base64.b64encode((HERE/'v3_source.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id=PREFIX.replace('_','-')+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze();print('frozen')
