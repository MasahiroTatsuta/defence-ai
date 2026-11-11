"""Native12 controller: first paired block recovered before up to three new CPU jobs.

Polling/SSE/recovery use scripts only. Failed original outputs remain archived.
Duplicate jobs consume the separately reserved retry bytes and never add samples.
"""
from datetime import datetime,timezone
import fcntl,gzip,json,os,re,shutil,subprocess,sys,time,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from platform_api import live_slots,query,listing,input_status
from transport import API,get,token,open_api
from recover import fetch,codes
from bootstrap_control import failure_details,total,wants_retry,TERMINAL
import build_native

MIB=1024**2
RUNS=HERE/'native_runs'


def assert_release():
    release=read(HERE/'native_release.json')
    for name,digest in release['files_sha256'].items():assert sha(HERE/name)==digest,name
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    assert shutil.disk_usage(HERE).free>=12*1024**3


def post(block,serial):
    assert_release()
    # Full reservations, including queued/unknown jobs; prior bootstrap retries share this pool.
    old_retry=total(HERE/'bootstrap_failures')+max(0,total(HERE/'bootstrap_runs')-16*MIB)
    duplicates=sum(1 for p in RUNS.glob('*/job.json') if read(p)['attempt_serial']>1)
    assert old_retry+(duplicates+(serial>1))*17*MIB<=102*MIB
    credential=token()
    stage=HERE/'live/native_prepost'/f'{block:02d}_{serial:02d}'
    rows,active=live_slots(credential,stage/'slots')
    if len(active)>=5 or sum(not r.get('reserved_cpu_only',False) for r in active)>=3:
        raise BlockingIOError('CPU service/new reservation exhausted')
    attempt=RUNS/f'{block:02d}_{serial:02d}'
    build_native.notebook(block,attempt)
    job=read(attempt/'job.json');job.update(block=block,attempt_serial=serial);save(attempt/'job.json',job)
    folder=attempt/'job01';folder.mkdir()
    shutil.move(str(stage/'slots'),str(folder/'slots'))
    spec=read(attempt/'spec.json')
    for ref in spec['dataset_inputs']:
        status=get(API+'/datasets/status/'+ref,credential)
        assert (status if isinstance(status,str) else status['status'])=='ready'
        found=[r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
        assert len(found)==1 and found[0]['currentVersionNumber']==1 and found[0]['isPrivate']
        save(folder/'dataset-detail.json',found[0])
    for ref in spec['kernel_inputs']:
        metadata=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert metadata['currentVersionNumber']==1 and metadata['isPrivate']
        save(folder/(ref.split('/')[-1]+'_metadata.json'),metadata)
        input_status(spec,ref,credential,folder)
    # Recheck actual capacity immediately before POST after Input verification.
    rows,active=live_slots(credential,folder/'slots_final')
    assert len(active)<5 and sum(not r.get('reserved_cpu_only',False) for r in active)<3
    used=[int(m[1]) for r in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    used += [int(read(p)['slug'].removeprefix('defence-ai')) for p in RUNS.glob('*/job01/execution.json')]
    slug='defence-ai'+str(max(used)+1)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=17*MIB))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]
    paths.append(str((HERE/'native_release.json').relative_to(ROOT)))
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze residual native paired block before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n')
    save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    request=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',
        headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(request,timeout=120) as response:reply=json.loads(response.read())
        save(folder/'response.json',reply)
        assert not reply.get('error') and reply['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',version=1,at=stamp()))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt


