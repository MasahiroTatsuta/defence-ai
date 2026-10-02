"""Freeze complete profiled reference and execute only the missing baseline."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PRIOR=ROOT/'experiments/2026-10-02_tf1-time-diagnostic'
REFERENCE=PRIOR/'recovered/files/cpu_tf1_time_diag_20261002T143722Z_97e159'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def text_sha(s):return hashlib.sha256(s.encode()).hexdigest()


def build():
    subprocess.run(['git','cat-file','-e','f94ab0b^{commit}'],check=True,cwd=ROOT)
    recovery=read(PRIOR/'recovery_verification.json')
    committed=subprocess.check_output(['git','show','31f9e00:experiments/2026-10-02_tf1-time-diagnostic/recovery_verification.json'],cwd=ROOT)
    assert committed==(PRIOR/'recovery_verification.json').read_bytes()
    assert recovery['completed_matches_verified']==1 and recovery['match_errors']==0 and recovery['baseline_matches_started']==0
    assert recovery['status']=='failed_time_diagnostic_recovered' and recovery['resumption_allowed'] is False
    inventory=read(PRIOR/'recovery_inventory.json')
    for name,item in inventory.items():
        path=PRIOR/'recovered'/name[4:] if name.startswith('api/') else PRIOR/'recovered/files'/name
        assert sha(path)==item['sha256'] and path.stat().st_size==item['bytes'],name
    old=read(PRIOR/'manifest.json');assert read(REFERENCE/'comparison_spec.json')==old
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_time_diagnostic.ipynb')
    codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['COMP_SPEC']==old
    all_helpers={**values['HELPER_FILES'],**values['COMP_FILES']}
    core={n:all_helpers[n] for n in old['core_helper_sha256']}
    assert {n:text_sha(v) for n,v in core.items()}==old['core_helper_sha256']
    assert all(sha(REFERENCE/'helpers'/n)==h for n,h in old['helper_sha256'].items())
    sys.path.insert(0,str(REFERENCE/'helpers'))
    from fallback_verify import check_match
    from check_result import check_result
    from baseline_verify import stream_hash,stable_result,match_elapsed
    dest=REFERENCE/'matches/00_profiled_full';card=old['schedule'][0]
    checked=dict(check_result(dest,'Red'),**check_match(dest,card,None))
    assert checked==recovery['match_check']
    streams={n:stream_hash(dest,n) for n in old['failed_prefix']['streams']}
    corrected_prefix={n:dict(records=v['records'],sha256=v['projected_sha256']) for n,v in recovery['corrected_posthoc_prefix'].items()}
    for n,anchor in corrected_prefix.items():assert stream_hash(dest,n,anchor['records'])==anchor
    reference=dict(source=dict(kernel='masahirotatsuta/defence-ai16',version=1,kernel_id=136793470,
            run_id=REFERENCE.name,directory='matches/00_profiled_full',plan_id=old['plan_id'],notebook_status='failed',match_status='success'),
        recovery_verification_sha256=sha(PRIOR/'recovery_verification.json'),
        files_sha256={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()},
        streams=streams,fixed_files_sha256={n:sha(dest/n) for n in ('initial_config.json','rng_initial.json')},
        result=stable_result(checked),profile=recovery['profile'],
        simulator_match_elapsed_seconds=match_elapsed(dest))
    runner=(HERE/'run_baseline.py').read_text();addition={'baseline_verify.py':(HERE/'baseline_verify.py').read_text()}
    helpers=dict(core,**addition)
    spec=copy.deepcopy(old)
    spec.update(experiment='tf1_baseline_diagnostic',revision=1,planned_matches=1,
        preimplementation_commit='f94ab0b',profile_reference=reference,
        failed_prefix=dict(rng_initial_sha256=old['failed_prefix']['rng_initial_sha256'],streams=corrected_prefix),
        schedule=[dict(phase='time_diagnostic',mode='baseline_full',seed=26100211,color='Red',opponent='BenchMark',variant='A')],
        helper_sha256={n:text_sha(v) for n,v in helpers.items()},runner_sha256=text_sha(runner),
        timing_exclusions={'fallback.jsonl.gz':['adapter_seconds','measurement_seconds']})
    spec.pop('plan_id');spec['plan_id']=text_sha(json.dumps(spec,sort_keys=True,ensure_ascii=False))
    # Preserve the original bootstrap and its two inputs; replace only frozen spec/helper literals.
    new_comp={n:v for n,v in helpers.items() if n not in values['HELPER_FILES']}
    first=''.join(f'COMP_SPEC = {spec!r}\n' if line.startswith('COMP_SPEC = ')
        else f'COMP_FILES = {new_comp!r}\n' if line.startswith('COMP_FILES = ')
        else line for line in codes[0].splitlines(True))
    first=first.replace("OUT = Path('/kaggle/working')/('cpu_tf1_time_diag_'", "OUT = Path('/kaggle/working')/('cpu_tf1_baseline_'").replace('planned_matches=2','planned_matches=1')
    first=first.replace('時間診断2試合・本評価加算0','不足baseline診断1試合・本評価加算0')
    generated=[first,codes[1],codes[2],runner]
    embedded=next(ast.literal_eval(n.value) for n in ast.parse(first).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='COMP_SPEC')
    assert embedded==spec, 'reference provenance changed during notebook generation'
    intro=(HERE/'DESIGN.md').read_text();markdown=intro
    cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    for i,code in enumerate(generated,1):
        ast.parse(code);cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    nb['cells']=cells;stem=ROOT/'kaggle_nb/notebooks/cpu_tf1_baseline_diagnostic'
    stem.with_suffix('.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n')
    Path(str(stem)+'_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('元30 helper一致、不足baseline 1試合、本評価加算0、plan:',spec['plan_id'])
    return generated,spec,helpers


if __name__=='__main__':build()
