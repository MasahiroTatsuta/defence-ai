"""SPR 実ZIP7（design.md）：LCD 実ZIP7 の dir から候補を SPR に替えたもの。SPR の試験（experiments/2026-12-13_spr-screen）と同じ spr_source.zip（bytes一致を確認）と計測器
（＋C0相手の c0_reference）をNotebookへ埋め込む（新Source kernelのPOSTはしない）。自軍は、提出用ZIP（learnerr0_spr_v120_20261213_candidate.zip、actual_zip.json）を
Kaggle側で同一SHAに再現し、その展開物だけを使う。以下は LCD 実ZIP7 の説明。
LCD 実ZIP7（design.md）：LCD探索・独立追試と同じ spr_source.zip（bytes一致を確認）と計測器（＋C0相手の c0_reference）をNotebookへ埋め込む（新Source kernelのPOSTはしない）。
自軍は、提出用ZIP（learnerr0_lcd_v120_20261213_candidate.zip、actual_zip.json）をKaggle側で同一SHAに再現し、その展開物だけを使う。
相手は R0〜LC の実ZIP7と同じ H4・BenchMark・C0・自己対戦（自己対戦は展開した提出用ZIPの複製）。
freeze は LCD探索（experiments/2026-12-13_lcd-exploration）の build.py と同じ処理（spr_source.zip・spr_opponents.json は探索と bytes一致を照合）、
Notebook は LCD追試の notebook() に、LC実ZIP7（experiments/2026-12-10_lc-zip7）の project（提出用ZIPの再現・展開）と select_opponent（H4・BenchMark・C0・自己対戦）を入れたもの。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
S3E=ROOT/'experiments/2026-12-01_s3-exploration'
V2=ROOT/'experiments/2026-12-03_v2-screen'
from stage import PHASE
DIST=ROOT/'zip_data/simulator_dist_v1.2.0.zip'
ARMS=('LC','SPR')
BASE_ARM,CAND_ARM='LC','SPR'   # 土台・候補（BASE はテンプレートのdirなので別名）
HUNTERS=('HS3','HK2')
OPPONENTS=('BMR',)   # 配布BenchMarkの設定ファイルの置き換えで作る相手（V3と同じ）
SLOW=('B26','A25')
SOURCES={
 'LC':dict(path='submissions/learnerr0_lc_v120_20261210_experimental.zip',zip7='experiments/2026-12-10_lc-zip7',submitted=True),
 'SPR':dict(path='experiments/2026-12-13_spr-source/SPR_candidate.zip',zip7=None,submitted=False,source_dir='experiments/2026-12-13_spr-source')}
R0_READY_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
PREFIX={'actual_ZIP':'ldz_'}[PHASE]
SPR_ACTUAL=HERE/'actual_zip.json'
EXPLORATION=ROOT/'experiments/2026-12-13_spr-screen'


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
 # 候補ZIP（SPR）：作成した source dir の manifest と、手元検査（adapter の local_checks、Host検査器の連鎖の verify_checks）の合格
 d=ROOT/s['source_dir'];m=read(d/'candidate_manifest.json')
 for n in ('local_checks.json','verify_checks.json'):assert read(d/n)['status']=='passed',(arm,n)
 f=m['arms'][arm]['flags'];assert m['arms'][arm]['base']=='LCD' and f['RAID_GUARD'] is True and f['RAID_STRIKER'] is True and f['RAID_STRIKER_DEADLINE_S']==240.0 and f['RAID_STRIKER_CLIMB_DELAY_S']==60.0 and f['SPRINT'] is True,m['arms'][arm]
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
 assert read(HERE/'spr_seed_binding.json')['status']=='audited_reserved'
 arms=arm_members();hs=hunters();files={}
 # 候補と土台の違いは、候補ZIPの作り方（spr-source の package.py：LCD の候補ZIP＋SPR。LC との違いは LCD の4ファイルと追加の spr_reference.py）の想定どおり
 differs=sorted(n for n in arms[CAND_ARM]['members_sha256'] if arms[CAND_ARM]['members_sha256'][n]!=arms[BASE_ARM]['members_sha256'].get(n))
 assert differs==['hg_reference.py','hr_reference.py','s1_adapter.py','s1_arm.py','spr_reference.py'],differs
 for arm,a in arms.items():
  for n,b in a['own'].items():files['arms/'+arm+'/'+n]=b
 for o,a in hs.items():
  for n,b in a['own'].items():files['opponents/'+o+'/'+n]=b
 target=HERE/'spr_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(files.items()):
   zi=zipfile.ZipInfo(name,date_time=(2026,12,13,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'spr_helpers.zip';assert not helpers.exists()
 with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,b in sorted(data.items()):z.writestr(name,b)
 base=read(S3E/'source_manifest.json')['S3']['base']
 save(HERE/'spr_opponents.json',opponent_files())
 save(HERE/'source_manifest.json',dict(status='fixed_SPR_arms_and_opponents_Notebook_measurement_with_rule_check',
  SPR=dict(sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
   arms={a:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),date_time=v['date_time'],zip_sha256=v['zip_sha256'],submitted=v['submitted'],source=v['source'],
     flags=arm_flags(v['own']),strikers=arm_flags(v['own'])['STRIKERS']) for a,v in arms.items()},
   opponents={o:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),source=v['source'],zip_sha256=v['zip_sha256'],flags=arm_flags(v['own'])) for o,v in hs.items()},
   base=base,base_members_sha256=read(S3E/'source_manifest.json')['S3']['candidate']['base_members_sha256']),
  opponents_SHA256=sha(HERE/'spr_opponents.json'),helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,
  helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},seed_binding_SHA256=sha(HERE/'spr_seed_binding.json'),
  judge=dict(path='experiments/2026-12-13_spr-design/judge.py',SHA256=sha(ROOT/'experiments/2026-12-13_spr-design/judge.py')),
  design=dict(path='experiments/2026-12-13_spr-design/design.md',SHA256=sha(ROOT/'experiments/2026-12-13_spr-design/design.md'))))
 # 実ZIP7：Agent・相手の bytes は探索・追試の凍結と同じ（helpers は c0_reference.py を足すので別）
 assert sha(target)==sha(EXPLORATION/'spr_source.zip'),'SPR arms must equal the SPR screen freeze'
 assert sha(HERE/'spr_opponents.json')==sha(EXPLORATION/'spr_opponents.json') and sha(HERE/'spr_seed_binding.json')==sha(EXPLORATION/'spr_seed_binding.json')
 assert 'c0_reference.py' in data


def notebook(job,dest):
 fixed=read(HERE/'source_manifest.json');opp=read(HERE/'spr_opponents.json');assert sha(HERE/'spr_opponents.json')==fixed['opponents_SHA256']
 base=fixed['SPR']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
lc_blob=base64.b64decode(LC_B64);assert hashlib.sha256(lc_blob).hexdigest()==FIXED['SPR']['sha256']
LCARMS={};LCOPPS={};S1CODE=REPO/'S1Code';S1CODE.mkdir();(S1CODE/'__init__.py').write_text('')
with zipfile.ZipFile(BytesIO(lc_blob)) as z:
 assert set(z.namelist())==set(FIXED['SPR']['members']) and len(z.namelist())==len(FIXED['SPR']['members'])
 for n,h in FIXED['SPR']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  parts=n.split('/');assert len(parts)==3 and parts[0] in ('arms','opponents')
  (LCARMS if parts[0]=='arms' else LCOPPS).setdefault(parts[1],{})[parts[2]]=b
save(OUT/'fixed_SPR_Source_binding.json',FIXED);save(OUT/'spr_opponents.json',OPPONENTS_SPEC)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
 if any(c['opponent']=='C0' for c in job['cards']):assert 'c0_reference.py' in fixed['helpers_members'],'C0 install helper must be frozen before POST'
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 projection="""
from projection import opponent
import io
arms=FIXED['SPR']['arms'];hunters=FIXED['SPR']['opponents']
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
 return build(LCARMS.get(arm,{}),arms[arm]['own_files'],arms[arm]['members_sha256'],target)
