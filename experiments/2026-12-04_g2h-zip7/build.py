"""G2H 実ZIP7：G2探索・独立追試と同じ g2_source.zip（bytes一致を確認）と計測器（＋C0相手のc0_reference）をNotebookへ埋め込む（新Source kernelのPOSTはしない）。
自軍は、提出用ZIP（learnerr0_g2h_v120_20261204_candidate.zip、actual_zip.json）をKaggle側で同一SHAに再現し、その展開物だけを使う。
相手はR0〜S3の実ZIP7と同じ H4・BenchMark・C0・自己対戦（自己対戦は展開した提出用ZIPの複製）。
凍結部分はG2探索dir（experiments/2026-12-04_g2-exploration）の source_manifest.json の G2 の項をそのまま使い、helpers だけ c0_reference.py を足して固め直す。
Notebook部分はG2探索の notebook() の project・select_opponent を、S3実ZIP7（experiments/2026-12-02_s3-zip7）と同じ実ZIPの再現・展開と相手の選び方に替えたもの。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
EXPLORATION=ROOT/'experiments/2026-12-04_g2-exploration'
CONFIRMATION=ROOT/'experiments/2026-12-04_g2-confirmation'
G2_ACTUAL=HERE/'actual_zip.json'
from stage import PHASE
PREFIX={'actual_ZIP':'g2z_'}[PHASE]


def template(name):
    t=ast.parse((BASE/'build.py').read_text())
    return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def freeze():
    """G2探索・追試の凍結（g2_source.zip・g2_config.json・seed binding・source_manifest の G2 の項）と同一bytesを使い、helpers（＋c0_reference）だけを g2z_helpers.zip へ固める。"""
    assert read(HERE/'g2_seed_binding.json')['status']=='audited_reserved'
    for n in ('g2_source.zip','g2_config.json','g2_seed_binding.json'):
        assert sha(HERE/n)==sha(EXPLORATION/n)==sha(CONFIRMATION/n),n
    e=read(EXPLORATION/'source_manifest.json');assert read(CONFIRMATION/'source_manifest.json')==e and e['G2']['sha256']==sha(HERE/'g2_source.zip')
    data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')}
    assert set(data)==set(e['helpers_members'])|{'c0_reference.py'} and all(hashlib.sha256(data[n]).hexdigest()==h for n,h in e['helpers_members'].items())
    helpers=HERE/'g2z_helpers.zip';assert not helpers.exists()
    with zipfile.ZipFile(helpers,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):z.writestr(name,b)
    actual=read(G2_ACTUAL);assert actual['members_sha256']==e['G2']['arms']['G2H']['members_sha256']
    save(HERE/'source_manifest.json',dict(status='fixed_G2H_actual_ZIP_Notebook_measurement_only',config=e['config'],G2=e['G2'],
         helpers_SHA256=sha(helpers),helpers_bytes=helpers.stat().st_size,helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},
         seed_binding_SHA256=sha(HERE/'g2_seed_binding.json'),exploration_source_manifest_SHA256=sha(EXPLORATION/'source_manifest.json'),
         actual_zip=dict(name=actual['name'],zip_sha256=actual['zip_sha256'],bytes=actual['bytes'])))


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
    if any(c['opponent']=='C0' for c in job['cards']):assert 'c0_reference.py' in fixed['helpers_members'],'C0 install helper must be frozen before POST'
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
def project(arm):
 # 実ZIP7：G2Hの28ファイルを組み、提出用ZIPのbytesをHostと同じ手順で作ってSHA一致を確認し、そのZIPを展開したAgentだけで対戦する
 assert arm=='G2H'==CFG['cand'] and JOB['phase']=='actual_ZIP'
 build_dir=REPO/'G2HBuild';pins=assemble('G2H',build_dir);assert pins==ACTUAL['members_sha256']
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
    assert third.count('op_module')==2 and 's1_worker.py' in third and 'd1_replay.py' in third and 's1_check.py' in third and 'timing.json' in third and 'opponent_binding.json' not in third
    fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
    actual=read(G2_ACTUAL);assert sha(HERE/actual['name'])==actual['zip_sha256'] and (HERE/actual['name']).stat().st_size==actual['bytes'] and actual['members_sha256']==fixed['G2']['arms']['G2H']['members_sha256']
    payload=dict(JOB=job,ACTUAL=actual,CLOCK=read(HERE/'clock.json'),SOURCE=base,FIXED=fixed,EXTENSION=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json'),
                 HELPER_B64=base64.b64encode((HERE/'g2z_helpers.zip').read_bytes()).decode(),G2_B64=base64.b64encode((HERE/'g2_source.zip').read_bytes()).decode())
    packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
    for c in cells:ast.parse(c,feature_version=(3,10))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id=PREFIX.replace('_','-')+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec

if __name__=='__main__':freeze();print('frozen')
