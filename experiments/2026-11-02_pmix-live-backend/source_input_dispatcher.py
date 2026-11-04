"""B26を旧版Inputから読むSourceを、既存の失敗版と別に固定してPOST。"""
import hashlib,json,os,re,shutil,sys,urllib.error,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
sys.path.insert(0,str(ROOT))
from transport import API,get,token,open_api,fetch_files
from platform_api import live_slots,query
from kaggle_nb.gpu_reservation import booking_lock,ReservationError
from kaggle_nb.shared_source import verify_bundle
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
RAW_CAP=32*1024**2
INPUT='masahirotatsuta/defence-ai270'

def _new(original=None,corrected=False):
 with booking_lock(HERE):
  suffix='_v2' if corrected else ''
  ref=read(SRC/'source_input_reference.json');nb=read(SRC/('source_input_notebook_reference'+suffix+'.json'))
  path=SRC/'bundles'/('source_notebook_from_input'+suffix+'.ipynb');verify_bundle(SRC/'bundles/pmix_sources_input.zip',ref)
  data=read(path);cells=data['cells']
  if nb['status']!='prepared_not_posted' or nb['source_archive_sha256']!=ref['archive']['sha256'] or nb['notebook_sha256']!=sha(path) or len(cells)!=4 or [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]!=nb['cell_sha256']:raise ReservationError('new Source notebook mismatch')
  attempts=list((HERE/'runs').glob('*/job01/execution.json'))
  own=[p for p in attempts if read(p).get('kind')=='sources_input']
  if original is None and own:
   if not corrected or len(own)!=1:raise ReservationError('new Source already posted')
   prior=own[0].parents[1];watch=read(prior/'watch_state.json');recovered=prior/'job01/recovered';log=recovered/'kernel-log.json'
   inv=read(recovered/'inventory.json')
   if set(inv)!={str(p.relative_to(recovered)) for p in recovered.rglob('*') if p.is_file() and p!=recovered/'inventory.json'}:raise ReservationError('original recovery incomplete')
   for name,pin in inv.items():
    p=(recovered/name).resolve()
    if not p.is_relative_to(recovered.resolve()) or p.stat().st_size!=pin['bytes'] or sha(p)!=pin['sha256']:raise ReservationError('original recovery SHA mismatch')
   if watch.get('remote_status')!='error' or watch.get('all_api_recovered') is not True or not log.is_file() or 'B26 Input not unique' not in log.read_text():raise ReservationError('original mount error not recovered')
  if original is not None:
   previous=Path(original);previous_execution=read(previous/'job01/execution.json');previous_request=read(previous/'job01/request.json')
   if len(own)>=2 or not (previous/'response_watch/snapshot_inventory.json').is_file() or previous_execution.get('kind')!='sources_input' or previous_execution.get('notebook_sha256')!=sha(path) or previous_execution.get('spec_sha256')!=sha(previous/'spec.json') or previous_request.get('text')!=json.dumps(data,ensure_ascii=False) or previous_request.get('kernelDataSources')!=[INPUT] or previous_request.get('enableGpu') is not False or previous_request.get('isPrivate') is not True or previous_request.get('enableInternet') is not False:raise ReservationError('new Source retry unavailable or changed')
  # 旧2版＋新2版の原本各32MiB、モデルを含むコピー等とmetadataを予約。
  if 9911537203+224*1024**2>10*1024**3 or shutil.disk_usage(ROOT).free<12*1024**3:raise ReservationError('retention/disk reserve exceeded')
  used=sum(p.stat().st_size for d in HERE.glob('source_preflight_*') for p in d.rglob('*') if p.is_file())
  if used+1024**2>16*1024**2:raise ReservationError('source preflight metadata reserve exhausted')
  verified_tls();cred=token();snap=HERE/('source_preflight_'+str(__import__('time').time_ns()));snap.mkdir()
  rows,active=live_slots(cred,snap,reserve_default_rows=True);cpu=0
  for item in active:
   if item.get('unknown_hardware') is True:cpu+=1;continue
   meta=get(API+'/kernels/pull?'+query(item['ref'].split('/')[-1]),cred)['metadata']
   if type(meta.get('enableGpu')) is not bool:raise ReservationError('unknown active hardware')
   if not meta['enableGpu']:cpu+=1
  active_refs={x['ref'] for x in active if x.get('ref')}
  for p in attempts:
   e=read(p);w=read(p.parents[1]/'watch_state.json') if (p.parents[1]/'watch_state.json').exists() else {}
   if e.get('kind') in ('sources','sources_input') and w.get('remote_status') not in ('complete','error','cancelAcknowledged') and OWNER+'/'+e['slug'] not in active_refs:cpu+=1
  if cpu>=5:raise ReservationError('CPU slots full including unidentified originals')
  imeta=get(API+'/kernels/pull?'+query('defence-ai270'),cred)['metadata']
  status=get(API+'/kernels/status?'+query('defence-ai270'),cred)['status']
  if imeta.get('ref')!=INPUT or imeta.get('currentVersionNumber')!=1 or imeta.get('isPrivate') is not True or status!='complete':raise ReservationError('B26 Input changed')
  files,_=fetch_files(OWNER,'defence-ai270',cred)
  candidates=[x for x in files if (x.get('fileName') or x.get('fileNameNullable','')).endswith('/main/B/training/policies/checkpoints/Learner-26.pth')]
  if len(candidates)!=1:raise ReservationError('B26 Input file not unique')
  url=candidates[0].get('url') or candidates[0].get('urlNullable')
  with urllib.request.urlopen(url,timeout=60) as response:weight=response.read(5*1024**2)
  if hashlib.sha256(weight).hexdigest()!=nb['b26_model_sha256']:raise ReservationError('B26 Input SHA mismatch')
  save(snap/'input_proof.json',{'ref':INPUT,'version':1,'status':status,'weight_bytes':len(weight),'weight_sha256':nb['b26_model_sha256'],'unidentified_rows':sum(x.get('unknown_hardware') is True for x in active),'reserved_cpu_before_new':cpu})
  image=read(ROOT/'experiments/2026-10-29_o1-raw-live-v4/runs/001_sources/spec.json')['cpu_image']
  nums=[int(m.group(1)) for row in rows if (m:=re.fullmatch(re.escape(OWNER)+r'/defence-ai(\d+)',row['ref']))]
  nums += [int(m.group(1)) for p in attempts if (m:=re.fullmatch(r'defence-ai(\d+)',read(p)['slug']))]
  if not nums:raise ReservationError('cannot allocate slug')
  slug='defence-ai'+str(max(nums)+1);attempt=HERE/'runs'/('source_input_'+slug);job=attempt/'job01';job.mkdir(parents=True,exist_ok=False)
  shutil.copyfile(path,attempt/'notebook.ipynb')
  spec={'kind':'sources_input','cpu_image':image,'source_archive_sha256':ref['archive']['sha256'],'input':INPUT,'input_version':1,'lease_seconds':3600,'retention_cap_bytes':10*1024**3,'source_reserved_bytes':224*1024**2}
  save(attempt/'spec.json',spec)
  e={'kind':'sources_input','slug':slug,'version':1,'notebook_sha256':sha(attempt/'notebook.ipynb'),'spec_sha256':sha(attempt/'spec.json'),'lease_seconds':3600,'all_raw_cap_bytes':RAW_CAP,'cell_sha256':nb['cell_sha256'],'kernel_inputs':[INPUT]};save(job/'execution.json',e)
  save(attempt/'audit_spec.json',{'kernel_ref':OWNER+'/'+slug,'version':1,'docker_image':image,'cell_sha256':nb['cell_sha256'],'archive_name':'pmix_sources.zip','kernel_inputs':[INPUT]})
  req={'id':0,'slug':OWNER+'/'+slug,'newTitle':slug,'text':json.dumps(data,ensure_ascii=False),'language':'python','kernelType':'notebook','isPrivate':True,'enableGpu':False,'enableTpu':False,'enableInternet':False,'datasetDataSources':[],'kernelDataSources':[INPUT],'competitionDataSources':[],'modelDataSources':[],'sessionTimeoutSeconds':3600,'dockerImage':image,'dockerImagePinningType':'original'};save(job/'request.json',req)
  with (job/'post_once.lock').open('x') as f:f.write(stamp()+'\n');f.flush();os.fsync(f.fileno())
  save(job/'post.json',{'status':'acceptance_unknown','at':stamp()})
  call=urllib.request.Request(API+'/kernels/push',data=json.dumps(req,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+cred,'Content-Type':'application/json'},method='POST')
  try:
   with open_api(call,timeout=120) as response:result=json.loads(response.read())
   save(job/'response.json',result)
   if result.get('error') or result.get('versionNumber')!=1:raise ValueError('unexpected Source POST response')
  except Exception as exc:
   detail={'status':'acceptance_unknown_watch_to_terminal','error_type':type(exc).__name__,'at':stamp()}
   if isinstance(exc,urllib.error.HTTPError):
    detail['http_code']=exc.code
    raw=exc.read(65536);detail['response_body_bytes']=len(raw);detail['response_body_sha256']=hashlib.sha256(raw).hexdigest()
    detail['response_mentions_size']=any(word in raw.lower() for word in (b'too large',b'too long',b'size limit',b'maximum size',b'exceeds the maximum'))
    try:
     error=json.loads(raw)
     if isinstance(error,dict):detail['error_keys']=sorted(error.keys())
    except (ValueError,UnicodeError):pass
   save(job/'acceptance_unknown.json',detail)
  return attempt

def start():return _new()
def start_corrected():return _new(corrected=True)
def repost(original):
 original=Path(original)
 return _new(original,corrected=sha(original/'notebook.ipynb')==read(SRC/'source_input_notebook_reference_v2.json')['notebook_sha256'])
