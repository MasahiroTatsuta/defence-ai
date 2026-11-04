"""固定したPmix Sourceだけをprivate CPU/offlineでPOST。GPUは使わない。"""
import hashlib,json,os,re,shutil,sys,time,urllib.request,urllib.error
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import live_slots,query
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import booking_lock,ReservationError
from kaggle_nb.shared_source import verify_bundle
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
RAW_CAP=32*1024**2

def fixed():
 ref=read(SRC/'source_reference.json');lock=read(SRC/'source_lock.json');nb=read(SRC/'source_notebook_reference.json')
 bundle=SRC/'bundles/pmix_sources.zip';notebook=SRC/'bundles/source_notebook.ipynb'
 verify_bundle(bundle,ref)
 if lock['status']!='local_source_frozen_not_published' or lock['source_archive_sha256']!=ref['archive']['sha256'] or lock['source_reference_sha256']!=sha(SRC/'source_reference.json'):raise ReservationError('source lock mismatch')
 if nb['source_archive_sha256']!=ref['archive']['sha256'] or nb['notebook_sha256']!=sha(notebook):raise ReservationError('source notebook hash mismatch')
 data=read(notebook);cells=data['cells']
 if len(cells)!=4 or [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]!=nb['cell_sha256']:raise ReservationError('source notebook cells mismatch')
 # CPU sourceだけで旧10GiBの保守上限内に、最初+1回の失敗原本まで予約。
 if 9911537203+48*1024**2+2*RAW_CAP+8*1024**2>10*1024**3:raise ReservationError('old retention cap exceeded')
 if shutil.disk_usage(ROOT).free<12*1024**3:raise ReservationError('free disk below reserve')
 return ref,nb,data

def _new_attempt(original=None):
 with booking_lock(HERE):
  ref,nb,data=fixed()
  if original is not None:
   old=Path(original);e=read(old/'job01/execution.json')
   if e['kind']!='sources' or e['notebook_sha256']!=nb['notebook_sha256'] or not (old/'response_watch/snapshot_inventory.json').is_file():raise ReservationError('source retry original mismatch')
   existing=[p for p in (HERE/'runs').glob('*/job01/execution.json') if read(p).get('kind')=='sources']
   if len(existing)>=2:raise ReservationError('source retry pool exhausted')
  else:
   if any(read(p).get('kind')=='sources' for p in (HERE/'runs').glob('*/job01/execution.json')):raise ReservationError('source already prepared/posted')
  # 各preflightの元データを保持しつつ、繰返しでmetadata予約を超えない。
  used=sum(p.stat().st_size for d in HERE.glob('source_preflight_*') for p in d.rglob('*') if p.is_file())
  if used+1024**2>8*1024**2:raise ReservationError('source preflight metadata reserve exhausted')
  verified_tls();cred=token();snap=HERE/('source_preflight_'+str(time.time_ns()));snap.mkdir()
  rows,active=live_slots(cred,snap,reserve_default_rows=True);cpu=0
  for x in active:
   if x.get('unknown_hardware') is True:
    cpu+=1;continue
   m=get(API+'/kernels/pull?'+query(x['ref'].split('/')[-1]),cred)['metadata']
   if type(m.get('enableGpu')) is not bool:raise ReservationError('unknown active hardware')
   if not m['enableGpu']:cpu+=1
  # 元版の受付不明は、一覧の識別不能行と同一と決めつけず別枠で予約する。
  if original is not None and not any(x.get('ref')==OWNER+'/'+e['slug'] for x in active):cpu+=1
  if cpu>=5:raise ReservationError('CPU slots full')
  oldspec=read(ROOT/'experiments/2026-10-29_o1-raw-live-v4/runs/001_sources/spec.json');image=oldspec['cpu_image']
  nums=[int(m.group(1)) for row in rows if (m:=re.fullmatch(re.escape(OWNER)+r'/defence-ai(\d+)',row['ref']))]
  nums += [int(m.group(1)) for p in (HERE/'runs').glob('*/job01/execution.json') if (m:=re.fullmatch(r'defence-ai(\d+)',read(p)['slug']))]
  if not nums:raise ReservationError('cannot allocate slug')
  slug='defence-ai'+str(max(nums)+1);attempt=HERE/'runs'/('source_'+slug);job=attempt/'job01';job.mkdir(parents=True,exist_ok=False)
  shutil.copyfile(SRC/'bundles/source_notebook.ipynb',attempt/'notebook.ipynb')
  spec={'kind':'sources','cpu_image':image,'source_archive_sha256':ref['archive']['sha256'],'lease_seconds':3600,'old_retention_cap':10*1024**3,'source_reserved_bytes':56*1024**2+2*RAW_CAP}
  save(attempt/'spec.json',spec)
  e={'kind':'sources','slug':slug,'version':1,'notebook_sha256':sha(attempt/'notebook.ipynb'),'spec_sha256':sha(attempt/'spec.json'),'lease_seconds':3600,'all_raw_cap_bytes':RAW_CAP,'cell_sha256':nb['cell_sha256'],'kernel_inputs':[]}
  save(job/'execution.json',e)
  audit={'kernel_ref':OWNER+'/'+slug,'version':1,'docker_image':image,'cell_sha256':nb['cell_sha256'],'archive_name':'pmix_sources.zip'};save(attempt/'audit_spec.json',audit)
  req={'id':0,'slug':OWNER+'/'+slug,'newTitle':slug,'text':json.dumps(data,ensure_ascii=False),'language':'python','kernelType':'notebook','isPrivate':True,'enableGpu':False,'enableTpu':False,'enableInternet':False,'datasetDataSources':[],'kernelDataSources':[],'competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':3600,'dockerImage':image,'dockerImagePinningType':'original'}
  save(job/'request.json',req)
  with (job/'post_once.lock').open('x') as f:f.write(stamp()+'\n');f.flush();os.fsync(f.fileno())
  save(job/'post.json',{'status':'acceptance_unknown','at':stamp()})
  call=urllib.request.Request(API+'/kernels/push',data=json.dumps(req,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+cred,'Content-Type':'application/json'},method='POST')
  try:
   with open_api(call,timeout=120) as response:result=json.loads(response.read())
   save(job/'response.json',result)
   if result.get('error') or result.get('versionNumber')!=1:raise ValueError('unexpected Source POST response')
  except Exception as exc:
   detail={'status':'acceptance_unknown_watch_to_terminal','error_type':type(exc).__name__,'at':stamp()}
   if isinstance(exc,urllib.error.HTTPError):detail['http_code']=exc.code
   save(job/'acceptance_unknown.json',detail)
  return attempt

def start():return _new_attempt()
def repost(original):return _new_attempt(original)
