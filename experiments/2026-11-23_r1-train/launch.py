"""R1 学習の起動（D2探索と同一手順）。POST前にfreezeコミットとlockを残す。"""
from datetime import datetime,timezone
import gzip,json,re,shutil,subprocess,urllib.request
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from bootstrap_control import failure_details
import build,build_gpu
RUNS=HERE/'runs'

def free_slots(active):return 5-sum(not r.get('reserved_cpu_only',False) for r in active)

def post(job,serial=1):
    release=read(HERE/'release.json')
    for n,h in release['files_sha256'].items():assert sha(HERE/n)==h,n
    assert job in read(HERE/'plan.json')['jobs'] and job['cards']
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    assert shutil.disk_usage(HERE).free>=12*1024**3
    if job['requires']:assert all((HERE/'accepted'/(n+'.json')).exists() for n in job['requires'])
    attempt=RUNS/f"{job['id']}_{serial:02d}";assert not attempt.exists()
    credential=token();snap=HERE/'live/prepost'/f"{job['id']}_{serial}_{datetime.now(timezone.utc).strftime('%H%M%S')}"
    rows,active=live_slots(credential,snap/'slots')
    if job.get('gpu'):
        if sum(bool(r.get('enableGpu')) or r.get('unknown_hardware',False) for r in active)>=2:raise BlockingIOError('GPU slots full')  # GPU枠は最大2（CPUの5枠とは別）
    elif free_slots([r for r in active if not r.get('enableGpu')])<=0:raise BlockingIOError('CPU slots full')
    spec=(build_gpu if job.get('gpu') else build).notebook(job,attempt)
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
    used=[int(m[1]) for r in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    used+=[int(read(p)['slug'].removeprefix('defence-ai')) for p in RUNS.glob('*/job01/execution.json')]
    slug='defence-ai'+str(max(used)+1)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',
        isPrivate=True,enableGpu=bool(spec.get('gpu')),enableTpu=False,enableInternet=bool(spec.get('internet')),datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=job['all_raw_cap_bytes']))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    keep=[attempt/'job.json',attempt/'spec.json',folder/'execution.json']
    paths=[str(p.relative_to(ROOT)) for p in keep]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze R1 train '+job['id']+f' serial {serial} before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt
