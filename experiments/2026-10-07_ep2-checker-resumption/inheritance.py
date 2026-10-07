"""Pin and recheck the four complete diagnostics, never the failed job."""
import subprocess
import sys
from pathlib import Path
from campaign_common import HERE, ROOT, read, save, sha

PARENT = ROOT/'experiments/2026-10-07_ep2-execution'
JOBS = [1,2]


def validate():
    manifest = read(HERE/'inheritance.json')
    assert manifest['jobs'] == JOBS and manifest['diagnostic_matches'] == 4
    assert manifest['parent_campaign_id'] == read(PARENT/'campaign.json')['campaign_id']
    for n, pin in manifest['files'].items():
        path = ROOT/n
        assert sha(path) == pin['sha256'] and path.stat().st_size == pin['bytes'], n
    reports = [read(ROOT/path) for path in manifest['reports']]
    assert sum(r['completed_matches_verified'] for r in reports) == 4
    assert all(r['status']=='job_complete_raw_verified' and r['campaign_id']==manifest['parent_campaign_id'] and r['error_matches']==0 for r in reports)
    assert [r['job'] for r in reports] == JOBS
    assert sum(r['completed_matches_verified'] for r in reports if r['phase']==1) == 4
    assert sum(r['completed_matches_verified'] for r in reports if r['phase']==2) == 0
    return reports


def freeze():
    assert not (HERE/'inheritance.json').exists(), 'inherited provenance is immutable'
    code = '''import sys,json
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p))
from campaign_common import plan,read
from verify_campaign import verify_job
for number in [1,2]:
    job=plan()['jobs'][number-1]
    assert verify_job(job)==read(p/job['name']/'recovery_report.json')
    print('継承原票合格:',number,flush=True)
'''
    subprocess.run([sys.executable,'-c',code,str(PARENT)],cwd=ROOT,check=True)
    paths = [*PARENT.glob('*.py'),PARENT/'campaign.json',PARENT/'execution.json',PARENT/'verification.json']
    recovery=ROOT/'experiments/2026-10-07_ep2-recovery'
    paths += [recovery/name for name in ('verification.json','raw_verification.json','numeric_python310.json','numeric_python312.json')]
    reports = []
    for number in JOBS:
        dest=PARENT/f'job{number:02d}';archive=dest/'recovered'
        reports.append(str((dest/'recovery_report.json').relative_to(ROOT)))
        paths += [dest/'recovery_report.json',archive/'inventory.json',dest/'launch/launch_report.json',dest/'launch/preflight.json']
        for n in read(archive/'inventory.json'):
            paths.append(archive/n[4:] if n.startswith('api/') else archive/'files'/n)
        job=read(PARENT/'campaign.json')['jobs'][number-1]
        paths.append(ROOT/job['notebook'])
        for slug in read(dest/'launch/preflight.json')['inputs']:
            paths += [dest/f'launch/{slug}-metadata.json',dest/f'launch/{slug}-status.json']
    # Failure evidence is retained for diagnosis but never counted as success.
    paths += [PARENT/'job03/failure_report.json',PARENT/'job03/launch/post_once.lock',PARENT/'controller_state.json',PARENT/'stop_after_current.flag',PARENT/'watcher_start.json']
    archive=PARENT/'job03/recovered';paths.append(archive/'inventory.json')
    paths += [archive/n[4:] if n.startswith('api/') else archive/'files'/n for n in read(archive/'inventory.json')]
    save(HERE/'inheritance.json',dict(status='complete_diagnostics_raw_rechecked',jobs=JOBS,diagnostic_matches=4,
        parent_campaign_id=read(PARENT/'campaign.json')['campaign_id'],reports=reports,failed_job_reused=False,
        files={str(f.relative_to(ROOT)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in paths}))
    assert len(validate()) == 2


if __name__=='__main__':
    assert sys.argv[1:]==['--freeze']
    freeze()
