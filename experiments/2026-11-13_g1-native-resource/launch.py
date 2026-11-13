from datetime import datetime,timezone
import gzip,json,re,shutil,subprocess,urllib.request,sys
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from bootstrap_control import failure_details,total
import build as build_comparison
RUNS=HERE/'runs'
MIB=1024**2

def preserve_unposted(attempt):
    if not attempt.exists():return
    assert not list(attempt.rglob('post_once.lock')),'refuse to reuse an already submitted attempt'
    target=HERE/'comparison_prepost_failures'/attempt.name
    index=1
    while target.with_name(target.name+'_'+str(index)).exists():index+=1
    target=target.with_name(target.name+'_'+str(index));target.parent.mkdir(parents=True,exist_ok=True)
    save(attempt/'unposted_preservation.json',dict(at=stamp(),no_POST_lock=True,reason='preflight folder preserved before retry; no push was issued'))
    attempt.rename(target)

def post(job,serial=1):
    release=read(HERE/'release.json')
    assert job in read(HERE/'plan.json')['jobs']
    assert not job.get('already_complete',False) and job['session_seconds']>0 and job['cards'],'virtual/empty/completed groups cannot POST'
    for n,h in release['files_sha256'].items():assert sha(HERE/n)==h,n
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    assert shutil.disk_usage(HERE).free>=12*1024**3
    attempt=RUNS/f"{job['id']}_{serial:02d}";preserve_unposted(attempt)
    debit=read(HERE/'budget.json')
    assert datetime.now(timezone.utc)<datetime.fromisoformat(debit['stage_deadline_utc'])
    duplicates=[read(f) for f in RUNS.glob('*/job.json') if read(f)['serial']>1]
    assert len(duplicates)+(serial>1)<=1
    from verify import reservation_check
    reservation_check()
    if serial>1:
        same=[j for j in duplicates if j['phase']==job['phase']]
        assert not same,'one retry per source/native category only'
    assert debit['native_released']
    if job['id']!='native_0_R0':assert read(HERE/'R0_first_pair_gate.json')['status']=='passed'
    if job['id'] not in ('native_0_R0','native_0_G1'):assert read(HERE/'G1_first_pair_gate.json')['status']=='passed'
    if job['phase']=='resource':
        assert read(HERE/'native_gate.json')['status']=='passed'
        if job['id']!='resource_0':assert read(HERE/'resource_first_gate.json')['status']=='passed'
    credential=token();snap=HERE/'live/comparison_prepost'/f"{job['id']}_{serial}"
    rows,active=live_slots(credential,snap/'slots')
    if len(active)>=5 or sum(not r.get('reserved_cpu_only',False) for r in active)>=3:raise BlockingIOError('CPU reservations full')
    spec=build_comparison.notebook(job,attempt)
    save(attempt/'job.json',dict(job,serial=serial));folder=attempt/'job01';folder.mkdir()
    shutil.move(str(snap/'slots'),str(folder/'slots'))
    for ref in spec['dataset_inputs']:
        ready=get(API+'/datasets/status/'+ref,credential);assert (ready if isinstance(ready,str) else ready['status'])=='ready'
        found=[r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
        assert len(found)==1 and found[0]['isPrivate'] and found[0]['currentVersionNumber']==1;save(folder/'dataset.json',found[0])
    for ref in spec['kernel_inputs']:
        m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert m['currentVersionNumber']==1 and m['isPrivate'];save(folder/(ref.split('/')[-1]+'_metadata.json'),m)
        input_status(spec,ref,credential,folder)
    rows,active=live_slots(credential,folder/'slots_final')
    if len(active)>=5 or sum(not r.get('reserved_cpu_only',False) for r in active)>=3:raise BlockingIOError('CPU reservations changed; preserve unposted folder')
    used=[int(m[1]) for r in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    used += [int(read(p)['slug'].removeprefix('defence-ai')) for p in RUNS.glob('*/job01/execution.json')]
    slug='defence-ai'+str(max(used)+1)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',
        isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=job['all_raw_cap_bytes']))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]+[str((HERE/'release.json').relative_to(ROOT))]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze G1 native-resource '+job['id']+' before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt
