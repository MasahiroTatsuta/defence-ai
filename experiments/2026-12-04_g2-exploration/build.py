"""G2H 探索・独立追試（experiments/2026-12-03_g2-design/design.md 3〜4章）：土台（S3G か L1、V2の腕と同じmember）と候補（G2H か L1H、g2-source の候補ZIP）を、
速攻型の相手（V2の HS3・HK2 と同じmember）・B26・A25・土台（H）と、S3探索・V2と同じNotebook・計測（s1_worker・d1_replay・check_result）と
規則の全行再計算（s1_check → g2_verify）で対戦させる。新Source kernelのPOSTはしない。
腕・相手は Kaggle側で R0の13ファイル（Source531から検証済みで展開）に追加・変更ファイルを足して組み、全memberのSHAを照合する。
土台・候補・速攻型の相手の組は g2_config.json（V2の判定から design.md 3章の規則で決めたもの）で固定する。
試合ごとに、組んだ相手のmemberのSHAを opponent_binding.json に残す（Hostが照合）。freeze（python3 -B build.py）は探索dirで1回だけ行い、独立追試dirはその bytes を複製して使う。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
S3E=ROOT/'experiments/2026-12-01_s3-exploration'
V2=ROOT/'experiments/2026-12-03_v2-screen'
G2SRC=ROOT/'experiments/2026-12-03_g2-source'
from stage import PHASE
PREFIX={'exploration':'g2e_','confirmation':'g2c_'}[PHASE]
PAIRS={'S3G':'G2H','L1':'L1H'}
SLOW=('B26','A25')


def config():
    c=read(HERE/'g2_config.json')
    assert c['status']=='decided_from_V2' and PAIRS[c['base']]==c['cand'] and tuple(c['hunters']) in (('HS3','HK2'),('HS3',),('HK2',))
    assert sha(V2/'analysis.json')==c['V2_analysis_SHA256']
    return c


def make_actual(members,date):
    """提出ZIPと同じ手順（無圧縮・名前順・固定時刻・flat）。V2の build.py と同じ。"""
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


def v2_own(prefix):
    """V2の凍結 v2_source.zip から、腕・相手の追加・変更ファイル（R0の13ファイルとの差）を読む。"""
    man=read(V2/'source_manifest.json')['V2'];assert sha(V2/'v2_source.zip')==man['sha256']
    with zipfile.ZipFile(V2/'v2_source.zip') as z:
        out={n.split('/')[2]:z.read(n) for n in z.namelist() if n.startswith(prefix)}
    for n,b in out.items():assert hashlib.sha256(b).hexdigest()==man['members'][prefix+n],n
    return out


def arm_flags(own):
    t=ast.parse(own['s1_arm.py'].decode());return {n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)}


def arms_and_opponents(cfg):
    v2=read(V2/'source_manifest.json')['V2'];r0=v2['base_members_sha256']
    # 土台：V2の腕と同じmember（S3G＝S3の提出ZIPの s1_arm.py の GUARD_AFTER_S だけ0.0、L1＝L1の候補ZIP）
    b=cfg['base'];base=dict(members_sha256=v2['arms'][b]['members_sha256'],own=v2_own('arms/'+b+'/'),date_time=v2['arms'][b]['date_time'],
                            zip_sha256=v2['arms'][b]['zip_sha256'],source='V2 arm '+b+': '+v2['arms'][b]['source'])
    assert sorted(base['own'])==v2['arms'][b]['own_files']
    # 候補：g2-source の候補ZIP（手元検査・Host検査器の検査に合格したもの）
    man=read(G2SRC/'candidate_manifest.json');assert read(G2SRC/'local_checks.json')['status']=='passed' and read(G2SRC/'verify_checks.json')['status']=='passed'
    c=cfg['cand'];p=G2SRC/(c+'_candidate.zip');assert sha(p)==man['arms'][c]['sha256']
    with zipfile.ZipFile(p) as z:m={n:z.read(n) for n in z.namelist()}
    pins={n:hashlib.sha256(x).hexdigest() for n,x in m.items()};assert pins==man['arms'][c]['members_sha256']
    assert all(n in pins for n in r0)
    cand=dict(members_sha256=pins,own={n:x for n,x in m.items() if r0.get(n)!=pins[n]},date_time=[2026,12,3,0,0,0],zip_sha256=sha(p),source=str(p.relative_to(ROOT)))
    # 候補と土台の違いは、候補ZIPの作り方（package.py）の想定どおり
    differs=sorted(n for n in pins if pins[n]!=base['members_sha256'].get(n))
    want={'G2H':['g2_reference.py','s1_adapter.py','s1_arm.py'],'L1H':['e1_reference.py','g2_reference.py','l2_reference.py','q2_reference.py','s1_adapter.py','s1_arm.py','s3_reference.py']}[c]
    assert differs==want,(c,differs)
    hunters={o:dict(members_sha256=v2['opponents'][o]['members_sha256'],own=v2_own('opponents/'+o+'/'),source='V2 opponent '+o+': '+v2['opponents'][o]['source'],
                    zip_sha256=v2['opponents'][o]['zip_sha256']) for o in cfg['hunters']}
    for o,h in hunters.items():assert sorted(h['own'])==v2['opponents'][o]['own_files']
    return {b:base,c:cand},hunters,v2


def freeze():
    assert read(HERE/'g2_seed_binding.json')['status']=='audited_reserved'
    cfg=config();arms,hunters,v2=arms_and_opponents(cfg);files={}
    for arm,a in arms.items():
        for n,b in a['own'].items():files['arms/'+arm+'/'+n]=b
    for o,a in hunters.items():
        for n,b in a['own'].items():files['opponents/'+o+'/'+n]=b
    target=HERE/'g2_source.zip';assert not target.exists()
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(files.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,4,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
    data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')};helpers=HERE/'g2_helpers.zip';assert not helpers.exists()
    with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):z.writestr(name,b)
    base=read(S3E/'source_manifest.json')['S3']['base']
    save(HERE/'source_manifest.json',dict(status='fixed_G2_arms_and_opponents_Notebook_measurement_only',config=cfg,
         G2=dict(sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
                 arms={a:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),date_time=v['date_time'],zip_sha256=v['zip_sha256'],source=v['source'],
                              flags=arm_flags(v['own']),strikers=arm_flags(v['own'])['STRIKERS']) for a,v in arms.items()},
                 opponents={o:dict(members_sha256=v['members_sha256'],own_files=sorted(v['own']),source=v['source'],zip_sha256=v['zip_sha256'],flags=arm_flags(v['own'])) for o,v in hunters.items()},
                 base=base,base_members_sha256=v2['base_members_sha256']),
         helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},
         seed_binding_SHA256=sha(HERE/'g2_seed_binding.json'),
         judge=dict(path='experiments/2026-12-03_g2-design/judge.py',SHA256=sha(ROOT/'experiments/2026-12-03_g2-design/judge.py'))))


def notebook(job,dest):
    fixed=read(HERE/'source_manifest.json')
    base=fixed['G2']['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
    first=template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
    addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==FIXED['helpers_SHA256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(FIXED['helpers_members']) and len(z.namelist())==len(FIXED['helpers_members'])
 for n,h in FIXED['helpers_members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
g2_blob=base64.b64decode(G2_B64);assert hashlib.sha256(g2_blob).hexdigest()==FIXED['G2']['sha256']
G2ARMS={};G2OPPS={}
with zipfile.ZipFile(BytesIO(g2_blob)) as z:
 assert set(z.namelist())==set(FIXED['G2']['members']) and len(z.namelist())==len(FIXED['G2']['members'])
 for n,h in FIXED['G2']['members'].items():
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  parts=n.split('/');assert len(parts)==3 and parts[0] in ('arms','opponents')
  (G2ARMS if parts[0]=='arms' else G2OPPS).setdefault(parts[1],{})[parts[2]]=b
save(OUT/'fixed_G2_Source_binding.json',FIXED)
"""
    first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
    first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
    start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
    projection="""
from projection import opponent
import io
arms=FIXED['G2']['arms'];hunters=FIXED['G2']['opponents'];CFG=FIXED['config']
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
 return build(G2ARMS[arm],arms[arm]['own_files'],arms[arm]['members_sha256'],target)
def project(arm):return assemble(arm,REPO/'SubmissionAgent')
# 腕は固定したmemberで照合し、ZIPが固定されているもの（候補ZIP、土台L1の候補ZIP）は同じ手順でZIPのbytesまで作り直して確かめる
bindings={}
for arm,a in arms.items():
 tmp=REPO/'ArmBuild';pins=assemble(arm,tmp)
 data=make_actual({p.name:p.read_bytes() for p in tmp.iterdir() if p.is_file()},a['date_time']);shutil.rmtree(tmp)
 bindings[arm]=dict(members_sha256=pins,zip_sha256=a['zip_sha256'],rebuilt_zip_sha256=hashlib.sha256(data).hexdigest())
save(OUT/'arm_bindings.json',dict(status='arms_and_opponents_assembled_and_bound',config=CFG,arms=bindings,zip_copied_to_output=False))
LAST_OPPONENT=None
def select_opponent(card):
 # 相手：B26・A25（S3探索と同じ projection）、速攻型（V2と同じ member）、H（候補対土台、土台を相手として組む）
 global LAST_OPPONENT
 o=card['opponent']
 if o in ('B26','A25'):
  module=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,o)
  LAST_OPPONENT=dict(opponent=o,members_sha256=SPEC['bindings']['opponents'][o]['members_sha256'])
  return module
 if o in CFG['hunters']:
  pins=build(G2OPPS[o],hunters[o]['own_files'],hunters[o]['members_sha256'],REPO/'OpponentAgent')
 else:
  assert o==CFG['base'] and card['variant']==CFG['cand'] and card['block']=='H'
  pins=assemble(o,REPO/'OpponentAgent')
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
    payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),
                 HELPER_B64=base64.b64encode((HERE/'g2_helpers.zip').read_bytes()).decode(),G2_B64=base64.b64encode((HERE/'g2_source.zip').read_bytes()).decode())
    packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
    for c in cells:ast.parse(c,feature_version=(3,10))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id=PREFIX.replace('_','-')+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec

if __name__=='__main__':freeze();print('frozen')
