"""R1 一致検査のNotebook（Kaggle CPU、1job、対戦・学習・GPUなし）。
v1.2.0計測Notebook（experiments/2026-11-06_v120-native-source の FIRST/SECOND/FOURTH、D2探索と同じ Input・docker image）で、
配布v1.2.0の環境を作りR0の提出パッケージ（SubmissionAgent）を展開してから、第3セルで helpers/r1_check.py を実行する。
Input には非公開Dataset masahirotatsuta/defence-ai-r1-data（R1の学習データ、pack_manifest の2ZIP）を足す。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
BASE=ROOT/'experiments/2026-11-06_v120-native-source'
D2E=ROOT/'experiments/2026-11-21_d2-exploration'
MANIFEST=ROOT/'experiments/2026-11-22_r1-data/pack_manifest.json'
DATASET='masahirotatsuta/defence-ai-r1-data'
PREFIX='r1k_'


def template(name):
 t=ast.parse((BASE/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id==name for a in n.targets))


def helpers_blob():
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for p in sorted((HERE/'helpers').glob('*.py')):
   zi=zipfile.ZipInfo(p.name,date_time=(2026,11,23,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,p.read_bytes())
 return out.getvalue()


def notebook(job,dest):
 base=read(D2E/'source_manifest.json')['D2']['base'];spec=dict(base['spec'])
 spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531'];spec['dataset_inputs']=spec['dataset_inputs']+[DATASET]
 blob=helpers_blob();members={}
 with zipfile.ZipFile(io.BytesIO(blob)) as z:members={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
 first=template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==HELPER_SHA256
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(HELPER_MEMBERS) and len(z.namelist())==len(HELPER_MEMBERS)
 for n,h in HELPER_MEMBERS.items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
save(OUT/'pack_manifest.json',PACK_MANIFEST);save(OUT/'samples.json',SAMPLES);save(OUT/'decompressed_sha256.json',DECOMPRESSED)
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 first=first[:start]+"save(OUT/'package_bindings.json',dict(focal=SPEC['bindings']['weights']['R0']))\n"+first[end:]
 third="""assert state['status']=='ready'
try:
 roots=set()
 for d,dirs,names in os.walk('/kaggle/input',followlinks=True):
  if 'r1_data_part01.zip' in names or Path(d).name=='r1_data_part01':roots.add(str(Path(d).parent if Path(d).name=='r1_data_part01' else Path(d)));dirs[:]=[]
 assert len(roots)==1,roots
 dest=OUT/'r1_check';dest.mkdir();state.update(status='checking',data_root=sorted(roots)[0]);save(OUT/'summary.json',state)
 run([PY,'-B',str(HELPERS/'r1_check.py'),sorted(roots)[0],str(OUT/'pack_manifest.json'),str(OUT/'samples.json'),str(REPO/'SubmissionAgent'),str(dest/'r1_check.json'),str(OUT/'decompressed_sha256.json')],dest/'r1_check.log',timeout=5400,deadline=DEADLINE,cwd=REPO,env=env)
 state['completed']=[dict(card_id=c['card_id'],module=c['module']) for c in JOB['cards']];state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'R1 consistency check done',flush=True)
"""
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,HELPER_B64=base64.b64encode(blob).decode(),HELPER_SHA256=hashlib.sha256(blob).hexdigest(),HELPER_MEMBERS=members,
              PACK_MANIFEST=read(MANIFEST),SAMPLES=read(HERE/'samples.json'),DECOMPRESSED=read(HERE/'decompressed_sha256.json')['members'])
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='r1k-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec
