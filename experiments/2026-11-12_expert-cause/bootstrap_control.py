"""One private CPU bootstrap with all-output recovery. No training or performance POST.

At 300 seconds without saved progress, retry the same frozen notebook under a new
ID within CPU3 and three-attempt reservation. Keep watching/recovering every old ID.
"""
from datetime import datetime, timezone
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request
from common import HERE, ROOT, OWNER, read, save, sha, stamp, verified_tls
from platform_api import live_slots, query, listing, input_status
from transport import API, get, token, open_api
from recover import fetch, codes
import build_bootstrap

MIB = 1024**2
TERMINAL = {'complete', 'error', 'cancelAcknowledged'}
DATA_FILES = ('authorization.json','budget.json','protocol.json','clock.json','seed_binding.json','model_fixture.json.gz')


def failure_details(exc):
    return dict(error_type=type(exc).__name__,at=stamp(),
                frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name)
                        for f in traceback.extract_tb(exc.__traceback__)])


def total(path):
    return sum(p.stat().st_size for p in path.rglob('*') if p.is_file())


def wants_retry(attempt, remote, now=None):
    if remote.get('status') in TERMINAL or (attempt/'recovery_done.json').exists():
        return False
    e=read(attempt/'job01/execution.json')
    live=read(attempt/'live/state.json') if (attempt/'live/state.json').exists() else {}
    last=datetime.fromisoformat(live.get('last_event_utc',e['started_utc']))
    return ((now or datetime.now(timezone.utc))-last).total_seconds()>=300


def post(index):
    release = read(HERE/'bootstrap_release.json')
    for name, digest in release['code_sha256'].items():
        assert sha(HERE/name) == digest, 'frozen source changed: '+name
    for name, digest in release['data_sha256'].items():
        assert sha(HERE/name) == digest, 'frozen conditions changed: '+name
    assert read(HERE/'authorization.json')['scope'][0] == 'private Source'
    assert read(HERE/'budget.json')['GPU_new_reserved_seconds'] == 14400
    assert index <= 3 and shutil.disk_usage(HERE).free >= 12*1024**3
    assert datetime.now(timezone.utc) < datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    runs = HERE/'bootstrap_runs'
    # Source16MiB + two duplicate32MiB leases stay inside the extra102MiB retry pool.
    assert total(runs) + total(HERE/'bootstrap_failures') + 32*MIB <= 16*MIB + 102*MIB
    attempt = runs/('%03d' % index)
    build_bootstrap.build(attempt)
    folder = attempt/'job01'
    folder.mkdir()
    spec = read(attempt/'spec.json')
    credential = token()
    for ref in spec['dataset_inputs']:
        status = get(API+'/datasets/status/'+ref, credential)
        assert (status if isinstance(status,str) else status['status']) == 'ready'
        matches = [r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
        assert len(matches)==1 and matches[0]['currentVersionNumber']==1 and matches[0]['isPrivate']
        save(folder/'dataset-detail.json',matches[0])
    for ref in spec['kernel_inputs']:
        metadata = get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert metadata['currentVersionNumber']==1 and metadata['isPrivate']
        save(folder/(ref.split('/')[-1]+'_metadata.json'),metadata)
        input_status(spec,ref,credential,folder)
    rows, active = live_slots(credential,folder/'slots')
    if len(active)>=5 or sum(not r.get('reserved_cpu_only',False) for r in active)>=3:
        raise BlockingIOError('CPU service/new reservation exhausted')
    numbers=[int(m[1]) for row in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',row['ref']))]
    numbers += [int(read(p)['slug'].removeprefix('defence-ai')) for p in runs.glob('*/job01/execution.json')]
    slug='defence-ai'+str(max(numbers)+1)
    notebook=read(attempt/'notebook.ipynb')
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(notebook,ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],
        modelDataSources=[],sessionTimeoutSeconds=3600,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=32*MIB))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0))
            p.unlink()
    paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]
    paths += [str((HERE/'bootstrap_release.json').relative_to(ROOT)),str((HERE/'bootstrap_safety.json').relative_to(ROOT))]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze contextual residual private CPU bootstrap request','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n')
    save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',
                              headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:
            reply=json.loads(response.read())
        save(folder/'response.json',reply)
        assert not reply.get('error') and reply['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',version=1,at=stamp()))
    except Exception as exc:
        # A lost reply is not evidence of rejection. Start saved-version monitoring below.
        save(folder/'post_exception.json',dict(error_type=type(exc).__name__,acceptance_unknown=True))
    return attempt


def verify(attempt):
    archive=attempt/'job01/recovered'
    inv=read(archive/'inventory.json')
    spec=read(attempt/'spec.json')
    meta=read(archive/'metadata.json')
    assert set(inv)=={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inv.items():
        path=(archive/n).resolve()
        assert path.is_relative_to(archive.resolve()) and path.stat().st_size==pin['bytes'] and sha(path)==pin['sha256']
    assert {n[6:] for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(archive/'output-list.json')}
    assert read(archive/'status.json')['status']=='complete'
    assert meta['currentVersionNumber']==1 and meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(archive/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    roots=list((archive/'files').rglob('zero_manifest.json'))
    assert len(roots)==1
    out=roots[0].parent
    proof=read(out/'evidence_inventory.json')
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
    for n,pin in proof.items():
        assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    contract=read(out/'contract/model_contract.json')
    assert contract['status']=='passed' and contract['base_state_tensors']==315
    for key in ('initial_checkpoint_saved_before_artificial_update','exact_zero_logits_hidden_RNG','constructor_RNG_equal',
                'artificial_adapter_update_finite','base_all_tensors_unchanged','base_gradients_absent','target_unchanged',
                'action_masks_preserved','bounded_delta','updated_strict_CPU_reload','contextual_features_permutation_equal'):
        assert contract[key] is True,key
    assert contract['fixture_sha256']==spec['extension_sha256']['model_fixture.json.gz']
    assert sha(out/'contract/initial_model.pth')==contract['initial_checkpoint_sha256']
    manifest=read(roots[0])
    assert manifest['model_contract_sha256']==sha(out/'contract/model_contract.json')
    import zipfile
    package=out/'SwitchResidual_zero.zip'
    assert sha(package)==manifest['zip_sha256']
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None and len(z.namelist())==14 and all(Path(n).name==n for n in z.namelist())
        assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==manifest['members_sha256']
    assert total(attempt)<=16*MIB, 'successful source/full raw reservation exceeded'
    return dict(status='CPU_contract_and_initial_package_all_recovered',at=stamp(),
                kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],version=1,
                raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values()),
                output_root=str(out),inventory_sha256=sha(archive/'inventory.json'),
                zero_zip_sha256=manifest['zip_sha256'],new_training=0,new_matches=0,
                native_sampling_and_training_still_pending=True)


def main():
    verified_tls()
    safety=read(HERE/'bootstrap_safety.json')
    assert safety['status']=='passed_before_first_POST'
    for name,pin in safety['code_sha256'].items():assert sha(HERE/name)==pin
    runs=HERE/'bootstrap_runs'
    runs.mkdir(exist_ok=True)
    assert not list(runs.iterdir()), 'existing attempts: recover/adopt explicitly; never duplicate POST'
    assert read(HERE/'live/seed_completion.json')['status']=='all_seed_audits_passed'
    release=HERE/'bootstrap_release.json'
    assert not release.exists()
    save(release,dict(code_sha256={p.name:sha(p) for p in HERE.glob('*.py')},
                     data_sha256={n:sha(HERE/n) for n in DATA_FILES},at=stamp(),scope='bootstrap_only'))
    state_path=HERE/'live/bootstrap_state.json'
    attempts=[]
    followers={}
    failure=False
    success=None
    pending_post=True
    while True:
        # A job may have become terminal during the sleep: recover it before any retry.
        if pending_post and attempts:
            for old in attempts:
                if (old/'recovery_done.json').exists():continue
                try:
                    e=read(old/'job01/execution.json')
                    fresh=get(API+'/kernels/status?'+query(e['slug']),token())
                    save(old/'status.json',fresh)
                    if not wants_retry(old,fresh):pending_post=False
                except OSError:
                    pass  # transport success is never saved-version progress
        if pending_post and not failure and success is None:
            try:
                attempt=post(len(attempts)+1)
                attempts.append(attempt)
                e=read(attempt/'job01/execution.json')
                with (attempt/'follow.log').open('ab') as log:
                    followers[str(attempt)]=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),
                        '--kernel',OWNER+'/'+e['slug'],'--version','1','--out',str(attempt/'live')],
                        stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
            except Exception as exc:
                failure=True
                save(HERE/'live/bootstrap_post_gate_error.json',dict(failure_details(exc),old_attempts_still_monitored=True))
            pending_post=False
        pending=[]
        for attempt in attempts:
            if (attempt/'recovery_done.json').exists():continue
            e=read(attempt/'job01/execution.json')
            try:
                remote=get(API+'/kernels/status?'+query(e['slug']),token())
                save(attempt/'status.json',remote)
            except OSError as exc:
                save(attempt/'connection_note.json',dict(error_type=type(exc).__name__,at=stamp()))
                remote=dict(status='unknown')
            if remote['status'] in TERMINAL:
                try:
                    fetch(e['slug'],attempt/'job01/recovered')
                    try:
                        report=verify(attempt)
                    except Exception as exc:
                        report=dict(failure_details(exc),status='failed_all_raw_recovered')
                        failure=True
                    save(attempt/'recovery_done.json',report)
                    if report['status']=='CPU_contract_and_initial_package_all_recovered' and success is None:success=report
                    follower=followers.get(str(attempt))
                    if follower is not None and follower.poll() is None:follower.terminate()
                except Exception as exc:
                    save(attempt/'recovery_error.json',failure_details(exc))
                    failure=True
                    pending.append(attempt)
            else:
                pending.append(attempt)
                live=read(attempt/'live/state.json') if (attempt/'live/state.json').exists() else {}
                last=datetime.fromisoformat(live.get('last_event_utc',e['started_utc']))
                if (datetime.now(timezone.utc)-last).total_seconds()>=300 and not (attempt/'retry_required.json').exists():
                    save(attempt/'retry_required.json',dict(at=stamp(),last_saved_progress_utc=last.isoformat(),API_running_not_progress=True))
                    if len(attempts)<3 and success is None and not failure:pending_post=True
        save(state_path,dict(status='monitoring' if pending else ('review_required' if failure else 'complete'),
                             pending=[str(p) for p in pending],attempts=len(attempts),at=stamp(),new_GPU=0,pid=os.getpid()))
        if not pending and not pending_post:
            if success is not None and not failure:
                save(HERE/'bootstrap_completion.json',dict(success,all_attempts_recovered=True))
            return
        time.sleep(30)


if __name__=='__main__':
    with (HERE/'bootstrap.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
