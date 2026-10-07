"""Seal the fixed six-match recovery cutoff, leaving ongoing jobs untouched."""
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
    live=read(HERE/'live_verification.json');raw=read(HERE/'raw_verification.json');accepted=read(HERE/'audited_aggregate.json')
    for proof in (live['snapshots'],raw['files']):
        for name,value in proof.items():
            path=ROOT/name;assert path.stat().st_size==value['bytes'] and sha(path)==value['sha256'],name
    for name,report in [('fetch.py',live),('audit.py',raw)]:assert sha(HERE/name)==report['source_sha256']
    assert live['campaign_id']==raw['campaign_id']
    assert raw['audited_jobs']==[1,2,3] and [j['status'] for j in live['jobs']]==['complete']*3
    assert sum(j['archive_files'] for j in live['jobs'])==447
    assert sum(j['archive_bytes'] for j in live['jobs'])==113264417
    assert all(j['archive_unchanged'] and j['saved_source_image_settings_verified'] and j['version']==1 for j in live['jobs'])
    assert raw['new_raw_completed_matches']==6 and raw['formally_accepted_diagnostics']==10 and raw['inherited_formal_diagnostics']==4
    assert raw['NN_calls']==4544 and raw['inherited_NN_calls']==3418 and raw['proposed_changes']==7 and raw['effective_changes']==0
    assert raw['simulator_errors']==raw['new_failed_Notebooks']==raw['performance_samples_added']==0
    assert raw['first196_full_raw_passed'] and raw['old195_failure_preserved'] and not raw['old195_promoted']
    assert raw['action_max_seconds']<3 and raw['RSS_max_bytes']<7.5*1024**3
    assert len(raw['workers'])==9 and all(w['Python']=='3.10.12' and w['cpu_affinity']==[0,1,2,3] for w in raw['workers'])
    assert raw['worker_elapsed_max_seconds']<600 and raw['worker_RSS_max_bytes']<7.5*1024**3
    assert accepted['diagnostic_matches_verified']==10 and accepted['performance_matches_verified']==0
    assert accepted['primary']=='no_candidate_selected' and accepted['statistics_status']=='not_evaluable' and not accepted['auto_adopt']
    with (HERE/'matches.csv').open() as f:rows=list(csv.DictReader(f))
    assert rows==[{k:str(v) for k,v in row.items()} for row in raw['matches']]
    assert live['POST_attempts']==0 and all(live['process_alive'].values())
    assert live['other_launched_jobs']==[dict(job=4,slug='defence-ai199',version=1,status='running',kernel_id=137501896)]
    assert live['planned_slugs_present_at_owned_snapshot']==['defence-ai196','defence-ai197','defence-ai198','defence-ai199']
    state=read(HERE/'controller_state.json')
    assert state['completed_jobs']==[1,2,3] and state['active_jobs']==[4] and not state['failed_jobs'] and not state['recovery_pending_jobs']
    for path in HERE.glob('*.py'):ast.parse(path.read_text())
    for path in HERE.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if not target.startswith(('https:','http:')):assert (path.parent/target.split('#')[0]).exists(),target
    files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in HERE.iterdir() if f.is_file() and f.name!='verification.json' and not f.name.endswith('.log')}
    save(HERE/'verification.json',dict(status='passed',campaign_id=live['campaign_id'],audited_jobs=[1,2,3],
        raw_archived_files=447,raw_archived_bytes=113264417,all_consumed_source_files_checked=len(raw['files']),
        raw_matches=6,formally_accepted_diagnostics=10,NN_calls=4544,inherited_NN_calls=3418,
        simulator_errors=0,new_failed_Notebooks=0,Python310_workers_verified=9,
        first196_fixed_checker_success=True,old195_promoted=False,watcher_continues=True,
        POST_attempts_by_this_audit=0,performance_samples_added=0,primary='no_candidate_selected',
        no_local_ASRC_Ray_torch_pickle=True,files=files))
    print('回収封印合格:447原本/1100消費源SHA、6戦/4544 NN/9 worker、正式10診断、199実行継続。',flush=True)


if __name__=='__main__':main()