def verify(attempt):
    archive=attempt/'job01/recovered';inv=read(archive/'inventory.json');spec=read(attempt/'spec.json');job=read(attempt/'job.json')
    assert set(inv)=={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inv.items():
        p=(archive/n).resolve()
        assert p.is_relative_to(archive.resolve()) and sha(p)==pin['sha256'] and p.stat().st_size==pin['bytes']
    assert {n[6:] for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(archive/'output-list.json')}
    meta=read(archive/'metadata.json')
    assert read(archive/'status.json')['status']=='complete'
    assert meta['currentVersionNumber']==1 and meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(archive/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    roots=list((archive/'files').rglob('evidence_inventory.json'));assert len(roots)==1;out=roots[0].parent
    proof=read(roots[0]);assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
    assert read(out/'extension_binding.json')['files_sha256']==spec['extension_sha256']
    sys.path.insert(0,str(build_native.PARENT/'helpers'))
    from check_result import check
    reports=[]
    for card in job['cards']:
        dest=out/'matches'/card['card_id'];assert read(dest/'card.json')==card
        report=check(dest,card);assert report==read(dest/'check.json')
        for filename in ('replay.json','zero_replay.json'):
            r=read(dest/filename)
            assert r['status']=='passed' and r['exact_policy_actions_NN_hidden_RNG'] and r['combined_both_teams_order']
            assert r['input_sha256']==sha(dest/'calls.jsonl.gz')
            assert len(r['proofs'])==2 and r['proofs'][0]['calls']>0
            assert r['proofs'][0]['output_sha256']==r['proofs'][1]['output_sha256']
        assert read(dest/'replay.json')['proofs'][0]['output_sha256']==read(dest/'zero_replay.json')['proofs'][0]['output_sha256']
        reports.append(report)
    assert len(reports)==2 and total(attempt)<=17*MIB
    return dict(status='native_pair_passed',at=stamp(),block=job['block'],reports=reports,
                raw_bytes=sum(x['bytes'] for x in inv.values()),raw_files=len(inv),inventory_sha256=sha(archive/'inventory.json'),
                exact_cross_package_action_NN_hidden_RNG=True,performance_samples_added=0)


def main():
    verified_tls()
    if not os.environ.get('SSL_CERT_FILE'):
        ca=ROOT/'.venv/lib/python3.10/site-packages/certifi/cacert.pem'
        assert ca.is_file();os.environ['SSL_CERT_FILE']=str(ca)
    safety=read(HERE/'native_safety.json')
    assert safety['status']=='passed_before_first_POST'
    for name,digest in safety['code_sha256'].items():assert sha(HERE/name)==digest,name
    assert read(HERE/'bootstrap_completion.json')['all_attempts_recovered']
    RUNS.mkdir(exist_ok=True);assert not list(RUNS.iterdir()),'existing native runs require explicit adoption'
    paths=list(HERE.glob('*.py'))+list((HERE/'native_helpers').glob('*.py'))
    paths += [HERE/n for n in ('budget.json','protocol.json','clock.json','seed_binding.json','bootstrap_completion.json')]
    release=HERE/'native_release.json';assert not release.exists()
    save(release,dict(at=stamp(),files_sha256={str(p.relative_to(HERE)):sha(p) for p in paths},cards=build_native.cards()))
    attempts=[];followers={};passed={};failed=False
    while True:
        pending=[];retry=[]
        for a in attempts:
            if (a/'recovery_done.json').exists():continue
            e=read(a/'job01/execution.json')
            try:r=get(API+'/kernels/status?'+query(e['slug']),token());save(a/'status.json',r)
            except OSError:r=dict(status='unknown')
            if r['status'] in TERMINAL:
                try:
                    fetch(e['slug'],a/'job01/recovered')
                    try:report=verify(a)
                    except Exception as exc:report=dict(failure_details(exc),status='failed_all_raw_recovered');failed=True
                    save(a/'recovery_done.json',report)
                    if report['status']=='native_pair_passed':passed.setdefault(report['block'],report)
                    proc=followers.get(str(a))
                    if proc and proc.poll() is None:proc.terminate()
                except Exception as exc:save(a/'recovery_error.json',failure_details(exc));failed=True;pending.append(a)
            else:
                pending.append(a)
                if wants_retry(a,r) and not (a/'retry_required.json').exists():retry.append(a)
        if not failed and len(pending)<3:
            target=None
            if retry:
                old=retry[0];j=read(old/'job.json')
                save(old/'retry_required.json',dict(at=stamp(),last_saved_progress_only=True))
                if j['block'] not in passed:target=(j['block'],j['attempt_serial']+1)
            else:
                launched={read(a/'job.json')['block'] for a in attempts}
                allowed=range(1,7) if 1 in passed else (1,)
                missing=[b for b in allowed if b not in launched]
                if missing:target=(missing[0],1)
            if target:
                try:
                    a=post(*target);attempts.append(a);pending.append(a);e=read(a/'job01/execution.json')
                    with (a/'follow.log').open('ab') as log:
                        followers[str(a)]=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+e['slug'],'--version','1','--out',str(a/'live')],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
                except BlockingIOError:pass
                except Exception as exc:failed=True;save(HERE/'live/native_post_gate_error.json',failure_details(exc))
        save(HERE/'live/native_state.json',dict(at=stamp(),pid=os.getpid(),status='review_required' if failed else 'monitoring',
             completed_blocks=sorted(passed),pending=[str(a) for a in pending],attempts=len(attempts),new_GPU=0))
        if not pending and (failed or len(passed)==6):
            if not failed:save(HERE/'native_completion.json',dict(status='native12_all_recovered_passed',blocks=passed,matches=12,performance_samples_added=0,at=stamp()))
            return
        time.sleep(30)


if __name__=='__main__':
    with (HERE/'native.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
