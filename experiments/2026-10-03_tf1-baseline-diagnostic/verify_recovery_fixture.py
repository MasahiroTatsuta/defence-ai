"""Copied profiled raw data tests the baseline recovery checker, never a real baseline."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from build_notebook import HERE,ROOT,REFERENCE
from verify_results import verify


def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def reject(fn,*args):
    try:fn(*args)
    except AssertionError:return
    raise AssertionError('bad recovery accepted')


def main():
    spec=read(HERE/'manifest.json')
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_baseline_diagnostic.ipynb')
    first=''.join(next(c['source'] for c in nb['cells'] if c['cell_type']=='code'))
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(first).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['COMP_SPEC']==spec
    sys.path.insert(0,str(REFERENCE/'helpers'))
    from baseline_verify import check_baseline
    with tempfile.TemporaryDirectory() as d:
        run=Path(d)/'cpu_tf1_baseline_fixture';run.mkdir()
        helpers=run/'helpers';helpers.mkdir()
        for n,s in {**values['HELPER_FILES'],**values['COMP_FILES']}.items():(helpers/n).write_text(s)
        def link(source,target):
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():target.symlink_to(source)
            else:assert sha(target)==sha(source)
        for n in spec['base_spec']['base_files']:link(REFERENCE/'payload'/n,run/'payload'/n)
        for p in (REFERENCE/'payload/eval/SubmissionAgent').glob('*'):
            if p.is_file():link(p,run/'payload/eval/SubmissionAgent'/p.name)
        for p in (REFERENCE/'weights_input').rglob('*'):
            if p.is_file():link(p,run/'weights_input'/p.relative_to(REFERENCE/'weights_input'))
        link(REFERENCE/spec['base_spec']['zip_name'],run/spec['base_spec']['zip_name'])
        link(REFERENCE/'environment.json',run/'environment.json')
        dest=run/'matches/00_baseline_full'
        original=REFERENCE/'matches/00_profiled_full'
        for p in original.rglob('*'):
            if p.is_file() and p.name not in ('profile.json','progress.json'):link(p,dest/p.relative_to(original))
        card=spec['schedule'][0]
        row=dict(**card,candidate='L50',weight_sha256=spec['fixed_weight_sha256'],directory='matches/00_baseline_full',elapsed_seconds=555.,exported_csv=[])
        row.update(check_baseline(dest,card,spec))
        row['files_sha256']={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}
        state=dict(status='baseline_diagnostic_complete_pending_recovery',comparison=spec,plan_id=spec['plan_id'],run_id=run.name,
            planned_matches=1,matches=[row],active_match=None,error_matches=0,performance_samples_added=0,auto_adopt=False,
            environment=read(run/'environment.json'),replay_check=row['reference_replay'],elapsed_seconds=666.)
        save(run/'summary.json',state);save(run/'comparison_spec.json',spec)
        checked=verify(run,spec)
        assert checked['completed_combined_diagnostic_matches']==2 and checked['direct_full_replay']['full_match_equal_if_unchanged']
        state['status']='failed';save(run/'summary.json',state);reject(verify,run,spec)
        state['status']='baseline_diagnostic_complete_pending_recovery'
        row['files_sha256']['match.log']='0'*64;save(run/'summary.json',state);reject(verify,run,spec)
    report=dict(status='passed',plan_id=spec['plan_id'],actual_kaggle_matches=0,fixture_only=True,
        tests=['copied real profiled raw data accepted as explicit fixture; fixed hashes plus direct full pair comparison',
            'failed summary and changed per-file SHA rejected; no local simulator/Ray/torch'])
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    save(HERE/'recovery_checker_verification.json',report);print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
