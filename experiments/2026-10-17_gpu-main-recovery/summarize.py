"""合格済み原票から集計と作業用重みを作る。標準ライブラリだけを使う。"""
from collections import Counter
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
RUNTIME=ROOT/'experiments/2026-10-17_gpu-pool-main'
sys.path.insert(0,str(RUNTIME))
from io_utils import read,save,sha

def main():
    audit=read(HERE/'audit.json')
    if audit['status']!='passed' or not audit['native_files_unchanged']:raise ValueError('audit not passed')
    receipt=audit['recovery'];root=Path(receipt['run_root']);native=read(root/'main_verification.json')
    quota=read(HERE/'quota_after.json');seconds=lambda d:d.get('seconds',0)+d.get('nanos',0)/1e9
    used=seconds(quota['gpuQuota']['timeUsed']);reserved=seconds(quota['gpuQuota'].get('timeReserved',{}))
    if reserved or used>28800:raise ValueError('GPU reservation/cumulative budget mismatch')
    dest=ROOT/'checkpoints/2026-10-17_gpu-pool-main';dest.mkdir(parents=True,exist_ok=True)
    arms={};files={}
    for arm in ('A','B'):
        cert=audit['selected'][arm];source=root/'main'/arm/cert['checkpoint']
        if sha(source)!=cert['sha256']:raise ValueError('selected weight changed')
        target=dest/f'{arm}_Learner-{cert["epoch"]}.pth'
        if target.exists() and sha(target)!=sha(source):raise ValueError('refuse weight overwrite')
        if not target.exists():shutil.copy2(source,target)
        if sha(target)!=sha(source):raise ValueError('weight copy mismatch')
        report=read(root/'main'/arm/'arm_report.json')
        episodes=[read(p) for p in (root/'main'/arm/'episodes').glob('*/episode.json')]
        cases=Counter((e['generation']['opponent']['Policy'],e['generation']['learner_color']) for e in episodes)
        actual_past=sum(e['generation']['opponent']['Weight']>0 for e in episodes)
        arms[arm]=dict(completed=report['completed_matches'],issued=report['issued_matches'],total_optimizer_updates=report['optimizer_updates'],
            selected_optimizer_updates=cert['optimizer_updates'],epoch=cert['epoch'],selected_elapsed_seconds=cert['selected_elapsed_seconds'],
            elapsed_seconds=report['elapsed_seconds'],drain_seconds=report['elapsed_seconds']-10800,
            replay_records=report['replay']['records'],untrainable_records=report['replay']['untrainable_records'],
            opponent_color_cases={p+'/'+c:n for (p,c),n in sorted(cases.items())},positive_past_id_episodes=actual_past,
            weight_file=str(target.relative_to(ROOT)),weight_bytes=target.stat().st_size,weight_sha256=sha(target),
            retained_rollout_blocks=native['arms'][arm]['retained_rollout_blocks'],pruned_rollout_blocks=native['arms'][arm]['pruned_rollout_blocks'])
        files[arm]=dict(path=str(target.relative_to(ROOT)),sha256=sha(target),bytes=target.stat().st_size,
            certificate=str((root/'main'/arm/'candidate_certificate.json').relative_to(ROOT)))
    status=read(RUNTIME/'job01/latest-status.json');meta=read(RUNTIME/'job01/latest-metadata.json')
    if status['status']!='complete' or meta['id']!=receipt['kernel_id'] or meta['currentVersionNumber']!=1:raise ValueError('latest API identity changed')
    live=[]
    for pid in (44877,44878):
        try:os.kill(pid,0);live.append(pid)
        except ProcessLookupError:pass
    if live:raise ValueError('old monitoring process still alive')
    answer=dict(status='complete',active_session=False,kernel=receipt['kernel_ref'],kernel_id=receipt['kernel_id'],version=1,
        main_verified_matches=sum(a['completed'] for a in arms.values()),smoke_verified_matches=8,native_matches_total=8+sum(a['completed'] for a in arms.values()),
        arms=arms,raw_files=receipt['raw_files'],api_output_files=len(read(RUNTIME/'job01/recovered/output-list.json')),
        raw_bytes=sum(v['bytes'] for v in read(RUNTIME/'job01/recovered/archive_inventory.json').values()),
        archive_manifest_bytes=(RUNTIME/'job01/recovered/archive_inventory.json').stat().st_size,
        recovered_dir_bytes=sum(p.stat().st_size for p in (RUNTIME/'job01/recovered').rglob('*') if p.is_file()),
        notebook_output_bytes=receipt['output_bytes'],archive_inventory_sha256=receipt['archive_inventory_sha256'],
        notebook_elapsed_seconds=read(root/'summary.json')['elapsed_seconds'],gpu_uuid=native['gpu_uuid'],
        common_main_scenarios=len(native['matched_initial_scenarios']),common_smoke_scenarios=4,
        gpu_total_used_seconds=used,gpu_new_used_seconds=used-read(RUNTIME/'campaign.json')['gpu_budget']['observed_quota_used_seconds'],
        gpu_reserved_seconds=reserved,gpu_remaining_hours=(seconds(quota['gpuQuota']['totalTimeAllowed'])-used)/3600,
        old_monitor_pids_alive=live,local_model_loads=0,performance_samples_added=0,training_reruns=0,
        recovery_validator_repairs=['exact submitted JSON payload instead of source formatting hash','duration subtraction checked within floating point ULP; strict actual deadlines unchanged'],
        selected_weights_manifest='experiments/2026-10-17_gpu-main-recovery/weights_manifest.json',finished_utc=datetime.now(timezone.utc).isoformat())
    save(HERE/'weights_manifest.json',files);save(HERE/'completion.json',answer)
    receipt_path=RUNTIME/'job01/recovery_report.json'
    if receipt_path.exists() and read(receipt_path)!=receipt:raise ValueError('refuse recovery receipt overwrite')
    if not receipt_path.exists():shutil.copy2(HERE/'recovery_report.json',receipt_path)
    print(json.dumps(answer,ensure_ascii=False,indent=2))
    return answer

if __name__=='__main__':main()
