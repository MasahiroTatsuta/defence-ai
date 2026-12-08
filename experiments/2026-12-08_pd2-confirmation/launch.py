"""PD2探索・追試の起動（PD探索〈experiments/2026-12-06_pd-exploration〉の起動と同一手順。違いは slug の接頭辞・数える lock・自分の lock・freezeコミットの文言と、
最後の項目〈入力の確認の通信の失敗のやり直し〉だけ）。POST前にfreezeコミットとlockを残す。
ほかの実験（E2L・EVF の探索・追試）と並行して動くので、次の点が EVL の起動と違う（E2・EVF と同じ点を含む）。
- slugは別の接頭辞（探索 defence-ai-pdy<番号>、追試 defence-ai-pdw<番号>）。ほかの controller の番号の取り方（defence-ai<数字>・defence-ai-e2x/e2c・defence-ai-fx/fc・defence-ai-pdx/pdc・defence-ai-rcx/rcc<番号>）と重ならない。
- 先に動いている実験へ枠を譲る：ほかの実行dirの controller が動いていて（controller.lock・controller_evf.lock・controller_pd.lock・controller_rc.lock のどれかを握っている）、まだ起動していない job がある
  実行dirの数を k とすると、空き枠が 1+k 以上のときだけ起動する（同じ一覧を見たほかの controller がそれぞれ1件POSTしても同時5枠を越えない）。
  PD2 の controller は controller_pd2.lock を使うので、E2・EVF・RC（どれも controller_pd2.lock を数えない）からは PD2 が見えず、
  どれも PD2 より先に枠を取る（優先は E2L → EVF → RC → PD2、pd2-design/design.md）。E2L の追試（E2C）は PD2 を数えて PD2 に譲る。値は job01/slot_policy.json に残す。
- POST前のfreezeコミットが git の index.lock で失敗したときだけ、3秒おきに20回までやり直す（ほかの controller のPOST前のコミットと重なったとき）
  （コミットの中身・順序は変えない。ほかの理由の失敗はそのまま止まる）。
- 空き枠の確認（自分の kernel の一覧、POST前・attempt dir を作る前）が通信の失敗（HTTPError などの OSError・一覧の不完全）で落ちたときは、
  20回続くまでは「枠が無い」と同じ扱いで次の周回（30秒後）にやり直す（live/listing_retry.json に記録）。12/05 15:35 JST に一覧の一時的な HTTPError で
  EVL・E2L の controller が止まり、約5〜6時間空いたことへの対処（EVF と同じ）。POST 以降の失敗の扱いは変えない。
- （PD2で足した）attempt dir を作った後の入力の確認（データセット・kernel の入力、freezeコミット・POSTの前）が通信の失敗（OSError・ValueError）で落ちたときは、
  POSTしていない attempt dir を live/unposted_<attempt>_<UTC>/ へ移し（消さない）、次の周回にやり直す（live/input_retry.json に記録）。
  空き枠の確認とは別に数え、入力の確認が通れば0に戻す。20回続いたら移したうえで元の例外を上げる（controller は新しい起動を止め、見張りも再開しない）。
  入力が ready でない等の AssertionError はこれまでどおりそのまま止まる（attempt dir は runs/ に残る）。12/06 08:37 JST に E2・EVF の controller が
  データセットの確認の 429 で止まり、実行中の job の回収が終わるまで新しい起動が止まったことへの対処。検査は test_launch_retry.py。"""
from datetime import datetime,timezone
import fcntl,gzip,json,re,shutil,subprocess,time,urllib.request
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from bootstrap_control import failure_details
import slot_gate
import build
from stage import PHASE
RUNS=HERE/'runs'
SLUG_PREFIX={'exploration':'defence-ai-pdy','confirmation':'defence-ai-pdw'}[PHASE]
LOCK_NAMES=('controller.lock','controller_evf.lock','controller_pd.lock','controller_rc.lock','controller_pd2.lock','controller_lc.lock','controller_e2c.lock','controller_evfc.lock')   # 追試（12/08）：ほかのどの controller にも譲る
LISTING_RETRY_LIMIT=20
LISTING_FAILURES=[0]   # 一覧の失敗が続いた回数（成功で0に戻す）
INPUT_RETRY_LIMIT=20
INPUT_FAILURES=[0]   # 入力の確認（attempt dir を作った後・POST前）の通信の失敗が続いた回数（入力の確認が通れば0に戻す。空き枠の確認の成功では戻さない）

def free_slots(active):return 5-sum(not r.get('reserved_cpu_only',False) for r in active)


def git(*args):
    """git を実行する。ほかのgitが index.lock を握っていて失敗したときだけ、3秒おきに20回までやり直す。"""
    for k in range(20):
        r=subprocess.run(['git',*args],cwd=ROOT,capture_output=True,text=True)
        if r.returncode==0:return
        if 'index.lock' not in (r.stderr or '') or k==19:raise subprocess.CalledProcessError(r.returncode,['git',*args],r.stdout,r.stderr)
        time.sleep(3)


def others_waiting():
    """この実行dir以外で、controller が動いていて（controller.lock・controller_evf.lock・controller_pd.lock・controller_rc.lock のどれかを握っている）、まだ起動していない job がある実行dir（読めなければ待っている扱い）。"""
    out=[]
    for lock in sorted(p for name in LOCK_NAMES for p in (ROOT/'experiments').glob('*/'+name)):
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
    gate=slot_gate.precheck(1+len(others_waiting()))   # 12/08：手元で数えて枠が足りない・共有の429待ちなら一覧を取らない（BlockingIOError、一覧の失敗に数えない）
    credential=token();snap=HERE/'live/prepost'/f"{job['id']}_{serial}_{datetime.now(timezone.utc).strftime('%H%M%S')}"
    try:rows,active=live_slots(credential,snap/'slots')
    except (OSError,ValueError) as exc:   # POST前・attempt dir を作る前の一覧の失敗（HTTPError は OSError）
        LISTING_FAILURES[0]+=1
        save(HERE/'live/listing_retry.json',dict(consecutive=LISTING_FAILURES[0],limit=LISTING_RETRY_LIMIT,last=failure_details(exc),job=job['id'],serial=serial,at=stamp()))
        if LISTING_FAILURES[0]<LISTING_RETRY_LIMIT:raise BlockingIOError('owner listing failed before POST; retry in the next loop') from exc
        raise
    LISTING_FAILURES[0]=0
    others=others_waiting();need=1+len(others);free=free_slots(active)
    if free<need:raise BlockingIOError('CPU slots full')
    spec=build.notebook(job,attempt)
    save(attempt/'job.json',dict(job,serial=serial));folder=attempt/'job01';folder.mkdir()
    shutil.move(str(snap/'slots'),str(folder/'slots'))
    save(folder/'slot_policy.json',dict(free_slots=free,needed=need,others_waiting=others,slug_prefix=SLUG_PREFIX,slot_gate=gate,at=stamp()))
    try:
        for ref in spec['dataset_inputs']:
            ready=get(API+'/datasets/status/'+ref,credential);assert (ready if isinstance(ready,str) else ready['status'])=='ready'
            found=[r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
            assert len(found)==1 and found[0]['isPrivate'] and found[0]['currentVersionNumber']==1;save(folder/'dataset.json',found[0])
        for ref in spec['kernel_inputs']:
            m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
            assert m['currentVersionNumber']==1 and m['isPrivate'];save(folder/(ref.split('/')[-1]+'_metadata.json'),m)
            input_status(spec,ref,credential,folder)
    except (OSError,ValueError) as exc:
        # PD2で足した：入力の確認（attempt dir を作った後、freezeコミット・post_once.lock・POSTの前）の通信の失敗。12/06 08:37 JST に E2・EVF の controller が
        # データセットの確認の 429 で止まり、実行中の job の回収が終わるまで新しい起動が止まった。POSTしていない attempt dir を live/ へ移し（消さない）、
        # 空き枠の確認の失敗と同じ数え方（20回続くまで）で次の周回にやり直す。AssertionError（入力が ready でない・非公開でない等）はこれまでどおり止まる。
        aside=HERE/'live'/f"unposted_{attempt.name}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')}"
        assert not aside.exists() and not any((folder/n).exists() for n in ('post_once.lock','execution.json','request.json','post.json'))
        shutil.move(str(attempt),str(aside))
        INPUT_FAILURES[0]+=1
        save(HERE/'live/input_retry.json',dict(consecutive=INPUT_FAILURES[0],limit=INPUT_RETRY_LIMIT,last=failure_details(exc),job=job['id'],serial=serial,at=stamp(),
                                               stage='input check after the attempt dir was prepared (never posted)',moved_to=str(aside.relative_to(HERE))))
        if INPUT_FAILURES[0]<INPUT_RETRY_LIMIT:raise BlockingIOError('input check failed before the freeze commit and POST; attempt moved aside; retry in the next loop') from exc
        raise
    INPUT_FAILURES[0]=0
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
    git('-c','gc.auto=0','commit','--quiet','-m',f'Freeze PD2 {PHASE} '+job['id']+f' serial {serial} before POST','--',*paths)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt
