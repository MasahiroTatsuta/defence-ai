"""After GPU-smoke recovery plus CPU recipe parity, launch main once and settle."""
from decimal import Decimal
import fcntl,json,os,shutil,subprocess,sys,time
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp,verified_tls
import gpu_control as control
import build_gpu_main
from transport import get,API,token
from bootstrap_control import failure_details


def main():
    verified_tls()
    if not os.environ.get('SSL_CERT_FILE'):os.environ['SSL_CERT_FILE']=str(ROOT/'.venv/lib/python3.10/site-packages/certifi/cacert.pem')
    while not (HERE/'semantic_gate.json').exists():
        if (HERE/'live/semantic_error.json').exists():raise RuntimeError('CPU semantic supplement requires repair; main stays held')
        time.sleep(30)
    semantic=read(HERE/'semantic_gate.json');assert semantic['status']=='CPU_actual_recipe_loss_and_feature_order_passed'
    assert semantic['context_critic_order']==['return','value']
    smoke=read(HERE/'gpu_smoke_gate.json');assert smoke['status']=='all_raw_verified_and_budget_settled' and smoke['completed_matches']==8
    assert sha(Path(smoke['output_root'])/'evidence_inventory.json')==semantic['GPU_raw_inventory_sha256']
    safety=read(HERE/'main_resume_safety.json')
    for n,h in safety['files_sha256'].items():assert sha(HERE/n)==h,n
    assert not (HERE/'gpu_main_gate.json').exists()
    hold=HERE/'gpu_runs/main';assert (hold/'PREPOST_HOLD.json').exists() and not list(hold.rglob('post_once.lock'))
    archive=HERE/'gpu_preflight_holds/main_semantic';archive.parent.mkdir(exist_ok=True);assert not archive.exists();hold.rename(archive)
    old=HERE/'gpu_release.json';old_saved=HERE/'gpu_release_smoke_577.json';assert not old_saved.exists();old.rename(old_saved)
    # Preserve every old frozen dependency while adding the main-only builder/parity check.
    files=read(old_saved)['files_sha256']
    for n,h in files.items():assert sha(HERE/n)==h,n
    for n in ('build_gpu_main.py','semantic_helpers/training_checkpoint_check_v2.py','semantic_gate.json','resume_gpu_main.py','gpu_smoke_gate.json'):
        files[n]=sha(HERE/n)
    save(HERE/'gpu_release.json',dict(at=stamp(),files_sha256=files,scope='main7200 single visible T4; actual recipe CPU parity passed',smoke_release_sha256=sha(old_saved),semantic_gate_sha256=sha(HERE/'semantic_gate.json')))
    control.build_gpu=build_gpu_main
    attempt=control.post('main');report=control.monitor(attempt)
    assert report['status']=='all_raw_verified_quota_settlement_pending','main failed; all raw retained'
    assert read(Path(report['output_root'])/'checkpoint_verification.json')['context_critic_order']==semantic['context_critic_order']
    while True:
        quota=get(API+'/kernels/quota',token());save(attempt/'quota_terminal_latest.json',quota)
        used=control.seconds(quota['gpuQuota']['timeUsed']);before=control.seconds(read(attempt/'job01/quota_prepost.json')['gpuQuota']['timeUsed'])
        if used-before>=Decimal(str(report['notebook_elapsed_seconds'])) and control.seconds(quota['gpuQuota']['timeReserved'])==0:break
        time.sleep(60)
    save(HERE/'gpu_main_gate.json',dict(report,status='all_raw_verified_and_budget_settled',quota_sha256=sha(attempt/'quota_terminal_latest.json'),
         reported_epoch_GPU_seconds=str(used),semantic_gate_sha256=sha(HERE/'semantic_gate.json')))
    save(HERE/'gpu_completion.json',dict(status='smoke_CPU_parity_and_main_all_recovered_verified_settled',at=stamp(),performance_samples_added=0))
    save(HERE/'live/gpu_state.json',dict(status='main_recovered_verified_settled',at=stamp(),pid=os.getpid()))

if __name__=='__main__':
    with (HERE/'gpu.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        awake=subprocess.Popen(['caffeinate','-i','-w',str(os.getpid())]) if sys.platform=='darwin' else None
        try:main()
        except BaseException as exc:save(HERE/'live/main_resume_error.json',failure_details(exc));raise
        finally:
            if awake:awake.terminate()
