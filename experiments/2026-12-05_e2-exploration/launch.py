"""E2探索・追試の起動（EVL探索と同一手順）。POST前にfreezeコミットとlockを残す。
EVL探索（experiments/2026-12-05_ev1-exploration）と並行して動くので、次の2点だけEVLの起動と違う。
- slugは別の接頭辞（探索 defence-ai-e2x<番号>、追試 defence-ai-e2c<番号>）。EVLのcontrollerの番号の取り方（defence-ai<数字>）と重ならない。
- ほかの実行dirの controller が動いていて（controller.lock を握っている）、まだ起動していない job があるあいだは、空き枠が2以上のときだけ起動する
  （最後の1枠を先に動いている実験へ譲り、同時のPOSTで同時5枠を越えるのを避ける）。どちらの値も job01/slot_policy.json に残す。
- POST前のfreezeコミットは、ほかのcontroller（や手元の作業）のgitと同時になって index.lock で失敗したときだけ、3秒おきに20回まで同じコマンドをやり直す
  （コミットの中身・順序は変えない。ほかの理由の失敗はそのまま止まる）。"""
from datetime import datetime,timezone
import fcntl,gzip,json,re,shutil,subprocess,time,urllib.request
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from bootstrap_control import failure_details
import build
from stage import PHASE
RUNS=HERE/'runs'
SLUG_PREFIX={'exploration':'defence-ai-e2x','confirmation':'defence-ai-e2c'}[PHASE]

def free_slots(active):return 5-sum(not r.get('reserved_cpu_only',False) for r in active)


def git(*args):
    """git を実行する。ほかのgitが index.lock を握っていて失敗したときだけ、3秒おきに20回までやり直す。"""
    for k in range(20):
        r=subprocess.run(['git',*args],cwd=ROOT,capture_output=True,text=True)
        if r.returncode==0:return
        if 'index.lock' not in (r.stderr or '') or k==19:raise subprocess.CalledProcessError(r.returncode,['git',*args],r.stdout,r.stderr)
        time.sleep(3)


def others_waiting():
    """この実行dir以外で、controller が動いていて（controller.lock を握っている）、まだ起動していない job がある実行dir（読めなければ待っている扱い）。"""
    out=[]
    for lock in sorted((ROOT/'experiments').glob('*/controller.lock')):
        d=lock.parent
        if d==HERE:continue
        with lock.open('a') as f:
            try:fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except BlockingIOError:alive=True
            else:
                alive=False;fcntl.flock(f,fcntl.LOCK_UN)
        if not alive:continue
        try:
            jobs={j['id'] for j in read(d/'plan.json')['jobs']};launched={read(p)['id'] for p in (d/'runs').glob('*/job.json')}
            waiting=bool(jobs-launched)
        except Exception:waiting=True
        if waiting:out.append(str(d.relative_to(ROOT)))
    return out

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
    others=others_waiting();need=2 if others else 1;free=free_slots(active)
    if free<need:raise BlockingIOError('CPU slots full')
    spec=build.notebook(job,attempt)
    save(attempt/'job.json',dict(job,serial=serial));folder=attempt/'job01';folder.mkdir()
    shutil.move(str(snap/'slots'),str(folder/'slots'))
    save(folder/'slot_policy.json',dict(free_slots=free,needed=need,others_waiting=others,slug_prefix=SLUG_PREFIX,at=stamp()))
    for ref in spec['dataset_inputs']:
        ready=get(API+'/datasets/status/'+ref,credential);assert (ready if isinstance(ready,str) else ready['status'])=='ready'
        found=[r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
        assert len(found)==1 and found[0]['isPrivate'] and found[0]['currentVersionNumber']==1;save(folder/'dataset.json',found[0])
    for ref in spec['kernel_inputs']:
        m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert m['currentVersionNumber']==1 and m['isPrivate'];save(folder/(ref.split('/')[-1]+'_metadata.json'),m)
        input_status(spec,ref,credential,folder)
    used=[int(m[1]) for r in rows if (m:=re.fullmatch(OWNER+'/'+SLUG_PREFIX+r'(\d+)',r['ref']))]
    used+=[int(read(p)['slug'].removeprefix(SLUG_PREFIX)) for p in RUNS.glob('*/job01/execution.json')]
    slug=SLUG_PREFIX+str(max(used,default=0)+1)
    assert re.fullmatch(SLUG_PREFIX+r'[1-9]\d*',slug) and not re.fullmatch(r'defence-ai\d+',slug)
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
    git('add','-f','--',*paths)
    git('-c','gc.auto=0','commit','--quiet','-m','Freeze E2E '+job['id']+f' serial {serial} before POST','--',*paths)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt
