"""EVF 探索・独立追試（experiments/2026-12-05_evf-design/design.md 2〜4章）：EVL探索の固定の判定で決めた組（pair.py：土台 EVL・候補 EVF か、土台 L2・候補 LF）を、
速攻型の相手（V2の HS3・HK2 と同じmember）・BMR（配布BenchMarkの args.json だけを Random、V1・V3と同じbytes）・B26・A25・土台（H）と、
EVL探索（experiments/2026-12-05_ev1-exploration）と同じNotebook・計測（s1_worker・d1_replay・check_result）と
規則の全行再計算（s1_check → deploy の行は L2・LF が l2_verify、EVL・EVF が ev1_verify → l2_verify のL2、control の行は EVF・LF が evf_verify）で対戦させる。
新Source kernelのPOSTはしない。組は freeze で pair.json に固定し、以後はそれを読む（source_manifest の EVF.pair と一致）。
腕・相手は Kaggle側で R0の13ファイル（Source531から検証済みで展開）に追加・変更ファイルを足して組み、全memberのSHAを照合する（BMRは配布BenchMarkの設定ファイルの置き換え）。
提出ZIPの L2 は、提出ZIPと同じ手順でZIPを作り直し、提出ZIPのSHAと一致することをjobの初めに確かめる。
試合ごとに、組んだ相手のmemberのSHAを opponent_binding.json に残す（Hostが照合）。freeze（python3 -B build.py）は探索dirで1回だけ行い、独立追試dirはその bytes を複製して使う。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
S3E=ROOT/'experiments/2026-12-01_s3-exploration'
V2=ROOT/'experiments/2026-12-03_v2-screen'
from stage import PHASE
import pair as pair_rule
DIST=ROOT/'zip_data/simulator_dist_v1.2.0.zip'
PAIR_FILE=HERE/'pair.json'   # freeze で固定した組（土台・候補。BASE はテンプレートのdirなので別名）
HUNTERS=('HS3','HK2')
OPPONENTS=('BMR',)   # 配布BenchMarkの設定ファイルの置き換えで作る相手（V3と同じ）
SLOW=('B26','A25')
SOURCES={
 'L2':dict(path='submissions/learnerr0_l2_v120_20261128_experimental.zip',zip7='experiments/2026-11-28_l2-zip7',submitted=True),
 'EVL':dict(path='experiments/2026-12-05_ev1-source/EVL_candidate.zip',zip7=None,submitted=False,source_dir='experiments/2026-12-05_ev1-source'),
 'EVF':dict(path='experiments/2026-12-05_evf-source/EVF_candidate.zip',zip7=None,submitted=False,source_dir='experiments/2026-12-05_evf-source'),
 'LF':dict(path='experiments/2026-12-05_evf-source/LF_candidate.zip',zip7=None,submitted=False,source_dir='experiments/2026-12-05_evf-source')}
# 候補と土台の member の違い（候補ZIPの作り方 evf-source の package.py の想定どおり）
DIFFERS={('EVL','EVF'):['R8ContestPyAgentSample01.py','evf_reference.py','s1_adapter.py','s1_arm.py'],
 ('L2','LF'):['R8ContestPyAgentSample01.py','e1_reference.py','ev1_reference.py','evf_reference.py','g2_reference.py','q2_reference.py','s1_adapter.py','s1_arm.py','s3_reference.py','t1_reference.py']}
R0_READY_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
PREFIX={'exploration':'evfe_','confirmation':'evfc_'}[PHASE]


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
 # 候補ZIP（EVL・EVF・LF）：作成した source dir の manifest と、手元検査（adapter の local_checks・L2土台との照合 l2_base_checks、Host検査器の verify_checks）の合格
 d=ROOT/s['source_dir'];m=read(d/'candidate_manifest.json')
 assert read(d/'local_checks.json')['status']=='passed' and read(d/'l2_base_checks.json')['status']=='passed' and read(d/'verify_checks.json')['status']=='passed',arm
 return m['arms'][arm]['sha256']


def opponent_files():
 """配布v1.2.0のBenchMark 3ファイル（Source531のbindingと同じSHA）から、BMRで書き換えるbytesを作る（V1・V3と同じ）"""
 base=read(S3E/'source_manifest.json')['S3']['base']['spec']['bindings']['opponents']['BenchMark']['members_sha256']
 with zipfile.ZipFile(DIST) as z:files={n:z.read('Agents/BenchMark/'+n) for n in base}
 assert {n:hashlib.sha256(b).hexdigest() for n,b in files.items()}==base
 args=files['args.json'].decode();assert args.count('"Fixed"')==1
 config=files['config.json'].decode();old='"dPrioritizedAdvance":-1,';assert config.count(old)==2 and config.index(old)<config.index('"Random"')
 bma=config.replace(old,'"dPrioritizedAdvance":2.0,',1);assert json.loads(bma)['Fixed']['dPrioritizedAdvance']==2.0 and json.loads(bma)['Random']==json.loads(config)['Random']
 assert {k:v for k,v in json.loads(bma)['Fixed'].items() if k!='dPrioritizedAdvance'}=={k:v for k,v in json.loads(config)['Fixed'].items() if k!='dPrioritizedAdvance'}
 bmr=args.replace('"Fixed"','"Random"');assert json.loads(bmr)=={'type':'Random'}
 over={'BMR':{'args.json':bmr.encode()}}   # BMRだけ（V1・V3の BMR と同じbytes）
 return dict(base_members_sha256=base,overrides={o:{n:dict(sha256=hashlib.sha256(b).hexdigest(),b64=base64.b64encode(b).decode()) for n,b in v.items()} for o,v in over.items()},
  members_sha256={o:{n:(hashlib.sha256(over[o][n]).hexdigest() if n in over[o] else h) for n,h in base.items()} for o in OPPONENTS})


def arm_members(arm_names):
 r0=read(S3E/'source_manifest.json')['S3']['candidate']['base_members_sha256']
 out={}
 for arm in arm_names:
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


def v2_own(prefix):
 """V2の凍結 v2_source.zip から、相手の追加・変更ファイル（R0の13ファイルとの差）を読む（G2探索の build.py と同じ）。"""
 man=read(V2/'source_manifest.json')['V2'];assert sha(V2/'v2_source.zip')==man['sha256']
 with zipfile.ZipFile(V2/'v2_source.zip') as z:
  out={n.split('/')[2]:z.read(n) for n in z.namelist() if n.startswith(prefix)}
 for n,b in out.items():assert hashlib.sha256(b).hexdigest()==man['members'][prefix+n],n
 return out


def hunters():
 v2=read(V2/'source_manifest.json')['V2']
 out={o:dict(members_sha256=v2['opponents'][o]['members_sha256'],own=v2_own('opponents/'+o+'/'),source='V2 opponent '+o+': '+v2['opponents'][o]['source'],
             zip_sha256=v2['opponents'][o]['zip_sha256']) for o in HUNTERS}
 for o,h in out.items():assert sorted(h['own'])==v2['opponents'][o]['own_files']
 assert v2['base_members_sha256']==read(S3E/'source_manifest.json')['S3']['candidate']['base_members_sha256']
 return out


def arm_flags(own):
 t=ast.parse(own['s1_arm.py'].decode());return {n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)}


def freeze():
 assert read(HERE/'evf_seed_binding.json')['status']=='audited_reserved'
 pr=pair_rule.decide();BASE_ARM,CAND_ARM=pr['base'],pr['cand']
 assert not PAIR_FILE.exists();save(PAIR_FILE,pr)
 arms=arm_members((BASE_ARM,CAND_ARM));hs=hunters();files={}
 # 候補と土台の違いは、候補ZIPの作り方（evf-source の package.py）の想定どおり
 differs=sorted(n for n in arms[CAND_ARM]['members_sha256'] if arms[CAND_ARM]['members_sha256'][n]!=arms[BASE_ARM]['members_sha256'].get(n))
 assert differs==DIFFERS[(BASE_ARM,CAND_ARM)],differs
 for arm,a in arms.items():
  for n,b in a['own'].items():files['arms/'+arm+'/'+n]=b
 for o,a in hs.items():
  for n,b in a['own'].items():files['opponents/'+o+'/'+n]=b
 target=HERE/'evf_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(files.items()):
   zi=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'evf_helpers.zip';assert not helpers.exists()
 with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 base=read(S3E/'source_manifest.json')['S3']['base']
 save(HERE/'evf_opponents.json',opponent_files())
 save(HERE/'source_manifest.json',dict(status='fixed_EVF_arms_and_opponents_Notebook_measurement_with_rule_check',
  EVF=dict(pair=dict(base=BASE_ARM,cand=CAND_ARM),pair_SHA256=sha(PAIR_FILE),sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
   arms={a:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),date_time=v['date_time'],zip_sha256=v['zip_sha256'],submitted=v['submitted'],source=v['source'],
     flags=arm_flags(v['own']),strikers=arm_flags(v['own'])['STRIKERS']) for a,v in arms.items()},
   opponents={o:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),source=v['source'],zip_sha256=v['zip_sha256'],flags=arm_flags(v['own'])) for o,v in hs.items()},
   base=base,base_members_sha256=read(S3E/'source_manifest.json')['S3']['candidate']['base_members_sha256']),
  opponents_SHA256=sha(HERE/'evf_opponents.json'),helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'evf_seed_binding.json'),
  judge=dict(path='experiments/2026-12-05_evf-design/judge.py',SHA256=sha(ROOT/'experiments/2026-12-05_evf-design/judge.py')),
  design=dict(path='experiments/2026-12-05_evf-design/design.md',SHA256=sha(ROOT/'experiments/2026-12-05_evf-design/design.md'))))


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json');opp=read(HERE/'evf_opponents.json');assert sha(HERE/'evf_opponents.json')==fixed['opponents_SHA256']
 assert read(PAIR_FILE)['base']==fixed['EVF']['pair']['base'] and read(PAIR_FILE)['cand']==fixed['EVF']['pair']['cand'] and sha(PAIR_FILE)==fixed['EVF']['pair_SHA256']
 base=fixed['EVF']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
evf_blob=base64.b64decode(EVF_B64);assert hashlib.sha256(evf_blob).hexdigest()==FIXED['EVF']['sha256']
EVFARMS={};EVFOPPS={};S1CODE=REPO/'S1Code';S1CODE.mkdir();(S1CODE/'__init__.py').write_text('')
with zipfile.ZipFile(BytesIO(evf_blob)) as z:
 assert set(z.namelist())==set(FIXED['EVF']['members']) and len(z.namelist())==len(FIXED['EVF']['members'])
 for n,h in FIXED['EVF']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  parts=n.split('/');assert len(parts)==3 and parts[0] in ('arms','opponents')
  (EVFARMS if parts[0]=='arms' else EVFOPPS).setdefault(parts[1],{})[parts[2]]=b
save(OUT/'fixed_EVF_Source_binding.json',FIXED);save(OUT/'evf_opponents.json',OPPONENTS_SPEC)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
import io
arms=FIXED['EVF']['arms'];hunters=FIXED['EVF']['opponents'];PAIR=FIXED['EVF']['pair']
def make_actual(members,date):
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
  for name,data in sorted(members.items()):
   assert name and '/' not in name and name not in ('.','..')
   info=zipfile.ZipInfo(name,date_time=tuple(date));info.create_system=3
   info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
 return output.getvalue()
def build(own,expected_own,pins,target):
 # R0の13ファイル（BaseR0）＋追加・変更ファイル。全memberのSHAを照合
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/'BaseR0',target)
 assert sorted(own)==expected_own
 for n,b in own.items():(target/n).write_bytes(b)
 assert {p.name for p in target.iterdir() if p.is_file()}==set(pins) and all(p.is_file() for p in target.iterdir())
 for n,h in pins.items():assert sha(target/n)==h,n
 return pins
def assemble(arm,target):
 assert arm in arms
 return build(EVFARMS.get(arm,{}),arms[arm]['own_files'],arms[arm]['members_sha256'],target)
def project(arm):return assemble(arm,REPO/'SubmissionAgent')
# 提出ZIPの L2 は提出ZIPと同じbytesになることを、jobの初めに確かめる（EVL・EVF・LF は候補ZIPのmemberで照合）
bindings={}
for arm,a in arms.items():
 tmp=REPO/'ArmBuild';pins=assemble(arm,tmp)
 data=make_actual({p.name:p.read_bytes() for p in tmp.iterdir() if p.is_file()},a['date_time']);shutil.rmtree(tmp)
 same=hashlib.sha256(data).hexdigest()==a['zip_sha256']
 if a['submitted']:assert same,arm
 bindings[arm]=dict(members_sha256=pins,submitted=a['submitted'],zip_sha256=a['zip_sha256'],rebuilt_zip_sha256=hashlib.sha256(data).hexdigest(),rebuilt_equals_submitted_zip=same)
save(OUT/'arm_bindings.json',dict(status='arms_and_opponents_assembled_and_bound',arms=bindings,zip_copied_to_output=False))
LAST_OPPONENT=None
def select_opponent(card):
 # 相手：B26・A25（S3探索と同じ projection）、速攻型 HS3・HK2（V2と同じ member）、BMR（配布BenchMarkの設定ファイルの置き換え、V3と同じ）、
 # H（候補対土台、土台を相手として組む）
 global LAST_OPPONENT
 o=card['opponent']
 if o in ('B26','A25'):
  module=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,o)
  LAST_OPPONENT=dict(opponent=o,members_sha256=SPEC['bindings']['opponents'][o]['members_sha256'])
  return module
 target=REPO/'OpponentAgent'
 if o in hunters:
  pins=build(EVFOPPS[o],hunters[o]['own_files'],hunters[o]['members_sha256'],target)
 elif o=='BMR':
  module=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,'BenchMark');assert module=='Agents/BenchMark'
  for n,h in OPPONENTS_SPEC['base_members_sha256'].items():assert sha(REPO/module/n)==h,n
  if target.exists():shutil.rmtree(target)
  shutil.copytree(REPO/module,target)
  for n,v in OPPONENTS_SPEC['overrides'][o].items():(target/n).write_bytes(base64.b64decode(v['b64']))
  pins=OPPONENTS_SPEC['members_sha256'][o]
  assert {p.name for p in target.iterdir() if p.is_file()}==set(pins)
  for n,h in pins.items():assert sha(target/n)==h,(o,n)
 else:
  assert o==PAIR['base'] and card['variant']==PAIR['cand'] and card['block']=='H'
  pins=assemble(o,target)
 LAST_OPPONENT=dict(opponent=o,members_sha256=pins)
 return 'OpponentAgent'
"""
 first=first[:start]+projection+first[end:]
 third=template('THIRD').replace("project(card['variant']);dest=","began=time.monotonic();project(card['variant']);op_module=select_opponent(card);dest=")
 third=third.replace("save(dest/'card.json',card)","save(dest/'card.json',card);save(dest/'opponent_binding.json',LAST_OPPONENT)")
 third=third.replace("native_worker.py","s1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'s1_check.py'),str(dest)],dest/'s1_check.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 assert third.count('op_module')==2 and 's1_worker.py' in third and 'd1_replay.py' in third and 's1_check.py' in third and 'timing.json' in third and 'opponent_binding.json' in third
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,OPPONENTS_SPEC=opp,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),
  HELPER_B64=base64.b64encode((HERE/'evf_helpers.zip').read_bytes()).decode(),EVF_B64=base64.b64encode((HERE/'evf_source.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id=PREFIX.replace('_','-')+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze();print('frozen')
