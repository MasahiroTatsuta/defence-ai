"""Check final evidence, document links and sources after all independent audits."""
import ast
import csv
import re
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/2026-10-07_ep2-checker-resumption'))
from campaign_common import read,save,sha


def main():
    assert sys.version_info[:2]==(3,10)
    final=read(HERE/'verification.json');source=read(HERE/'source_verification.json');worker=read(HERE/'worker_verification.json')
    assert final['status']=='all184_raw_verified_no_candidate_selected' and final['error_matches']==0
    assert final['diagnostic_matches']==24 and final['performance_matches']==160 and final['newly_completed_matches']==180
    assert final['completed_notebooks']==32 and final['raw_files']==8432 and final['raw_bytes']==2737740576
    assert final['nn_forward_calls_verified']==211906 and final['resources']['NN_calls']==211906
    assert final['no_active_or_pending_jobs'] and final['both_processes_ended'] and final['manual_post_count']==0
    assert not final['automatic_adoption'] and not final['independent_confirmation_started']
    assert final['old_failed_195_retained'] and not final['retained_failure_evidence']['195']['counted_as_formal_success']
    assert final['source_sha256']==source['source_sha256']==worker['source_sha256']==sha(HERE/'recover.py')
    for n,v in source['files'].items():
        path=ROOT/n;assert path.stat().st_size==v['bytes'] and sha(path)==v['sha256'],n
    assert source['status']==worker['status']=='passed' and worker['checks']==len(worker['workers'])==270
    assert len(source['files'])==final['resources']['all_source_files_checked']
    for name,h in final['evidence_sources_sha256'].items():assert sha(HERE/name)==h
    for name,h in final['raw_recheck_sha256'].items():assert sha(HERE/name)==h
    for name,h in final['csv_sha256'].items():assert sha(HERE/name)==h
    assert final['live_verification_sha256']==sha(HERE/'live_verification.json')
    assert final['statistics_sha256']==sha(HERE/'independent_statistics.json')
    assert final['resources']['source_verification_sha256']==sha(HERE/'source_verification.json')
    assert final['resources']['worker_verification_sha256']==sha(HERE/'worker_verification.json')
    stats=read(HERE/'independent_statistics.json')
    assert not stats['independent_confirmation_eligible'] and not stats['negative2SE_flags']
    assert stats['changed_pairs']==54 and stats['EP2_target_changes']==112
    for filename,count in [('matches.csv',160),('pair_results.csv',80),('seed_differences.csv',120)]:
        with (HERE/filename).open() as f:assert len(list(csv.DictReader(f)))==count
    for path in HERE.glob('*.py'):ast.parse(path.read_text())
    for path in HERE.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if not target.startswith(('http:','https:')):assert (path.parent/target.split('#')[0]).exists(),(path,target)
    files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in HERE.iterdir() if p.is_file() and p.name!='sealed_files.json' and not p.name.endswith('.log')}
    save(HERE/'sealed_files.json',dict(status='passed',files=files,source_sha256=sha(Path(__file__)),
        raw_matches=184,all_NN_calls=211906,POST_count=0,decision='EP2_not_adopted',all_checks_complete=True))
    print('全回収の封印合格:184戦/211906 NN/270 worker、8432原本、統計/CSV/文書/SHA一致。EP2不採用。',flush=True)


if __name__=='__main__':main()
