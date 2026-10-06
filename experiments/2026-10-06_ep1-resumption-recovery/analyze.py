"""Audit a terminal empty-output error without resubmitting or running ML."""
import sys
from pathlib import Path
from datetime import datetime, timezone

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EXEC=ROOT/'experiments/2026-10-06_ep1-resumption'
sys.path.insert(0,str(EXEC))
from campaign_common import plan,read,save,sha,code_hashes
from remote import require_saved,settings
from inheritance import validate


def main():
    require_saved()
    p=plan();job=p['jobs'][0];dest=EXEC/'job01';archive=dest/'recovered'
    status=read(HERE/'latest-status.json');meta=read(HERE/'latest-metadata.json')
    assert status['status']==read(archive/'status.json')['status']=='error'
    assert read(HERE/'latest-output-index.json')==read(archive/'output-index.json')==[]
    assert read(HERE/'latest-kernel-log.json')==read(archive/'kernel-log.json')==[]
    assert not status['failureMessage'] and not (archive/'kernel-log.txt').read_text()
    launch=read(dest/'launch/launch_report.json')
    assert launch['status']=='saved_version_verified' and launch['kernel_id']==meta['id']==137310758
    assert meta['currentVersionNumber']==1 and meta['dockerImage']==p['docker_image']
    settings(meta,job);settings(read(archive/'metadata.json'),job)
    assert code_hashes(read(HERE/'latest-notebook.ipynb'))==code_hashes(read(archive/'notebook.ipynb'))==code_hashes(read(ROOT/job['notebook']))
    inventory=read(archive/'inventory.json')
    assert set(inventory)=={'api/'+n for n in ('metadata.json','notebook.ipynb','status.json','output-index.json','kernel-log.json','kernel-log.txt')}
    pins={}
    for n,v in inventory.items():
        f=archive/n[4:];assert sha(f)==v['sha256'] and f.stat().st_size==v['bytes']
        pins[str(f.relative_to(ROOT))]=v
    failure=read(dest/'failure_report.json')
    assert failure['status']=='failed_recovered' and failure['api_only_archive'] and failure['archive_complete']
    assert failure['error_matches'] is None and failure['performance_samples_added']==0
    assert failure['inventory_sha256']==sha(archive/'inventory.json')
    state=read(EXEC/'controller_state.json')
    assert state['status']=='failed_stopped_new_starts' and state['failed_jobs']==[1] and not state['active_jobs']
    assert not state['completed_jobs'] and state['raw_verified_matches']==14 and state['performance_matches_verified']==0
    assert len(list(EXEC.glob('job*/launch/post_once.lock')))==1
    assert not (EXEC/'controller_failure.json').exists(), 'job error must not crash the controller'
    assert read(HERE/'process_check.json')=={'controller_pid':False,'caffeinate_pid':False}
    assert sum(r['completed_matches_verified'] for r in validate())==14
    for f in [*HERE.glob('latest-*'),HERE/'process_check.json',dest/'failure_report.json',archive/'inventory.json',
              EXEC/'controller_state.json',EXEC/'watcher_start.json',EXEC/'verification.json']:
        pins[str(f.relative_to(ROOT))]=dict(bytes=f.stat().st_size,sha256=sha(f))
    result=dict(status='failed_api_only_recovery_verified',observed_at=datetime.now(timezone.utc).isoformat(),
        kernel_id=137310758,version=1,slug='defence-ai151',new_diagnostics_verified=0,
        inherited_diagnostics_verified=14,missing_diagnostics=2,performance_matches_verified=0,
        api_originals=6,api_bytes=sum(v['bytes'] for v in inventory.values()),output_files=0,log_entries=0,
        failure_message='',fight_errors=None,simulator_started='unconfirmed',cause='unconfirmed',
        controller_handled_failure=True,controller_crashed=False,active_jobs=0,new_starts_allowed=False,
        post_attempts=1,resubmissions=0,primary='no_candidate_selected',statistics_status='not_evaluable',
        failure_observed_at=failure['observed_at'])
    save(HERE/'verification.json',dict(status='passed',source_sha256=sha(Path(__file__)),evidence=pins,
        all_saved_source_and_settings_verified=True,no_local_simulator_or_ml=True))
    save(HERE/'result.json',result)
    print(result)


if __name__=='__main__':main()