def project(arm):
 # 実ZIP7：SPRのファイルを組み、提出用ZIPのbytesをHostと同じ手順で作ってSHA一致を確認し、そのZIPを展開したAgentだけで対戦する
 assert arm=='SPR' and JOB['phase']=='actual_ZIP'
 build_dir=REPO/'SPRBuild';pins=assemble('SPR',build_dir);assert pins==ACTUAL['members_sha256']
 data=make_actual({p.name:p.read_bytes() for p in build_dir.iterdir() if p.is_file()},ACTUAL['date_time']);shutil.rmtree(build_dir)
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
# 提出ZIPの LC は提出ZIPと同じbytesになることを、jobの初めに確かめる（SPRは候補ZIPのmemberで照合。試験と同じ）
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
 # 相手：H4・BenchMark・C0（R0〜G2Hの実ZIP7と同じ projection）、自己対戦（展開した提出用ZIPの複製）
 global LAST_OPPONENT
 o=card['opponent']
 if o=='self':
  target=REPO/'OpponentAgent'
  if target.exists():shutil.rmtree(target)
  shutil.copytree(REPO/'SubmissionAgent',target)
  LAST_OPPONENT=dict(opponent=o,members_sha256={p.name:sha(p) for p in target.iterdir() if p.is_file()})
  return 'OpponentAgent'
 assert o in ('H4','BenchMark','C0'),o
 module=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,o)
 LAST_OPPONENT=dict(opponent=o,module=module)
 return module
"""
 first=first[:start]+projection+first[end:]
 third=template('THIRD').replace("project(card['variant']);dest=","began=time.monotonic();project(card['variant']);op_module=select_opponent(card);dest=")
 third=third.replace("save(dest/'card.json',card)","save(dest/'card.json',card);save(dest/'opponent_binding.json',LAST_OPPONENT)")
 third=third.replace("native_worker.py","s1_worker.py").replace("'OpponentAgent'","op_module").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'")
 third=third.replace('  assert sum(',"  run([PY,'-B',str(HELPERS/'s1_check.py'),str(dest)],dest/'s1_check.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=e)\n  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
 third=third.replace('<=8*1024**2','<=4*1024**2')
 assert third.count('op_module')==2 and 's1_worker.py' in third and 'd1_replay.py' in third and 's1_check.py' in third and 'timing.json' in third and 'opponent_binding.json' in third
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 actual=read(SPR_ACTUAL);assert sha(HERE/actual['name'])==actual['zip_sha256'] and (HERE/actual['name']).stat().st_size==actual['bytes'] and actual['members_sha256']==fixed['SPR']['arms']['SPR']['members_sha256']
 payload=dict(JOB=job,ACTUAL=actual,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,OPPONENTS_SPEC=opp,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),
  HELPER_B64=base64.b64encode((HERE/'spr_helpers.zip').read_bytes()).decode(),LC_B64=base64.b64encode((HERE/'spr_source.zip').read_bytes()).decode())
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id=PREFIX.replace('_','-')+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze();print('frozen')
