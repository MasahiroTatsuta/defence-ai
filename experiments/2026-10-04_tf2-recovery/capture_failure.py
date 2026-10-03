"""GET-only failure archival and independent completed-match verification."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-10-04_tf2-unattended'
sys.path.insert(0,str(OLD))
import remote
from campaign_common import read,save,sha,code_hashes,plan,FROZEN,RESUME,expected_agent
sys.path.append(str(FROZEN/'helpers'))
from shared_verify import check_match,equal_full
from check_result import check_result


def main():
    remote.require_saved();p=plan();job=p['jobs'][0]
    status,pulled=remote.current(job,remote.token())
    assert status['status']=='error'
    recovered=OLD/'job01/recovered';inventory=read(recovered/'inventory.json')
    for n,v in inventory.items():
        path=recovered/n[4:] if n.startswith('api/') else recovered/'files'/n
        assert path.stat().st_size==v['bytes'] and sha(path)==v['sha256'],n
    assert pulled['metadata']['id']==136953050 and pulled['metadata']['currentVersionNumber']==1
    assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(read(ROOT/job['notebook']))
    assert read(recovered/'status.json')['status']=='error'
    run=recovered/'files'/'cpu_tf2_j01_20261003T211741Z_91c858';s=read(run/'summary.json');spec=read(RESUME/'manifest.json')
    assert s['status']=='failed' and s['error_matches']==1 and len(s['matches'])==1
    assert s['reason']=="('original normalizer changed', 'coordinate_ids.json')" and s['failure_stage']=='checking_match'
    assert read(run/'tf2_execution.json')==read(OLD/'execution.json') and s['comparison']==spec
    assert read(run/'environment.json')==read(FROZEN/'environment.json')==s['environment']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    expected=expected_agent(spec)
    for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    rows=[]
    for i,card in enumerate(job['schedule']):
        directory=f"matches/{i:02d}_{card['seed']}_{card['color']}_{card['opponent']}_{card['variant']}"
        dest=run/directory
        assert read(dest/'agent_manifest.json')==expected
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        checked=dict(check_result(dest,card['color']),**check_match(dest,card))
        if i==0:assert all(s['matches'][0][k]==v for k,v in checked.items())
        row=dict(card,directory=directory,weight_sha256=p['fixed_weight_sha256'],candidate='L50',**checked,
            files_sha256={str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()})
        if i==0:assert row['files_sha256']==s['matches'][0]['files_sha256']
        rows.append(row)
    try:equal_full(run/rows[0]['directory'],run/rows[1]['directory'])
    except AssertionError as exc:
        assert exc.args==(('original normalizer changed','coordinate_ids.json'),)
    else:raise AssertionError('old checker failure not reproduced')
    report=dict(status='failed_notebook_archived_matches_completed',checked_at=remote.stamp(),kernel='masahirotatsuta/defence-ai38',
        kernel_id=136953050,version=1,source_campaign_id=p['campaign_id'],source_execution_id=p['execution_id'],
        source_campaign_sha256=sha(OLD/'campaign.json'),source_execution_sha256=sha(OLD/'execution.json'),
        inventory_sha256=sha(recovered/'inventory.json'),inventory_files=len(inventory),inventory_bytes=sum(v['bytes'] for v in inventory.values()),
        run_path=str(run.relative_to(ROOT)),original_summary_sha256=sha(run/'summary.json'),historical_notebook_status='error',
        historical_summary_status='failed',historical_recorded_errors=1,actual_completed_matches=2,actual_match_action_failures=0,
        old_pair_checker_failure_reproduced=True,all_original_stream_fields_equal_before_bad_raw_id_assertion=True,
        original_failed_files_unchanged=True,performance_samples_added=0,formal_selection='no_candidate_selected',auto_adopt=False,matches=rows)
    save(HERE/'failure_capture.json',report)
    save(HERE/'old_controller_snapshot.json',read(OLD/'controller_state.json'))
    (HERE/'old_controller_log.txt').write_bytes((OLD/'controller.log').read_bytes())
    print(json.dumps({k:report[k] for k in ('status','inventory_files','inventory_bytes','actual_completed_matches','actual_match_action_failures','historical_recorded_errors')}))


if __name__=='__main__':main()
