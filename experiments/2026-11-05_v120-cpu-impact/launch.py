"""private CPU保存版の予約POST・設定照合・全回収と独立検査。"""
import fcntl,importlib.util,json,re,subprocess,sys,urllib.request
from datetime import datetime,timezone
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import live_slots,query,input_status
from recover import fetch,codes
import build

TERMINAL={'complete','error','cancelAcknowledged'}
def authorize(job):
 p=read(HERE/'plan.json');jobid=job['id']
 if jobid=='first':assert job['cards']==[p['first']]
 elif jobid=='rest':assert job['cards']==p['rest']
 elif jobid=='impact':assert {k:v for k,v in job.items() if k!='is_retry'}==read(HERE/'impact_job.json') and job['kind']=='native_impact'
 else:raise ValueError('unknown diagnostic job')
 if jobid!='first':assert read(HERE/'first_completion.json')['status']=='all_raw_independently_verified'
 assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
 assert job['all_raw_cap_bytes']<=128*1024**2 and job['session_seconds']<=14400

def post(job):
 with (HERE/'post.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  return _post(job)

def _post(job):
 authorize(job);verified_tls();credential=token();runs=HERE/'runs';runs.mkdir(exist_ok=True)
 attempts=[p for p in runs.iterdir() if p.is_dir() and (p/'job01/post_once.lock').exists()]
 if sum(not (p/'job01/recovered/inventory.json').exists() for p in attempts)>=2:raise BlockingIOError('two local CPU attempts still pending full recovery')
 retry_bytes=sum(read(p/'job.json')['all_raw_cap_bytes'] for p in attempts if read(p/'job.json').get('is_retry'))
 if job.get('is_retry'):assert retry_bytes+job['all_raw_cap_bytes']<=read(HERE/'budget.json')['components']['retry_all_raw']
 attempt=runs/(str(len(list(runs.iterdir()))+1).zfill(3)+'_'+job['id']);spec=build.notebook(job,attempt,read(HERE/'clock.json'));folder=attempt/'job01';folder.mkdir()
 assert read(HERE/'dataset_verified.json')['status']=='all_11_files_sha_verified'
 old=read(ROOT/'experiments/2026-11-04_pmix-cpu-resource/campaign.json')
 for ref in spec['dataset_inputs']:
  status=get(API+'/datasets/status/'+ref,credential);assert (status if isinstance(status,str) else status['status'])=='ready'
 input_spec=dict(archived_input_proofs=dict(old['archived_input_proofs']))
 for ref in spec['kernel_inputs']:
  pulled=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata'];assert pulled['currentVersionNumber']==1
  save(folder/(ref.split('/')[-1]+'_metadata.json'),pulled)
  input_status(input_spec,ref,credential,folder)
 rows,active=live_slots(credential,folder/'slots');assert len(active)<5
 if sum(not p.get('reserved_cpu_only',False) for p in active)>=2:raise BlockingIOError('new CPU parallel2 reserved; wait for existing versions')
 numbers=[int(m.group(1)) for row in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',row['ref']))]
 numbers += [int(read(p/'job01/execution.json')['slug'].removeprefix('defence-ai')) for p in attempts]
 slug='defence-ai'+str(max(numbers)+1);nb=read(attempt/'notebook.ipynb')
 request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(nb,ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
 save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=job['all_raw_cap_bytes']))
 save(folder/'request.json',request)
 paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]
 subprocess.run(['git','add','--',*paths],check=True,cwd=ROOT);subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze v1.2.0 '+job['id']+' CPU request','--',*paths],check=True,cwd=ROOT)
 (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
 req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
 with open_api(req,timeout=120) as response:result=json.loads(response.read())
 save(folder/'response.json',result);assert not result.get('error') and result['versionNumber']==1
 return attempt

def inspect(attempt):
 e=read(attempt/'job01/execution.json');credential=token();q=query(e['slug']);status=get(API+'/kernels/status?'+q,credential)
 save(attempt/'job01/latest-status.json',status)
 if status['status'] not in TERMINAL:return status['status'],None
 save(attempt/'watch_state.json',dict(status='recovering',remote_status=status['status'],started_utc=e['started_utc']))
 fetch(e['slug'],attempt/'job01/recovered')
 try:report=verify(attempt)
 except Exception as exc:
  save(attempt/'failure.json',dict(status='failed_all_raw_recovered',error_type=type(exc).__name__,inventory_sha256=sha(attempt/'job01/recovered/inventory.json'),at=stamp()))
  save(attempt/'watch_state.json',dict(status='failed',remote_status=status['status'],started_utc=e['started_utc'],all_api_recovered=True))
  raise
 save(attempt/'completion.json',report);return status['status'],report

def verify(attempt):
 arc=attempt/'job01/recovered';inv=read(arc/'inventory.json');spec=read(attempt/'spec.json');job=read(attempt/'job.json');meta=read(arc/'metadata.json')
 assert read(arc/'status.json')['status']=='complete','remote job failed; originals preserved'
 assert meta['isPrivate'] and not any(meta[k] for k in ['enableGpu','enableTpu','enableInternet'])
 assert meta['currentVersionNumber']==1 and meta['dockerImage']==spec['docker_image']
 assert set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
 for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
 roots=[p.parent for p in (arc/'files').rglob('summary.json') if p.parent.name.startswith('v120_'+job['id']+'_')];assert len(roots)==1;root=roots[0]
 assert read(root/'spec.json')==spec and read(root/'job.json')==job
 summary=read(root/'summary.json');assert summary['status']=='complete_pending_api_recovery'
 proof=read(root/'evidence_inventory.json')
 for n,pin in proof.items():assert sha(root/n)==pin['sha256'] and (root/n).stat().st_size==pin['bytes']
 env=read(root/'environment.json');assert env['distribution_version']=='1.2.0'
 assert {n:v['sha256'] for n,v in env['installed_wheels'].items()}==spec['distribution']['wheels']
 assert read(root/'r0_zip_binding.json')['sha256']==spec['zip_sha256']
 if job['id']=='impact':
  from impact_audit import verify_impact
  result=verify_impact(root,job,spec)
  result.update(kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(arc/'inventory.json'),at=stamp())
  return result
 helper=HERE/'helpers/check_result.py';modspec=importlib.util.spec_from_file_location('raw_result_check',helper);module=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(module)
 results=[module.check(root/'matches'/str(i),card) for i,card in enumerate(job['cards'])]
 assert results==summary['completed']
 return dict(status='all_raw_independently_verified',job=job['id'],kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],verified_matches=len(results),checks=results,raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(arc/'inventory.json'),environment_sha256=sha(root/'environment.json'),zip_sha256=spec['zip_sha256'],distribution_version='1.2.0',performance_samples_added=0,at=stamp())
