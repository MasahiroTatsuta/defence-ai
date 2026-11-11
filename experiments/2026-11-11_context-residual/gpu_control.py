"""One-T4, quota-reserved smoke -> full recovery -> main. No periodic model calls."""
from datetime import datetime,timezone
from decimal import Decimal
import fcntl,gzip,json,os,re,shutil,subprocess,sys,time,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from recover import fetch,codes
from bootstrap_control import failure_details,total,wants_retry,TERMINAL
import build_gpu

MIB=1024**2

def seconds(value):return Decimal(str(value.get('seconds',0)))+Decimal(str(value.get('nanos',0)))/10**9

def assess(quota,mode,pending=0):
    budget=read(HERE/'budget.json');initial=read(HERE/'gpu_quota_initial.json')
    assert quota['quotaRefreshTime']==initial['quotaRefreshTime'],'quota epoch changed; reconciliation needed'
    used=seconds(quota['gpuQuota']['timeUsed']);reserved=seconds(quota['gpuQuota']['timeReserved'])
    assert used>=seconds(initial['gpuQuota']['timeUsed'])
    revision=read(HERE/'gpu_retry_debit.json') if (HERE/'gpu_retry_debit.json').exists() else dict(remaining_verification_retry_seconds='1800')
    retry=Decimal(revision['remaining_verification_retry_seconds'])
    lease=2400 if mode=='smoke' else 10200;future=(10200 if mode=='smoke' else 0)+retry
    # All usage in the new epoch is conservatively included, even if ownership is unknown.
    upper=Decimal(budget['GPU_carried_seconds'])+used+reserved+pending+lease+future
    provider=used+reserved+pending+lease+future
    return dict(permitted=upper<=79200 and provider<=seconds(quota['gpuQuota']['totalTimeAllowed']),
                study_upper_seconds=str(upper),provider_need_seconds=str(provider),lease_seconds=lease,future_seconds=str(future),
                actual_epoch_used_seconds=str(used),api_reserved_seconds=str(reserved))

