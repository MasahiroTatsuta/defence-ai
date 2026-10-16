"""261の原票で既知psutil不備を確認した場合だけ、修正済みretry2の4戦へ進む。"""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-10-17_pool-runtime-retry1'
NEW=ROOT/'experiments/2026-10-17_pool-runtime-retry2'


def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat()
def save(path,value):
    tmp=path.with_suffix('.saving');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n');tmp.replace(path)
def command(*args,timeout=1800):subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,check=True,timeout=timeout)
def commit(paths,message):
    names=[str(p.relative_to(ROOT)) for p in paths]
    subprocess.run(['git','add','--',*names],cwd=ROOT,check=True)
    if subprocess.check_output(['git','diff','--name-only','HEAD','--',*names],cwd=ROOT,text=True):
        subprocess.run(['git','commit','--only','-m',message,'--',*names],cwd=ROOT,check=True)


def known_failure():
    # launch statusは最新の保存版/実4セル/CPU/Private/offline/image/Inputまで照合する。
    command(OLD/'launch.py','status','--job','1')
    assert read(OLD/'job01/latest-status.json')['status']=='error'
    archive=OLD/'job01/recovered';inventory=read(archive/'inventory.json')
    actual={str(p.relative_to(archive)):p for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    assert set(inventory)==set(actual)
    for name,p in actual.items():assert p.stat().st_size==inventory[name]['bytes'] and sha(p)==inventory[name]['sha256']
    logs=[p for p in (archive/'files').rglob('compare.log')]
    assert len(logs)==1
    text=logs[0].read_text()
    assert "No module named 'psutil'" in text and 'compare_cpu.py' in text and 'runtime.py' in text
    assert not list((archive/'files').rglob('metrics.json')), 'native cards already started; no automatic retry'
    assert read(archive/'status.json')['status']=='error' and not (OLD/'job02/post_once.lock').exists()
    receipt=dict(status='known_dependency_failure_verified',kernel_ref=read(archive/'metadata.json')['ref'],
                 original_files=len(actual)+1,original_bytes=sum(p.stat().st_size for p in archive.rglob('*') if p.is_file()),
                 inventory_sha256=sha(archive/'inventory.json'),native_started=0,verified_matches=0,
                 cause='CPU comparator imported host runtime requiring unavailable psutil',checked_at=stamp())
    save(HERE/'retry1_failure_verification.json',receipt)
    commit([OLD/'job01',HERE/'retry1_failure_verification.json'],'Preserve all adapter retry 261 dependency failure originals before next launch')


def main():
    pidpath=HERE/'continue.pid'
    if pidpath.exists():
        try:os.kill(int(pidpath.read_text()),0)
        except ProcessLookupError:pass
        else:raise RuntimeError('continuation monitor already alive')
    pidpath.write_text(str(os.getpid()))
    awake=subprocess.Popen(['/usr/bin/caffeinate','-ims','-w',str(os.getpid())])
    state=dict(status='waiting_previous_recovery',pid=os.getpid(),caffeinate_pid=awake.pid,started_utc=stamp(),
               scope='known dependency fix only; four adapter diagnostics; no GPU/performance/submission')
    deadline=time.monotonic()+86400
    try:
        save(HERE/'continuation_state.json',state)
        while True:
            prior=read(OLD/'watch_state.json')
            if prior['status'] in ('complete','stopped'):break
            if time.monotonic()>deadline:raise TimeoutError('24h continuation budget exceeded')
            time.sleep(30)
        # 旧監視のfinallyにある原本/state commitが終わるまで、Git操作を重ねない。
        for _ in range(60):
            try:os.kill(prior['pid'],0)
            except ProcessLookupError:break
            time.sleep(.5)
        else:raise RuntimeError('previous monitor has not exited; preserve state and stop')
        if prior['status']=='complete':
            command(HERE/'audit_retry.py','--run-dir',OLD)
            state.update(status='complete',verified_matches=4,run_dir=str(OLD))
        else:
            known_failure()
            state.update(status='starting_verified_fix',run_dir=str(NEW));save(HERE/'continuation_state.json',state)
            command(NEW/'launch.py','preflight','--job','1')
            commit([NEW/'job01/execution.json',NEW/'job01/preflight'],'Pin stdlib CPU adapter retry before one-time POST')
            command(NEW/'launch.py','push','--job','1')
            commit([NEW/'job01'],'Record accepted stdlib CPU adapter retry')
            state.update(status='monitoring_four_matches');save(HERE/'continuation_state.json',state)
            command(NEW/'watch.py',timeout=max(1,deadline-time.monotonic()))
            assert read(NEW/'watch_state.json')['status']=='complete'
            command(HERE/'audit_retry.py','--run-dir',NEW)
            state.update(status='complete',verified_matches=4)
        commit([p for p in HERE.glob('*_audit.json')]+[p for p in HERE.glob('*-latest-api.json')],
               'Record independent all-originals API and neutrality audit')
    except BaseException as exc:
        state.update(status='stopped',reason=type(exc).__name__+': '+str(exc))
        raise
    finally:
        state['finished_utc']=stamp();save(HERE/'continuation_state.json',state)
        awake.terminate()
        commit([HERE/'continuation_state.json'],'Record adapter recovery continuation completion or stop')


if __name__=='__main__':main()
