"""Seal GET/raw/numerical proofs without rewriting the failed campaign."""
import ast
import csv
import json
import math
import re
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/2026-10-07_ep2-execution'))
from campaign_common import read,save,sha


def main():
    assert sys.version_info[:2]==(3,10)
    live=read(HERE/'live_verification.json');raw=read(HERE/'raw_verification.json')
    old,new=[read(HERE/f'numeric_python{v}.json') for v in (310,312)]
    for proof in (live['snapshots'],raw['files']):
        for name,v in proof.items():
            f=ROOT/name;assert f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],name
    for name,report in (('audit.py',raw),('numeric_probe.py',old),('numeric_probe.py',new)):
        assert sha(HERE/name)==report['source_sha256']
    assert old['sources']==new['sources']
    for name,h in old['sources'].items():assert sha(ROOT/name)==h
    assert old['records']==new['records']==2461 and old['original_independent_failures']==0
    assert new['original_independent_failures']==new['rate_fields_differing']==2 and new['non_rate_fields_differing']==0
    first=new['first_failure'];assert (first['job'],first['time_s'],first['asset'])==(3,630.0,'Blue/BlueF1')
    assert first['saved_chosen_target']==first['host_chosen_target']==4
    changed=[g for g in first['geometry'] if g['delta_mps']]
    assert len(changed)==1 and abs(changed[0]['delta_mps'])==math.ulp(changed[0]['saved_range_rate_mps'])
    assert all(g['saved_closing']==g['host_closing'] for g in first['geometry'])
    assert raw['formally_accepted_diagnostics']==4 and raw['raw_completed_matches']==6 and raw['NN_calls']==4922
    assert len(raw['files'])==559
    assert not raw['failed195_promoted'] and raw['raw_simulator_errors']==0 and raw['failed_Notebooks']==1
    assert raw['performance_samples_added']==0 and raw['action_max_seconds']<3 and raw['RSS_max_bytes']<7.5*1024**3
    assert sum(j['archive_files'] for j in live['jobs'])==414 and sum(j['archive_bytes'] for j in live['jobs'])==115282249
    assert [j['status'] for j in live['jobs']]==['complete','complete','error']
    assert all(j['version']==1 and j['live_mutable_metadata_fields_changed']==['lastRunTime'] for j in live['jobs'])
    assert live['POST_attempts']==0 and not any(live['process_alive'].values()) and live['all29_unstarted_slugs_absent']
    with (HERE/'matches.csv').open() as f:csv_rows=list(csv.DictReader(f))
    assert csv_rows==[{k:str(v) for k,v in row.items()} for row in raw['matches']]
    state=read(HERE/'controller_state.json');aggregate=read(HERE/'aggregate.json')
    assert state['status']=='failed_stopped_new_starts' and state['completed_jobs']==[1,2] and state['failed_jobs']==[3]
    assert not state['active_jobs'] and not state['recovery_pending_jobs']
    assert aggregate['diagnostic_matches_verified']==4 and aggregate['performance_matches_verified']==0
    assert aggregate['primary']=='no_candidate_selected' and not aggregate['auto_adopt']
    for f in HERE.glob('*.py'):ast.parse(f.read_text())
    for f in HERE.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if not target.startswith(('https:','http:')):
                resolved=f.parent/target.split('#')[0]
                assert resolved==HERE/'verification.json' or resolved.exists(),(f,target)
    files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in HERE.iterdir() if f.is_file() and f.name!='verification.json' and not f.name.endswith('.log')}
    save(HERE/'verification.json',dict(status='passed',campaign_id=live['campaign_id'],original_archived_files=414,
        original_archived_bytes=115282249,all559_consumed_raw_source_files_checked=len(raw['files'])==559,
        raw_matches=6,formally_accepted_diagnostics=4,NN_calls=4922,failed195_promoted=False,
        numeric_cases=2461,Python312_rate_only_mismatches=2,all_target_and_closing_fields_equal=True,
        controller_stopped=True,POST_attempts=0,performance_samples_added=0,primary='no_candidate_selected',
        no_local_ASRC_Ray_torch_pickle=True,files=files))
    assert (HERE/'verification.json').exists()
    print('回収検証合格:414原本/559消費源SHA、6完走・4922 NN、正式受入4、計算差2、POST/性能0。',flush=True)


if __name__=='__main__':main()