def post(mode):
    release=read(HERE/'gpu_release.json')
    for n,h in release['files_sha256'].items():assert sha(HERE/n)==h,n
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    assert 248*MIB<=read(HERE/'budget.json')['new_components_bytes']['training_all_raw']
    assert total(HERE/'gpu_failures')+total(HERE/'bootstrap_failures')<=read(HERE/'budget.json')['new_components_bytes']['additional_retry']
    assert shutil.disk_usage(HERE).free>=12*1024**3
    attempt=HERE/'gpu_runs'/mode;spec=build_gpu.notebook(mode,attempt)
    folder=attempt/'job01';folder.mkdir()
    credential=token()
    for ref in spec['dataset_inputs']:
        rows=listing('datasets',credential,folder/'datasets');found=[r for r in rows if r['ref']==ref]
        assert len(found)==1 and found[0]['isPrivate'] and found[0]['currentVersionNumber']==1
        status=get(API+'/datasets/status/'+ref,credential);assert (status if isinstance(status,str) else status['status'])=='ready'
        save(folder/'dataset.json',found[0])
    for ref in spec['kernel_inputs']:
        m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert m['currentVersionNumber']==1 and m['isPrivate'];save(folder/(ref.split('/')[-1]+'_metadata.json'),m)
        input_status(spec,ref,credential,folder)
    rows,active=live_slots(credential,folder/'slots')
    assert len(active)<5,'service slots unavailable'
    for row in active:
        assert row.get('reserved_cpu_only') or row.get('enableGpu') is False,'unknown or active GPU; single-study GPU required'
    quota=get(API+'/kernels/quota',credential);save(folder/'quota_prepost.json',quota)
    reservation=assess(quota,mode);save(folder/'reservation.json',reservation);assert reservation['permitted']
    used=[int(m[1]) for row in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',row['ref']))]
    slug='defence-ai'+str(max(used)+1)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',
        isPrivate=True,enableGpu=True,enableTpu=False,enableInternet=True,machineShape='NvidiaTeslaT4',
        datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=spec['lease_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),mode=mode,all_raw_cap_bytes=124*MIB,lease_seconds=spec['lease_seconds']))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]
    paths.append(str((HERE/'gpu_release.json').relative_to(ROOT)))
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Reserve and freeze residual GPU '+mode+' before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:reply=json.loads(response.read())
        save(folder/'response.json',reply);assert not reply.get('error') and reply['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt

def verify(attempt):
    archive=attempt/'job01/recovered';inv=read(archive/'inventory.json');spec=read(attempt/'spec.json');mode=spec['mode']
    assert set(inv)=={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inv.items():
        p=(archive/n).resolve();assert p.is_relative_to(archive.resolve()) and sha(p)==pin['sha256'] and p.stat().st_size==pin['bytes']
    assert {n[6:] for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(archive/'output-list.json')}
    meta=read(archive/'metadata.json')
    assert read(archive/'status.json')['status']=='complete' and meta['currentVersionNumber']==1 and meta['isPrivate'] and meta['enableGpu'] and meta['enableInternet'] and not meta['enableTpu']
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(archive/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    out=archive/'files'/spec['run_name'];proof=read(out/'evidence_inventory.json')
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'completion.json')['inventory_sha256']==sha(out/'evidence_inventory.json')
    summary=read(out/'summary.json');assert summary['status']=='passed_pending_api_recovery'
    binding=read(out/'input_binding.json');assert binding['overlay']==spec['overlay_sha256'] and binding['native_gate']==spec['native_gate_sha256']
    env=read(out/'environment.json');assert env['status']=='passed' and env['distribution_version']=='1.2.0' and env['state_tensors']==339 and env['cuda_backward']
    rollout=read(out/'rollout_verification.json');assert rollout['status']=='passed' and rollout['matches']>=(8 if mode=='smoke' else 16)
    checkpoint=read(out/'checkpoint_verification.json')
    assert checkpoint['status']=='checkpoint_and_frozen_base_passed_other_gates_pending' and checkpoint['base_all_315_tensors_exact'] and checkpoint['strict_CPU_reload'] and checkpoint['optimizer_only_adapter_parameter_slots']
    if mode=='smoke':
        loss=read(out/'real_loss_verification.json')
        assert loss['status']=='passed' and all(loss[k] for k in ('sampled_actual_loss_reference_exact','base_315_exact','base_gradients_absent','adapter_gradients_finite_nonzero','strict_CPU_reload','real_sampled_batch'))
        assert loss['batch_sha256']==sha(out/'smoke/Pmix/fixed_batch.pt')
    assert total(attempt)<=124*MIB and summary['notebook_elapsed_seconds']<=spec['lease_seconds']
    return dict(status='all_raw_verified_quota_settlement_pending',mode=mode,at=stamp(),raw_files=len(inv),raw_bytes=sum(r['bytes'] for r in inv.values()),
                inventory_sha256=sha(archive/'inventory.json'),output_root=str(out),notebook_elapsed_seconds=summary['notebook_elapsed_seconds'],
                completed_matches=rollout['matches'],checkpoint=checkpoint['selected_checkpoint'],performance_samples_added=0)

def monitor(attempt):
    e=read(attempt/'job01/execution.json')
    with (attempt/'follow.log').open('ab') as log:
        follower=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+e['slug'],'--version','1','--out',str(attempt/'live')],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
    while True:
        try:r=get(API+'/kernels/status?'+query(e['slug']),token());save(attempt/'status.json',r)
        except OSError:r=dict(status='unknown')
        if r['status'] in TERMINAL:
            try:
                fetch(e['slug'],attempt/'job01/recovered')
                try:report=verify(attempt)
                except Exception as exc:report=dict(failure_details(exc),status='failed_all_raw_recovered')
                save(attempt/'recovery_done.json',report)
                if follower.poll() is None:follower.terminate()
                return report
            except Exception as exc:save(attempt/'recovery_error.json',failure_details(exc))
        elif wants_retry(attempt,r) and not (attempt/'retry_blocked.json').exists():
            q=get(API+'/kernels/quota',token());test=assess(q,e['mode'],pending=e['lease_seconds'])
            # Full same-workload duplicates cannot fit this fixed remaining budget.
            save(attempt/'retry_blocked.json',dict(at=stamp(),reservation=test,reason='full duplicate lease plus all future reservations; old attempt remains monitored'))
        save(HERE/'live/gpu_state.json',dict(status='monitoring',mode=e['mode'],pid=os.getpid(),at=stamp(),remote_status=r['status']))
        time.sleep(30)

def main():
    verified_tls()
    if not os.environ.get('SSL_CERT_FILE'):os.environ['SSL_CERT_FILE']=str(ROOT/'.venv/lib/python3.10/site-packages/certifi/cacert.pem')
    safety=read(HERE/'gpu_safety.json');assert safety['status']=='passed_before_first_POST'
    for n,h in safety['files_sha256'].items():assert sha(HERE/n)==h,n
    assert not (HERE/'gpu_release.json').exists() and not (HERE/'gpu_runs').exists()
    q=get(API+'/kernels/quota',token())
    baseline=HERE/'gpu_quota_initial.json'
    if not baseline.exists():
        assert seconds(q['gpuQuota']['timeUsed'])==0,'new quota baseline needs reconciliation'
        save(baseline,q)
    assert q['quotaRefreshTime']==read(baseline)['quotaRefreshTime'] and seconds(q['gpuQuota']['timeReserved'])==0
    assert assess(q,'smoke')['permitted'],'failed spend plus all new/future reservations must fit'
    names=('gpu_control.py','build_gpu.py','prepare_training.py','training_checkpoint_check.py','common.py','platform_api.py','transport.py','recover.py','partial_recovery.py','bootstrap_control.py','build_bootstrap.py','native_helpers/c0_reference.py')
    files=[HERE/n for n in names]+list((HERE/'gpu_helpers').glob('*.py'))+[p for p in (HERE/'training_overlay_v5').rglob('*') if p.is_file()]
    files += [HERE/n for n in ('budget.json','protocol.json','clock.json','seed_binding.json','native_independent_recheck.json')]
    if (HERE/'gpu_retry_debit.json').exists():files.append(HERE/'gpu_retry_debit.json')
    save(HERE/'gpu_release.json',dict(at=stamp(),files_sha256={str(p.relative_to(HERE)):sha(p) for p in files},scope='single visible T4; smoke900sec8matches32updates; main7200sec; all-recovery gate'))
    for mode in ('smoke','main'):
        try:attempt=post(mode)
        except Exception as exc:save(HERE/'live/gpu_post_error.json',failure_details(exc));return
        report=monitor(attempt)
        if report['status']!='all_raw_verified_quota_settlement_pending':return
        while True:
            q=get(API+'/kernels/quota',token());save(attempt/'quota_terminal_latest.json',q)
            used=seconds(q['gpuQuota']['timeUsed']);base=seconds(read(attempt/'job01/quota_prepost.json')['gpuQuota']['timeUsed'])
            if used-base>=Decimal(str(report['notebook_elapsed_seconds'])) and seconds(q['gpuQuota']['timeReserved'])==0:break
            time.sleep(60)
        gate=dict(report,status='all_raw_verified_and_budget_settled',quota_sha256=sha(attempt/'quota_terminal_latest.json'),reported_epoch_GPU_seconds=str(used))
        save(HERE/('gpu_'+mode+'_gate.json'),gate)
        save(HERE/'live/gpu_state.json',dict(status=mode+'_recovered_verified_settled',at=stamp(),pid=os.getpid()))
    save(HERE/'gpu_completion.json',dict(status='smoke_and_main_recovered_verified_settled',at=stamp(),performance_samples_added=0))

if __name__=='__main__':
    with (HERE/'gpu.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
