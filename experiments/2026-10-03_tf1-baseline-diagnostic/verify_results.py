"""Verify recovered baseline against fixed hashes and directly against profiled raw data."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PRIOR=ROOT/'experiments/2026-10-02_tf1-time-diagnostic'
REFERENCE=PRIOR/'recovered/files/cpu_tf1_time_diag_20261002T143722Z_97e159'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def verify(run,spec):
    run=Path(run);assert read(run/'comparison_spec.json')==spec
    assert hashlib.sha256(json.dumps({k:v for k,v in spec.items() if k!='plan_id'},sort_keys=True,ensure_ascii=False).encode()).hexdigest()==spec['plan_id']
    for n,h in spec['helper_sha256'].items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        p=run/'weights_input'/v['file'];assert sha(p)==v['sha256'] and p.stat().st_size==v['bytes']
    state=read(run/'summary.json')
    assert state['run_id']==run.name and state['comparison']==spec and state['plan_id']==spec['plan_id']
    assert state['status']=='baseline_diagnostic_complete_pending_recovery' and state['error_matches']==0
    assert state['active_match'] is None and state['planned_matches']==len(state['matches'])==1
    assert state['performance_samples_added']==0 and state['auto_adopt'] is False
    assert read(run/'environment.json')==state['environment']==read(REFERENCE/'environment.json')
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_baseline_diagnostic.ipynb')
    first=''.join(next(c['source'] for c in nb['cells'] if c['cell_type']=='code'))
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(first).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['COMP_SPEC']==spec
    with tempfile.TemporaryDirectory() as d:
        for n,s in {**values['HELPER_FILES'],**values['COMP_FILES']}.items():
            assert hashlib.sha256(s.encode()).hexdigest()==spec['helper_sha256'][n]
            (Path(d)/n).write_text(s)
        sys.path.insert(0,d)
        from baseline_verify import check_baseline
        from fallback_verify import pair_check,check_match
        from check_result import check_result
        card=spec['schedule'][0];row=state['matches'][0]
        assert all(row[k]==v for k,v in card.items())
        assert row['candidate']=='L50' and row['weight_sha256']==spec['fixed_weight_sha256']
        assert row['directory']=='matches/00_baseline_full'
        dest=run/row['directory']
        expected=dict(spec['base_spec']['agent_files'],**{'model.pth':spec['fixed_weight_sha256'],
            '__init__.py':spec['agent_sha256']['eager_dependency'],
            'checkpoint.json':hashlib.sha256(spec['checkpoint_text']['L50'].encode()).hexdigest()})
        assert read(dest/'agent_manifest.json')==expected
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        checked=check_baseline(dest,card,spec)
        assert all(row[k]==v for k,v in checked.items()) and state['replay_check']==checked['reference_replay']
        assert {str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}==row['files_sha256']
        for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
        ref=spec['profile_reference'];original=REFERENCE/ref['source']['directory']
        assert sha(PRIOR/'recovery_verification.json')==ref['recovery_verification_sha256']
        assert {str(p.relative_to(original)):sha(p) for p in original.rglob('*') if p.is_file()}==ref['files_sha256']
        original_card=read(PRIOR/'manifest.json')['schedule'][0]
        assert dict(check_result(original,'Red'),**check_match(original,original_card,None))==read(PRIOR/'recovery_verification.json')['match_check']
        direct=pair_check(original,dest)
        assert direct['full_match_equal_if_unchanged'] and direct['matched_before_interference']
        sys.path.remove(d)
    base_seconds=checked['simulator_match_elapsed_seconds'];profile_seconds=ref['simulator_match_elapsed_seconds']
    return dict(status='baseline_diagnostic_complete_recovered',plan_id=spec['plan_id'],completed_new_matches=1,
        completed_combined_diagnostic_matches=2,error_matches=0,performance_samples_added=0,auto_adopt=False,
        fixed_reference_hashes_verified=True,direct_full_replay=direct,notebook_elapsed_seconds=state['elapsed_seconds'],
        baseline_match_elapsed_seconds=base_seconds,profiled_match_elapsed_seconds=profile_seconds,
        baseline_minus_profiled_seconds=base_seconds-profile_seconds,
        timing_limit='別ホストの1対比較。差を純粋な計測負荷や旧600秒超過の原因と断定しない。',
        max_conservative_action_seconds=checked['fallback']['max_conservative_action_seconds'],
        peak_rss_bytes=checked['peak_rss_bytes'],next_step='freeze_resumption_protocol_preserving_12_completed_cards')


if __name__=='__main__':
    result=verify(sys.argv[1],read(HERE/'manifest.json'))
    with Path(sys.argv[2]).open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
