"""Source/native専用。予約→private POST→全API/全出力→独立検査。"""
import fcntl,gzip,json,re,shutil,subprocess,sys,urllib.request
from datetime import datetime,timezone,timedelta
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import live_slots,query,input_status,listing
from recover import fetch,codes
import build,ledger

TERMINAL={'complete','error','cancelAcknowledged'}
def authorize(job):
 plan=read(HERE/'plan.json');expected=[plan['source_job']]+plan['jobs']
 clean={k:v for k,v in job.items() if k!='is_retry'}
 assert clean in expected,'native-only canonical job required'
 assert read(HERE/'authorization.json')['status']=='authorized_native_connection'
 release=read(HERE/'release.json')
 for name,pin in release['code_sha256'].items():assert sha(HERE/name)==pin,'frozen launcher/source code changed: '+name
 for name,pin in release['data_sha256'].items():assert sha(HERE/name)==pin,'frozen protocol changed: '+name
 assert shutil.disk_usage(HERE).free>=12*1024**3,'host free disk below12GiB'
 assert read(HERE/'seed_binding.json')['status']=='audited_reserved'
 assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
 if job['id']=='source':assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['started_utc'])+timedelta(hours=6),'Source hard6h from preparation start'
 assert read(HERE/'source_manifest.json')['source_sha256']==sha(HERE/'v120_native_source.zip')
 if job['id']!='source':assert read(HERE/'source_completion.json')['status']=='all_raw_independently_verified'
 if job['id'].startswith('neutrality_rest'):assert read(HERE/'neutrality_first_001_completion.json')['verified_matches']==2
 if job['id']!='source':
  first=HERE/'native_clock.json'
  if first.exists():assert datetime.now(timezone.utc)<datetime.fromisoformat(read(first)['deadline_utc'])
 ledger.snapshot(extra=job)

def post(job):
 with (HERE/'post.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);return _post(job)

def _post(job):
 authorize(job);verified_tls();credential=token();runs=HERE/'runs';runs.mkdir(exist_ok=True)
 attempts=[p for p in runs.iterdir() if p.is_dir() and (p/'job01/post_once.lock').exists()]
 assert sum(not (p/'job01/recovered/inventory.json').exists() for p in attempts)<3,'local CPU pending3'
 attempt=runs/(str(len(list(runs.iterdir()))+1).zfill(3)+'_'+job['id']);spec=build.notebook(job,attempt,read(HERE/'clock.json'));folder=attempt/'job01';folder.mkdir()
 for ref in spec['dataset_inputs']:
  status=get(API+'/datasets/status/'+ref,credential);assert (status if isinstance(status,str) else status['status'])=='ready'
  # Dataset current version is checked from actual detail, not ready alone.
  candidates=[r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
  assert len(candidates)==1 and candidates[0]['currentVersionNumber']==1 and candidates[0]['isPrivate'],'Dataset version/privacy changed'
  save(folder/'dataset-detail.json',candidates[0])
 input_spec=dict(archived_input_proofs=spec['archived_input_proofs'])
 for ref in spec['kernel_inputs']:
  meta=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata'];assert meta['currentVersionNumber']==1
  save(folder/(ref.split('/')[-1]+'_metadata.json'),meta);input_status(input_spec,ref,credential,folder)
 rows,active=live_slots(credential,folder/'slots');assert len(active)<5,'service CPU5 reserved'
 assert sum(not p.get('reserved_cpu_only',False) for p in active)<3,'new CPU3 reserved'
 # 一覧原票を無損失圧縮して1MiB/jobへ計上する。内容・全行は省略しない。
 for p in folder.rglob('*.json'):
  if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
   p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
 numbers=[int(m[1]) for row in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',row['ref']))]
 numbers += [int(read(p/'job01/execution.json')['slug'].removeprefix('defence-ai')) for p in attempts]
 slug='defence-ai'+str(max(numbers)+1);nb=read(attempt/'notebook.ipynb')
 request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(nb,ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
 save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=job['all_raw_cap_bytes']+16*1024**2))
 save(folder/'request.json',request)
 assert ledger.bytes_under(attempt)<(16*1024**2 if job['id']=='source' else 700*1024),'preflight host fixed allowance exceeded'
 paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]
 subprocess.run(['git','add','--',*paths],check=True,cwd=ROOT)
 subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze v1.2.0 '+job['id']+' private CPU request','--',*paths],check=True,cwd=ROOT)
 if job['id']!='source' and not (HERE/'native_clock.json').exists():
  t=datetime.now(timezone.utc);save(HERE/'native_clock.json',dict(started_utc=t.isoformat(),deadline_utc=(t+timedelta(hours=12)).isoformat(),never_reset=True))
 (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
 req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
 with open_api(req,timeout=120) as response:result=json.loads(response.read())
 save(folder/'response.json',result);assert not result.get('error') and result['versionNumber']==1
 return attempt

def inspect(attempt):
 e=read(attempt/'job01/execution.json');credential=token();status=get(API+'/kernels/status?'+query(e['slug']),credential)
 save(attempt/'job01/latest-status.json',status)
 if status['status'] not in TERMINAL:return status['status'],None
 save(attempt/'watch_state.json',dict(status='recovering',remote_status=status['status'],started_utc=e['started_utc']))
 fetch(e['slug'],attempt/'job01/recovered')
 try:report=verify(attempt)
 except Exception as exc:
  save(attempt/'failure.json',dict(status='failed_all_raw_recovered',error_type=type(exc).__name__,inventory_sha256=sha(attempt/'job01/recovered/inventory.json'),at=stamp()))
  save(attempt/'watch_state.json',dict(status='failed',remote_status=status['status'],started_utc=e['started_utc'],all_api_recovered=True));raise
 save(attempt/'completion.json',report);ledger.snapshot();return status['status'],report

def verify(attempt):
 arc=attempt/'job01/recovered';inv=read(arc/'inventory.json');spec=read(attempt/'spec.json');job=read(attempt/'job.json');meta=read(arc/'metadata.json')
 assert read(arc/'status.json')['status']=='complete','remote execution failed; originals retained'
 assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
 assert meta['currentVersionNumber']==1 and meta['dockerImage']==spec['docker_image']
 assert set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
 assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}
 for n,pin in inv.items():
  p=(arc/n).resolve();assert p.is_relative_to(arc.resolve()) and sha(p)==pin['sha256'] and p.stat().st_size==pin['bytes']
 assert {n.removeprefix('files/') for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
 source=read(HERE/'source_manifest.json')
 if job['id']=='source':
  assert sha(arc/'files/v120_native_source.zip')==source['source_sha256'] and read(arc/'files/source_manifest.json')==source
  result=dict(status='all_raw_independently_verified',verified_matches=0,source_sha256=source['source_sha256'])
 else:
  roots=[p.parent for p in (arc/'files').rglob('summary.json') if p.parent.name.startswith('v120n_'+job['id']+'_')];assert len(roots)==1;root=roots[0]
  proof=read(root/'evidence_inventory.json')
  assert set(proof)=={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
  for n,pin in proof.items():
   p=(root/n).resolve();assert p.is_relative_to(root.resolve()) and sha(p)==pin['sha256'] and p.stat().st_size==pin['bytes']
  from audit_native import audit
  result=audit(root,job,source)
  cases=ledger.bytes_under(root/'matches');fixed=ledger.bytes_under(attempt)-cases
  assert fixed<=1024**2,'all API/host/fixed job evidence exceeds1MiB'
  assert ledger.bytes_under(attempt)<=job['all_raw_cap_bytes'],'normal full-raw reservation exceeded'
  result.update(run_root=str(root.resolve()),fixed_all_host_API_bytes=fixed)
 assert ledger.bytes_under(attempt)<=job['all_raw_cap_bytes'],'complete normal archive reservation exceeded'
 result.update(job=job['id'],kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(arc/'inventory.json'),performance_samples_added=0,at=stamp())
 save(attempt/'independent_checks.json',result);return result
