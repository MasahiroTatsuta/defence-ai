"""R1 学習のNotebook。(a) cpu_dryrun：Kaggle CPU、配布v1.2.0の環境（R1一致検査と同じ docker image・Input・FIRST/SECONDセル）で、
train_r1.py を小さく通し（--limit-matches 32、1 epoch、8試合/更新、先読み3プロセス）、出来た重みを提出Policyとして読み込む（r1_load_check.py）。
GPU学習（b）は (a) の合格後に別のjobとして足す。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
CHECK=ROOT/'experiments/2026-11-23_r1-kaggle-check'
import importlib.util
_spec=importlib.util.spec_from_file_location('r1check_build',CHECK/'build.py');_cb=importlib.util.module_from_spec(_spec)
import sys;sys.path.insert(0,str(CHECK));_spec.loader.exec_module(_cb);sys.path.remove(str(CHECK))
PREFIX='r1t_'


def helpers_blob():
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for p in sorted((HERE/'helpers').glob('*.py')):
   zi=zipfile.ZipInfo(p.name,date_time=(2026,11,23,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,p.read_bytes())
 return out.getvalue()


def notebook(job,dest):
 base=read(ROOT/'experiments/2026-11-21_d2-exploration/source_manifest.json')['D2']['base'];spec=dict(base['spec'])
 spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531'];spec['dataset_inputs']=spec['dataset_inputs']+[_cb.DATASET]
 blob=helpers_blob()
 with zipfile.ZipFile(io.BytesIO(blob)) as z:members={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
 first=_cb.template('FIRST').replace("'v120n_'","'"+PREFIX+"'")
 addition="""
helper_blob=base64.b64decode(HELPER_B64);assert hashlib.sha256(helper_blob).hexdigest()==HELPER_SHA256
from io import BytesIO
with zipfile.ZipFile(BytesIO(helper_blob)) as z:
 assert set(z.namelist())==set(HELPER_MEMBERS) and len(z.namelist())==len(HELPER_MEMBERS)
 for n,h in HELPER_MEMBERS.items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
"""
 first=first.replace("assert SPEC==SOURCE['spec']","assert SPEC==SOURCE['spec']\n"+addition)
 first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')")
 start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
 first=first[:start]+"save(OUT/'package_bindings.json',dict(focal=SPEC['bindings']['weights']['R0']))\n"+first[end:]
 a=job['train_args']
 third="""assert state['status']=='ready'
try:
 roots=set()
 for d,dirs,names in os.walk('/kaggle/input',followlinks=True):
  if Path(d).name=='r1_data_part01':roots.add(str(Path(d).parent));dirs[:]=[]
 assert len(roots)==1,roots;root=Path(sorted(roots)[0])
 index=root/'r1_data_part01'/'index.json';assert sha(index)==DECOMPRESSED['index.json.gz']
 dest=OUT/'train';dest.mkdir();state.update(status='training',data_root=str(root));save(OUT/'summary.json',state)
 args=[PY,'-B',str(HELPERS/'train_r1.py'),'--index',str(index),'--data',str(root/'r1_data_part01'),str(root/'r1_data_part02'),'--package','SubmissionAgent',
  '--model-config',str(REPO/'SubmissionAgent'/'model_config.json'),'--weight',str(REPO/'SubmissionAgent'/'model.pth'),'--out',str(dest)]+TRAIN_ARGS
 run(args,dest/'train.log',timeout=JOB['train_timeout'],deadline=DEADLINE,cwd=REPO,env=env)
 sample=[p for p in (root/'r1_data_part01').rglob('calls.jsonl.xz') if p.parts[-3:-1]==tuple(LOAD_SAMPLE)];assert len(sample)==1
 run([PY,'-B',str(HELPERS/'r1_load_check.py'),str(REPO/'SubmissionAgent'),str(dest/'model.pth'),str(sample[0]),str(dest/'load_check.json')],dest/'load_check.log',timeout=1200,deadline=DEADLINE,cwd=REPO,env=env)
 state['completed']=[dict(card_id=c['card_id']) for c in JOB['cards']];state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'R1 train job done',flush=True)
"""
 fourth=_cb.template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,HELPER_B64=base64.b64encode(blob).decode(),HELPER_SHA256=hashlib.sha256(blob).hexdigest(),HELPER_MEMBERS=members,
              DECOMPRESSED=read(HERE/'decompressed_sha256.json')['members'],TRAIN_ARGS=a,LOAD_SAMPLE=job['load_sample'])
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,_cb.template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='r1t-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec
