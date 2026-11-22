"""R1 (b) GPU学習のNotebook（Kaggle GPU T4、Internet有効、過去のGPU学習と同じ docker image）。
配布v1.2.0のC++ wheelは使わず、NNの計算に要るpure Pythonの部品だけを用意する：
- R0の提出ZIP（submissions/learnerr0_v120_20261112_ready.zip と同一SHAの R0.zip、CPU計測と同じ Kaggle Input）をSHA照合して SubmissionAgent に展開。
- ASRCAISim1 の最小の殻（v1.2.0配布の HandyRLUtility の .py をそのまま、torch_truncnorm・StandalonePolicy・共通初期化は空の代わり）。
  HandyRLUtility はリポジトリの simulator/core_plugins と v1.2.0配布で全7ファイル同一bytes。
- Python 3.10 の virtualenv に torch==2.7.0（CUDA）、numpy==1.26.4、gymnasium==1.0.0。
学習は design.md 7-1 の固定設定（cuda、先読み3プロセス、--max-seconds 17000）。その後CUDAを隠して r1_load_check（提出Policyとして読込）。"""
import ast,base64,gzip,hashlib,io,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
R0ZIP=ROOT/'submissions/learnerr0_v120_20261112_ready.zip';R0SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
HRL=ROOT/'simulator/core_plugins/HandyRLUtility/HandyRLUtility'
DIST=ROOT/'zip_data/simulator_dist_v1.2.0.zip'
DATASET='masahirotatsuta/defence-ai-r1-data'
IMAGE='gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461'


def shim_files():
 files={'ASRCAISim1/__init__.py':b'def common_init_for_plugin(module, g):\n    pass\n','ASRCAISim1/plugins/__init__.py':b'',
        'ASRCAISim1/plugins/torch_truncnorm.py':b'TruncatedNormal=None\n','ASRCAISim1/policy/__init__.py':b'',
        'ASRCAISim1/policy/StandalonePolicy.py':b'class StandalonePolicy:\n    pass\n'}
 with zipfile.ZipFile(DIST) as z:
  for p in sorted(HRL.glob('*.py')):
   b=p.read_bytes();assert z.read('simulator/core_plugins/HandyRLUtility/HandyRLUtility/'+p.name)==b,p.name
   files['ASRCAISim1/plugins/HandyRLUtility/'+p.name]=b
 return files


def blob(files):
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(files.items()):
   zi=zipfile.ZipInfo(n,date_time=(2026,11,23,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 data=out.getvalue()
 return data,{n:hashlib.sha256(b).hexdigest() for n,b in files.items()}


def notebook(job,dest):
 assert sha(R0ZIP)==R0SHA
 helpers={p.name:p.read_bytes() for p in sorted((HERE/'helpers').glob('*.py'))}
 hb,hm=blob(helpers);sb,sm=blob(shim_files())
 with zipfile.ZipFile(R0ZIP) as z:r0m={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
 base=read(ROOT/'experiments/2026-11-21_d2-exploration/source_manifest.json')['D2']['base']['spec']
 spec=dict(docker_image=IMAGE,kernel_inputs=list(base['kernel_inputs']),archived_input_proofs=base['archived_input_proofs'],dataset_inputs=[DATASET],internet=True,gpu=True)
 first="""import base64,gzip,hashlib,io,json,os,shutil,subprocess,sys,time,uuid,zipfile
from pathlib import Path
from datetime import datetime,timezone
STARTED=time.monotonic()
DEADLINE=min(STARTED+JOB['session_seconds']-120,STARTED+(datetime.fromisoformat(CLOCK['deadline_utc'])-datetime.now(timezone.utc)).total_seconds())
OUT=Path('/kaggle/working')/('r1g_'+JOB['id']+'_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6]);OUT.mkdir()
REPO=Path('/tmp')/OUT.name;REPO.mkdir()
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def save(p,v):
 p=Path(p);t=p.with_name(p.name+'.saving');t.write_text(json.dumps(v,ensure_ascii=False,indent=1)+'\\n');t.replace(p)
def unpack(b64,pins,target,want_sha=None):
 raw=base64.b64decode(b64)
 if want_sha:assert hashlib.sha256(raw).hexdigest()==want_sha
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert set(z.namelist())==set(pins) and len(z.namelist())==len(pins)
  for n,h in pins.items():
   assert not Path(n).is_absolute() and '..' not in Path(n).parts;b=z.read(n);assert hashlib.sha256(b).hexdigest()==h,n
   p=Path(target)/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def run(cmd,log,timeout,env=None,cwd=None):
 # 標準の runtime.run と同じく30秒ごとに進捗行を出す（300秒無応答の検出は保存版ログの新しい行で判断するため）
 left=DEADLINE-time.monotonic();assert left>60,'deadline';limit=time.monotonic()+min(timeout,left);began=time.monotonic()
 print('開始: '+Path(log).name,flush=True)
 with open(log,'w') as f:
  proc=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,env=env,cwd=cwd)
  while True:
   try:code=proc.wait(timeout=30);break
   except subprocess.TimeoutExpired:
    if time.monotonic()>limit:proc.kill();proc.wait();raise TimeoutError(Path(log).name)
    print(Path(log).name+' 実行中 / 経過 %.1f 分'%((time.monotonic()-began)/60),flush=True)
 print('完了: '+Path(log).name,flush=True)
 assert code==0,(cmd[:3],code,Path(log).read_text()[-3000:])
state=dict(status='preparing',performance_samples_added=0);save(OUT/'summary.json',state);save(OUT/'job.json',JOB)
HELPERS=REPO/'helpers';unpack(HELPER_B64,HELPER_MEMBERS,HELPERS,HELPER_SHA256)
SHIM=REPO/'shim';unpack(SHIM_B64,SHIM_MEMBERS,SHIM,SHIM_SHA256)
found=[]
for d,dirs,names in os.walk('/kaggle/input',followlinks=True):
 if 'R0.zip' in names and sha(Path(d)/'R0.zip')==R0_SHA256:found.append(Path(d)/'R0.zip')
assert found,'R0.zip with the pinned SHA not found in inputs'
with zipfile.ZipFile(found[0]) as z:
 assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==R0_MEMBERS
 (REPO/'SubmissionAgent').mkdir()
 for n in z.namelist():(REPO/'SubmissionAgent'/n).write_bytes(z.read(n))
roots=set()
for d,dirs,names in os.walk('/kaggle/input',followlinks=True):
 if Path(d).name=='r1_data_part01':roots.add(str(Path(d).parent));dirs[:]=[]
assert len(roots)==1,roots;ROOT=Path(sorted(roots)[0]);INDEX=ROOT/'r1_data_part01'/'index.json';assert sha(INDEX)==DECOMPRESSED['index.json.gz']
assert shutil.disk_usage(OUT).free>=8*1024**3
save(OUT/'binding.json',dict(r0_zip_sha256=R0_SHA256,helpers_sha256=HELPER_SHA256,shim_sha256=SHIM_SHA256,data_root=str(ROOT),index_sha256=sha(INDEX)))
state['status']='inputs_checked';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'inputs verified',flush=True)
"""
 second="""assert state['status']=='inputs_checked'
VENV=Path('/tmp')/('venv_'+OUT.name);PY=str(VENV/'bin/python')
assert Path('/usr/bin/python3.10').exists() and not VENV.exists()
run([sys.executable,'-m','pip','install','-q','virtualenv==20.34.0'],OUT/'setup_virtualenv.log',900)
run([sys.executable,'-m','virtualenv','-q','-p','/usr/bin/python3.10',str(VENV)],OUT/'setup_venv.log',900)
run([PY,'-m','pip','install','-q']+PIP,OUT/'setup_pip.log',1800)
gpus=subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid,memory.total','--format=csv,noheader'],text=True,timeout=60).strip().splitlines()
env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join([str(SHIM),str(REPO),str(HELPERS)]))
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
probe=subprocess.check_output([PY,'-c','import json,sys,torch,numpy,gymnasium;print(json.dumps(dict(python=sys.version,torch=torch.__version__,cuda=torch.cuda.is_available(),cuda_version=torch.version.cuda,device=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,numpy=numpy.__version__,gymnasium=gymnasium.__version__)))'],text=True,env=env,timeout=300)
freeze=subprocess.check_output([PY,'-m','pip','freeze'],text=True,env=env,timeout=300)
gpu_env=dict(json.loads(probe.strip().splitlines()[-1]),nvidia_smi=gpus,pip_freeze=freeze.splitlines());save(OUT/'gpu_environment.json',gpu_env)
assert gpu_env['cuda'] and gpu_env['torch'].startswith('2.7.0') and gpu_env['numpy']=='1.26.4'
state['status']='ready';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'GPU venv ready',gpu_env['device'],gpu_env['torch'],flush=True)
"""
 third="""assert state['status']=='ready'
try:
 dest=OUT/'train';dest.mkdir();state['status']='training';save(OUT/'summary.json',state)
 args=[PY,'-B',str(HELPERS/'train_r1.py'),'--index',str(INDEX),'--data',str(ROOT/'r1_data_part01'),str(ROOT/'r1_data_part02'),'--package','SubmissionAgent',
  '--model-config',str(REPO/'SubmissionAgent'/'model_config.json'),'--weight',str(REPO/'SubmissionAgent'/'model.pth'),'--out',str(dest)]+TRAIN_ARGS
 run(args,dest/'train.log',JOB['train_timeout'],env=env,cwd=str(REPO))
 cpu=dict(env,CUDA_VISIBLE_DEVICES='')
 sample=[p for p in (ROOT/'r1_data_part01').rglob('calls.jsonl.xz') if p.parts[-3:-1]==tuple(LOAD_SAMPLE)];assert len(sample)==1
 run([PY,'-B',str(HELPERS/'r1_load_check.py'),str(REPO/'SubmissionAgent'),str(dest/'model.pth'),str(sample[0]),str(dest/'load_check.json')],dest/'load_check.log',1800,env=cpu,cwd=str(REPO))
 state['completed']=[dict(card_id=c['card_id']) for c in JOB['cards']];state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'R1 GPU training done',flush=True)
"""
 fourth="""assert state['status']=='native_checked'
save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))
state['status']='complete_pending_api_recovery';save(OUT/'summary.json',state)
save(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'})
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_cap_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'complete; all-output host audit pending',flush=True)
"""
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),HELPER_B64=base64.b64encode(hb).decode(),HELPER_SHA256=hashlib.sha256(hb).hexdigest(),HELPER_MEMBERS=hm,
              SHIM_B64=base64.b64encode(sb).decode(),SHIM_SHA256=hashlib.sha256(sb).hexdigest(),SHIM_MEMBERS=sm,
              R0_SHA256=R0SHA,R0_MEMBERS=r0m,DECOMPRESSED=read(HERE/'decompressed_sha256.json')['members'],
              TRAIN_ARGS=job['train_args'],LOAD_SAMPLE=job['load_sample'],PIP=job['pip'])
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,second,third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='r1g-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec
