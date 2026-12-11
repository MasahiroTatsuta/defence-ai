"""空き枠の確認（Kaggle の自分の kernel 一覧）の呼び出しを減らす部品（2026-12-08、E2C・EVFC の起動の前に足した）。
各実行dirに同じbytesで写して使う（正本は experiments/2026-12-06_api-429/slot_gate.py）。対戦・seed・判定・POST以降の手順は変えない。

1. 手元の数え（precheck）：controller の lock が握られている実行dir（と自分の dir）の runs/ から、POST済み（job01/post_once.lock）で
   全回収の済んでいない（recovery_done.json が無い）attempt を数える。POSTから session_seconds＋1時間を過ぎたものは数えない（Kaggle 側で必ず終わっている）。
   「数えた数＋要る枠（1＋譲る相手の数）」が5を超えるなら、一覧を取らずに BlockingIOError（「枠が無い」と同じ扱いで30秒後の周回へ）。
   数えた数は Kaggle の実際より多くはなっても（終わった job の回収待ち）、少なくなることは無い向きにしてあるので、起動が遅れることはあっても枠を越えることは無い。
   数えた数で足りるときは、これまでどおり一覧と状態の確認で実際の空き枠を数える（判断の基準は一覧のまま）。
2. 一覧の共有（shared_kernel_listing）：一覧の写しを experiments/2026-12-06_api-429/shared_listing/ に置き、120秒以内で、
   かつ写しを取り始めた後にどの実行dirでもPOST（post_once.lock の作成）が無ければ、その写しを使う。取り直しは共有の lock の中で1つの controller だけが行う。
3. 429の共有：一覧が 429 で失敗したら、Retry-After（無ければ120秒）を shared_listing/backoff.json に書き、その時刻までは precheck が
   一覧を取らずに BlockingIOError にする（一覧の失敗の連続回数には数えない）。
"""
import fcntl,json,shutil,time
from pathlib import Path
from urllib.error import HTTPError
from common import HERE,ROOT,read,save,stamp

LIMIT=5
SHARED_MAX_AGE=120
BACKOFF_DEFAULT=120
SESSION_MARGIN=3600
ALL_LOCK_NAMES=('controller.lock','controller_evf.lock','controller_pd.lock','controller_rc.lock','controller_pd2.lock','controller_lc.lock',
                'controller_e2c.lock','controller_evfc.lock','controller_pd2c.lock','controller_rcc.lock','controller_lcc.lock')
EXPERIMENTS=ROOT/'experiments'
SHARED=ROOT/'experiments/2026-12-06_api-429/shared_listing'


def held(lock):
    with lock.open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError:return True
        fcntl.flock(f,fcntl.LOCK_UN);return False


def alive_run_dirs():
    dirs={HERE}
    for name in ALL_LOCK_NAMES:
        for lock in EXPERIMENTS.glob('*/'+name):
            if lock.parent not in dirs and held(lock):dirs.add(lock.parent)
    return sorted(dirs)


def local_occupied(dirs,now):
    out=[]
    for d in dirs:
        for a in sorted((d/'runs').glob('*')):
            lock=a/'job01/post_once.lock'
            if not lock.exists() or (a/'recovery_done.json').exists():continue
            try:session=int(read(a/'job.json').get('session_seconds',21600))
            except Exception:session=21600
            age=now-lock.stat().st_mtime
            if age<session+SESSION_MARGIN:out.append(dict(attempt=str(a.relative_to(ROOT)),age_seconds=round(age)))
    return out


def backoff_until():
    p=SHARED/'backoff.json'
    try:return float(read(p)['not_before'])
    except Exception:return 0.0


def precheck(need):
    now=time.time();dirs=alive_run_dirs();occ=local_occupied(dirs,now);until=backoff_until()
    rec=dict(at=stamp(),limit=LIMIT,need=need,occupied=len(occ),attempts=occ,alive_dirs=[str(d.relative_to(ROOT)) for d in dirs],
             shared_backoff_remaining=max(0,round(until-now)))
    if until>now:rec['decision']='skip_listing_shared_429_backoff'
    elif len(occ)+need>LIMIT:rec['decision']='skip_listing_locally_full'
    else:rec['decision']='list'
    save(HERE/'live/slot_gate.json',rec)
    if rec['decision']!='list':raise BlockingIOError(rec['decision'])
    return rec


def newest_post():
    return max((p.stat().st_mtime for p in EXPERIMENTS.glob('*/runs/*/job01/post_once.lock')),default=0.0)


def note_429(exc):
    try:seconds=max(1.0,float(exc.headers.get('Retry-After')))
    except Exception:seconds=BACKOFF_DEFAULT
    until=max(backoff_until(),time.time()+max(seconds,BACKOFF_DEFAULT))
    save(SHARED/'backoff.json',dict(not_before=until,set_by=str(HERE.relative_to(ROOT)),at=stamp(),retry_after=exc.headers.get('Retry-After')))


def shared_kernel_listing(credential,dest,fetch):
    """fetch(kind,credential,dest) は platform_api.listing。返り値は一覧の行（従来の listing('kernels', ...) と同じ）。"""
    SHARED.mkdir(parents=True,exist_ok=True);dest.mkdir(parents=True,exist_ok=True)
    with (SHARED/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        meta_path=SHARED/'meta.json';meta=read(meta_path) if meta_path.exists() else None;now=time.time()
        if meta and 0<=now-meta['fetched_at']<SHARED_MAX_AGE and meta['fetched_at']>newest_post():
            rows=[]
            for name in meta['pages']:
                shutil.copyfile(SHARED/name,dest/name);rows.extend(read(dest/name))
            assert len(rows)==meta['rows'],'shared listing copy incomplete'
            save(dest/'shared_listing.json',dict(source='shared_copy',fetched_at=meta['fetched_at'],age_seconds=round(now-meta['fetched_at'],1),
                                                  fetched_by=meta['fetched_by'],rows=len(rows),at=stamp()))
            return rows
        if meta_path.exists():meta_path.unlink()
        start=time.time()
        try:rows=fetch('kernels',credential,dest)
        except HTTPError as exc:
            if exc.code==429:note_429(exc)
            raise
        for old in SHARED.glob('kernels-page*.json'):old.unlink()
        pages=sorted((p.name for p in dest.glob('kernels-page*.json')),key=lambda n:int(n[len('kernels-page'):-len('.json')]))
        for name in pages:shutil.copyfile(dest/name,SHARED/name)
        save(meta_path,dict(fetched_at=start,fetched_by=str(HERE.relative_to(ROOT)),pages=pages,rows=len(rows),at=stamp()))
        save(dest/'shared_listing.json',dict(source='fetched',fetched_at=start,rows=len(rows),at=stamp()))
        return rows
