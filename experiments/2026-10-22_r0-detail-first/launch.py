"""初回2戦専用POST・保存版照合・全回収。残6戦を起動する経路はない。"""
from datetime import datetime,timezone
import hashlib,json,re,shutil,socket,subprocess,sys,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import query,listing,live_slots,input_status,TERMINAL
from recover import codes,fetch
from build import notebook


def frozen():
    m=read(HERE/'build_manifest.json');v=read(HERE/'verification.json');s=read(HERE/'campaign.json')
    assert v['status']=='passed' and v['build_manifest_sha256']==sha(HERE/'build_manifest.json')
    assert m['campaign_sha256']==sha(HERE/'campaign.json')
    for n,h in m['sources_sha256'].items():assert sha(HERE/n)==h,n
    for n,h in m['implementation_files'].items():assert sha(HERE/'implementation'/n)==h,n
    assert len(s['jobs'])==1 and s['planned_matches']==2 and s['authorized_job_ids']==['first_pair']
    files=[HERE/n for n in m['sources_sha256']]+[HERE/'campaign.json',HERE/'build_manifest.json',HERE/'verification.json']
    subprocess.run(['git','diff','--exit-code','HEAD','--',*[str(p.relative_to(ROOT)) for p in files]],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    return s


def resource(spec,state):
    job=spec['jobs'][0];item=state['jobs'][job['id']];chosen=item.get('accepted_attempt')
    if not chosen and item['attempts']:chosen=item['attempts'][-1]
    extras=0
    for name in item['attempts']:
        if name==chosen:continue
        p=HERE/name/'job01/recovered/inventory.json'
        extras+=sum(x['bytes'] for x in read(p).values())+p.stat().st_size if p.exists() else job['all_raw_lease_bytes']
    current=item.get('accepted_raw_bytes',job['all_raw_lease_bytes'])
    b=spec['budget'];total=b['baseline_retained_bytes']+b['future_remaining_reserved_bytes']+current+max(b['retry_reserved_bytes'],extras)
    return dict(total_reserved_bytes=total,cap_bytes=b['cap_bytes'],fits=total<=b['cap_bytes'],extra_retained_or_reserved_bytes=extras)


def metadata_matches(meta,spec,release):
    assert meta['currentVersionNumber']==1 and meta['isPrivate']
    assert all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and meta['datasetDataSources']==[spec['dataset_input']]
    assert set(meta['kernelDataSources'])==set(spec['kernel_inputs'])
    assert meta['language']=='python' and meta['kernelType']=='notebook'


def preflight(job,state,attempt):
    spec=frozen();assert job==spec['jobs'][0]
    dest=attempt/'job01';snap=dest/'preflight';snap.mkdir(parents=True)
    assert datetime.now(timezone.utc)<datetime.fromisoformat(spec['stage_deadline_utc'])
    assert shutil.disk_usage(ROOT).free>=spec['budget']['min_free_bytes']
    reserve=resource(spec,state);assert reserve['fits']
    credential=token();owned,active=live_slots(credential,snap)
    if len(active)>=5:raise BlockingIOError('five Kaggle slots occupied')
    for ref in spec['kernel_inputs']:
        data=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential);save(snap/(ref.split('/')[-1]+'.json'),data['metadata'])
        assert data['metadata']['currentVersionNumber']==1
        if ref==spec['kernel_inputs'][0]:assert data['metadata']['dockerImage']==spec['docker_image']
        input_status(spec,ref,credential,snap)
    datasets=listing('datasets',credential,snap);target,=[r for r in datasets if r['ref']==spec['dataset_input']]
    assert target['currentVersionNumber']==1 and target['isPrivate']
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential);save(snap/'dataset-status.json',ready)
    assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
    b=spec['budget'];lease=job['all_raw_lease_bytes']
    allocation=dict(status='reserved',stage='first_pair',plan_sha256=spec['detail_plan_sha256'],build_manifest_sha256=spec['detail_build_sha256'],
        retained_bytes=b['baseline_retained_bytes']+reserve['extra_retained_or_reserved_bytes'],stage_all_raw_lease_bytes=lease,
        other_active_reservations_bytes=b['future_remaining_reserved_bytes'],retry_reserved_bytes=lease,
        deadline_utc=spec['stage_deadline_utc'])
    allocation['total_reserved_bytes']=sum(allocation[k] for k in ('retained_bytes','stage_all_raw_lease_bytes','other_active_reservations_bytes','retry_reserved_bytes'))
    assert allocation['total_reserved_bytes']<=b['cap_bytes']
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    numbers += [int(read(p)['slug'].removeprefix('defence-ai')) for p in (HERE/'runs').glob('*/job01/execution.json')]
    release=dict(gates={},resource_reservation=reserve,allocation=allocation)
    notebook(spec,job,release,attempt)
    save(dest/'execution.json',dict(status='preflight_passed',slug='defence-ai'+str(max(numbers)+1),version=1,job=1,job_id=job['id'],checked_at=stamp(),notebook_sha256=sha(attempt/'notebook.ipynb'),spec_sha256=sha(attempt/'spec.json'),release_sha256=sha(attempt/'release.json'),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()))
    save(snap/'resource_reservation.json',reserve)


def commit_attempt(attempt):
    paths=[str((attempt/n).relative_to(ROOT)) for n in ('notebook.ipynb','spec.json','job.json','release.json','job01/execution.json')]
    subprocess.run(['git','add','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze R0 mission first-pair attempt '+attempt.name,'--',*paths],cwd=ROOT,check=True)


def current(attempt):
    attempt=Path(attempt);dest=attempt/'job01';e=read(dest/'execution.json');spec=read(attempt/'spec.json');credential=token()
    pulled=get(API+'/kernels/pull?'+query(e['slug']),credential);metadata_matches(pulled['metadata'],spec,read(attempt/'release.json'))
    assert codes(json.loads(pulled['blob']['source']))==codes(read(attempt/'notebook.ipynb'))
    if (dest/'response.json').exists():assert pulled['metadata']['id']==read(dest/'response.json')['kernelId']
    status=get(API+'/kernels/status?'+query(e['slug']),credential)
    save(dest/'latest-metadata.json',pulled['metadata']);save(dest/'latest-status.json',status);return status


def push(attempt):
    spec=frozen();dest=attempt/'job01';e=read(dest/'execution.json')
    assert e['notebook_sha256']==sha(attempt/'notebook.ipynb') and e['spec_sha256']==sha(attempt/'spec.json') and e['release_sha256']==sha(attempt/'release.json')
    request=dict(id=0,slug=OWNER+'/'+e['slug'],newTitle=e['slug'],text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=[spec['dataset_input']],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=14400,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(dest/'request.json',request)
    with (dest/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp()))
    call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+token(),'Content-Type':'application/json'})
    with open_api(call,timeout=120) as response:result=json.loads(response.read())
    save(dest/'response.json',result);assert not result.get('error') and result.get('versionNumber')==1
    return current(attempt)


def recover(attempt):
    attempt=Path(attempt);dest=attempt/'job01';e=read(dest/'execution.json');status=current(attempt)
    assert status['status'] in TERMINAL
    fetch(e['slug'],dest/'recovered')
    if status['status']!='complete':raise ValueError('failed Notebook raw retained')
    from audit import verify
    report=verify(attempt);save(dest/'recovery_report.json',report)
    inv=dest/'recovered/inventory.json';size=sum(v['bytes'] for v in read(inv).values())+inv.stat().st_size
    assert size<=read(attempt/'job.json')['all_raw_lease_bytes']
    return report,size


verified_tls();socket.setdefaulttimeout(45)
