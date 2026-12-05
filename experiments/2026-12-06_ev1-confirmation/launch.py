"""EV1探索・追試の起動（G2探索・V3・T1探索の準備と同一手順）。POST前にfreezeコミットとlockを残す。
追試だけの違い：空き枠の確認（自分の kernel の一覧、POST前・attempt dir を作る前）が通信の失敗（HTTPError などの OSError・一覧の不完全）で落ちたときは、
20回続くまでは「枠が無い」と同じ扱いで次の周回（30秒後）にやり直す（live/listing_retry.json）。12/05 15:35 JST に探索の controller が一覧の一時的な HTTPError で
止まり、約5〜6時間空いたことへの対処。POST 以降の失敗の扱いは変えない。"""
from datetime import datetime,timezone
import gzip,json,re,shutil,subprocess,urllib.request
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from bootstrap_control import failure_details
import build
RUNS=HERE/'runs'
LISTING_RETRY_LIMIT=20
LISTING_FAILURES=[0]   # 一覧の失敗が続いた回数（成功で0に戻す）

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
    try:rows,active=live_slots(credential,snap/'slots')
    except (OSError,ValueError) as exc:   # POST前・attempt dir を作る前の一覧の失敗（HTTPError は OSError）
        LISTING_FAILURES[0]+=1
        save(HERE/'live/listing_retry.json',dict(consecutive=LISTING_FAILURES[0],limit=LISTING_RETRY_LIMIT,last=failure_details(exc),job=job['id'],serial=serial,at=stamp()))
        if LISTING_FAILURES[0]<LISTING_RETRY_LIMIT:raise BlockingIOError('owner listing failed before POST; retry in the next loop') from exc
        raise
    LISTING_FAILURES[0]=0
    if free_slots(active)<=0:raise BlockingIOError('CPU slots full')
    spec=build.notebook(job,attempt)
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
        isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=job['all_raw_cap_bytes']))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    keep=[attempt/'job.json',attempt/'spec.json',folder/'execution.json']
    paths=[str(p.relative_to(ROOT)) for p in keep]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze EV1E '+job['id']+f' serial {serial} before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt
