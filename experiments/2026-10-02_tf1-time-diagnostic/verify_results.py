"""Verify diagnostic recovery before interpreting profile or preparing resumption."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def verify(run,spec):
    run=Path(run)
    assert read(run/'comparison_spec.json')==spec
    for n,h in spec['helper_sha256'].items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        weight=run/'weights_input'/v['file']
        assert sha(weight)==v['sha256'] and weight.stat().st_size==v['bytes']
    # Read only helper sources frozen locally in the execution notebook.
    import ast,tempfile
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_time_diagnostic.ipynb')
    first=''.join(next(c['source'] for c in nb['cells'] if c['cell_type']=='code'))
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(first).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['COMP_SPEC']==spec
    with tempfile.TemporaryDirectory() as directory:
        helpers={**values['HELPER_FILES'],**values['COMP_FILES']}
        for n,s in helpers.items():
            assert hashlib.sha256(s.encode()).hexdigest()==spec['helper_sha256'][n]
            (Path(directory)/n).write_text(s)
        sys.path.insert(0,directory)
        from time_diag_verify import check_trial,check_replay
        state=read(run/'summary.json')
        assert state['plan_id']==spec['plan_id'] and state['comparison']==spec and state['run_id']==run.name
        frozen=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
        assert read(run/'environment.json')==state['environment']==read(frozen/'environment.json')
        assert state['planned_matches']==2
        assert state['status']=='time_diagnostic_complete_pending_recovery' and state['error_matches']==0
        assert state['active_match'] is None and state['performance_samples_added']==0 and state['auto_adopt'] is False
        assert len(state['matches'])==2
        expected=dict(spec['base_spec']['agent_files'],**{'model.pth':spec['fixed_weight_sha256'],
            '__init__.py':spec['agent_sha256']['eager_dependency'],
            'checkpoint.json':hashlib.sha256(spec['checkpoint_text']['L50'].encode()).hexdigest()})
        for i,(r,c) in enumerate(zip(state['matches'],spec['schedule'])):
            assert all(r[k]==v for k,v in c.items()) and r['candidate']=='L50' and r['weight_sha256']==spec['fixed_weight_sha256']
            assert r['directory']==f"matches/{i:02d}_{c['mode']}"
            dest=run/r['directory']
            assert read(dest/'agent_manifest.json')==expected
            assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
            checked=check_trial(dest,c,spec)
            assert all(r[k]==v for k,v in checked.items())
            assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}==r['files_sha256']
        replay=check_replay(*(run/r['directory'] for r in state['matches']))
        assert replay==state['replay_check']
        for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
        sys.path.remove(directory)
    return dict(status='time_diagnostic_complete_recovered',completed_matches=2,error_matches=0,
        performance_samples_added=0,auto_adopt=False,failed_prefix_verified=True,replay=replay,
        elapsed_seconds=state['elapsed_seconds'],timing=state['matches'][0]['timing'],
        baseline_elapsed_seconds=state['matches'][1]['elapsed_seconds'],plan_id=spec['plan_id'],
        next_step='freeze_resumption_protocol_preserving_12_completed_cards')


if __name__=='__main__':
    result=verify(sys.argv[1],read(HERE/'manifest.json'))
    with Path(sys.argv[2]).open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
