"""失敗468の全原票を独立照合し、旧予算起点のGPU消費を精算。成功pairへ加算しない。"""
import hashlib,json,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import collect,assess,duration
from src.terminal_teacher import validate_probe
from close_main import NAMES

def main():
    root=ROOT/'experiments/2026-10-29_o1-raw-main';state=read(root/'controller_state.json')
    assert state['status']=='attention_required_all_old_versions_recovered' and not state['active_session'] and state['active_attempts']==0
    rows=[];details=[]
    for path in sorted((root/'runs').glob('*/job01/execution.json')):
        job=path.parent
        if not (job/'post_once.lock').exists():continue
        e=read(path);spec=read(path.parents[1]/'spec.json');arc=job/'recovered';inv=read(arc/'inventory.json')
        assert {str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}==set(inv)
        for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
        meta=read(arc/'metadata.json');status=read(arc/'status.json')['status']
        assert status=='error' and meta['ref']=='masahirotatsuta/'+e['slug'] and meta['currentVersionNumber']==1 and meta['enableGpu'] and meta['isPrivate'] and meta['enableInternet'] and not meta['enableTpu'] and meta['machineShape']=='NvidiaTeslaT4'
        assert meta['dockerImage']==spec['gpu_image'] and meta['datasetDataSources']==[spec['dataset_input']] and set(meta['kernelDataSources'])==set(e['kernel_inputs'])
        assert [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in read(arc/'notebook.ipynb')['cells']]==e['cell_sha256']
        out,=(arc/'files').iterdir();completion=read(out/'completion.json');assert completion['status']=='failed_native' and completion['inventory_sha256']==sha(out/'evidence_inventory.json')
        for n,pin in read(out/'evidence_inventory.json').items():assert (out/n).stat().st_size==pin['bytes'] and sha(out/n)==pin['sha256']
        c=out/'main/Ctrain';progress=read(c/'progress.json');end=read(c/'process_end.json');assert not end['normal_shutdown'] and end['elapsed_seconds']<10800
        assert not (out/'main/O1_raw').exists()
        complete=sorted((c/'episodes').glob('*/terminal_score_probe.json'))
        for f in complete:
            record=read(f);validate_probe(record);teacher=read(f.parent/'terminal_teacher.json');ep=read(f.parent/'episode.json')
            assert teacher['arm']=='Ctrain' and teacher['teacher_outcome']==ep['outcome']==record['legacy_outcome'] and teacher['dense_actor_return_weight']==1
        assert len(complete)==progress['completed']==115 and progress['issued']==117
        steps=[json.loads(line) for line in (c/'optimizer_steps.jsonl').read_text().splitlines()];clock=read(c/'clock.json')
        assert [r['step'] for r in steps]==list(range(1,len(steps)+1)) and len(steps)>=progress['updates']
        assert all(clock['t0']<=r['started']<clock['deadline'] for r in steps)
        last=max([read(p) for p in (c/'training/policies/checkpoints').glob('Learner-*.json')],key=lambda v:v['epoch'])
        weight=c/'training/policies/checkpoints'/Path(last['path']).name;assert sha(weight)==last['sha256']
        failed=c/'episodes/0116/episode.json';assert failed.exists() and not (failed.parent/'terminal_score_probe.json').exists()
        rows.append(dict(attempt=path.parents[1].name,kernel_ref=meta['ref'],remote_status=status,raw_files=len(inv),raw_bytes=sum(p['bytes'] for p in inv.values()),inventory_sha256=sha(arc/'inventory.json')))
        details.append(dict(kernel_ref=meta['ref'],issued=117,teacher_certified_partial_rollouts=115,diagnostic_episode_records=116,logged_optimizer_updates=len(steps),last_periodic_progress_updates=progress['updates'],process_elapsed_seconds=end['elapsed_seconds'],normal_shutdown=False,last_checkpoint=dict(epoch=last['epoch'],optimizer_updates=last['optimizer_updates'],elapsed_seconds=last['elapsed_seconds'],sha256=last['sha256']),failed_generation_index=116,failed_seed=26812116,raw_failed_terminal_counters_available=False,O1_started=False,accepted_main_training_matches=0,performance_samples_added=0))
    quota=read(HERE/'quota_after_main_failure.json');baseline=read(root/'quota_initial.json');assert quota['quotaRefreshTime']==baseline['quotaRefreshTime']
    used=duration(quota['gpuQuota']['timeUsed'])-duration(baseline['gpuQuota']['timeUsed']);assert duration(quota['gpuQuota']['timeReserved'])==0
    save(root/'quota_final.json',quota)
    proof=dict(status='all_submitted_versions_all_originals_independently_verified',completed_utc=stamp(),attempts=rows,raw_files=sum(r['raw_files'] for r in rows),raw_bytes=sum(r['raw_bytes'] for r in rows),reported_gpu_usage_seconds=float(used),quota_final_sha256=sha(root/'quota_final.json'),native_main_passed=False,main_started=True,accepted_main_pairs=0)
    save(root/'independent_verification.json',proof)
    ledger=collect([ROOT/'experiments'/n for n in NAMES],baseline,'masahirotatsuta');budget=assess(ledger,baseline,quota,new_lease_seconds=24400,future_seconds=0)
    assert budget['local_unsettled_full_lease_seconds']==0 and not budget['active_gpu_booking_keys'] and not budget['permitted']
    assert budget['settled_or_reported_spent_seconds']==13338.334 and budget['max_new_lease_seconds']==15461
    result=dict(status='failed_main_all_originals_settled_no_adoption',at=stamp(),attempts=rows,details=details,all_gpu_ledger=ledger,registered_full_retry_budget=budget,remaining_study_gpu_seconds=float(28800-used),minimum_fresh_two_arms_training_seconds=21600,registered_full_retry_seconds=24400,full_retry_fits=False,accepted_main_pairs=0,all_old_versions_terminal_and_recovered=True,all_gpu_slots_and_api_reservations_released=True,failed_partial_training_not_adopted=True)
    save(HERE/'failed_main_settlement.json',result)
    save(root/'STOP_NEW_POSTS.json',dict(status='no_further_posts_recovery_only',reason='fixed all-attempt GPU8h leaves less than fresh two arms10800 seconds each; no condition/seed/optimizer relaxation',settlement_file=str(HERE/'failed_main_settlement.json'),settlement_sha256=sha(HERE/'failed_main_settlement.json'),at=stamp()))
    save(HERE/'selection.json',dict(selected='R0',reason='本学習の得点計測検査で停止。失敗消費を含むGPU8時間枠では各3時間の2群を再実行できないため',O1_adopted=False,failed_main_settlement_sha256=sha(HERE/'failed_main_settlement.json'),at=stamp()))
    print(dict(raw_files=proof['raw_files'],raw_bytes=proof['raw_bytes'],GPU_used_seconds=float(used),remaining_seconds=result['remaining_study_gpu_seconds'],last_checkpoint_epoch=details[0]['last_checkpoint']['epoch'],O1_started=False,main_adopted=False))

if __name__=='__main__':main()
