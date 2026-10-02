"""Build a self-contained Kaggle diagnostic using the verified CPU preparation."""
import ast
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT/'experiments/2026-09-30_b42-l50-fresh/recovered/cpu_b42_l50_p4_20261001T003312Z_6c3406'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def build():
    original = read(ROOT/'kaggle_nb/notebooks/cpu_b42_l50_part4.ipynb')
    codes = [''.join(c['source']) for c in original['cells'] if c['cell_type']=='code']
    values = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    inherited = values['COMP_SPEC']
    keep = ('weight_zip_name','weight_zip_sha256','weight_zip_bytes','weight_manifest',
            'checkpoint_text','agent_text','agent_sha256','base_spec')
    spec = {k:copy.deepcopy(inherited[k]) for k in keep}
    summaries = read(ROOT/'results/deepresearch_stage2_20261001/attach_now/02_MATCH_SUMMARIES.json')
    selected = {s['case']:s for s in summaries if s['candidate']=='L50'}
    assert set(selected) == {'C01','C02','C03','C04'}
    cases = {}
    anchors = {}
    for case,s in selected.items():
        source = ROOT/s['source_directory']
        for name,h in s['source_files_sha256'].items():
            assert digest((source/name).read_bytes()) == h
        result = read(source/'0/validation_results.json')
        detail = next(iter(result['details'].values()))
        decision = read(source/'decision_manifest.json')
        anchors[case] = dict(trace=read(source/'trace_manifest.json'),
            rng_sha256=digest((source/'rng_initial.json').read_bytes()),
            result={k:result[k] for k in ('own','status','win','loss','draw')},
            detail={k:v for k,v in detail.items() if k!='finishedTime'},
            decision={k:decision[k] for k in ('completed','canonicalization_version','variant','frames',
                'policy_calls','changed_actions','return_actions','mws_priority_actions','sha256','uncompressed_bytes')})
        cases[case] = dict(seed=s['seed'],color=s['color'],opponent='H4',candidate='L50',
            original_directory=s['source_directory'],original_files_sha256=s['source_files_sha256'])
    schedule = [['C01','baseline',1],['C01','shadow',1],['C01','baseline',2]]
    schedule += [[case,mode,1] for case in ('C02','C03','C04') for mode in ('baseline','shadow')]
    spec.update(schema=1,revision=1,experiment='shadow_gates',auto_adopt=False,candidate_changes=False,
        cases=cases,anchors=anchors,schedule=schedule,planned_matches=9,
        performance_samples_added=0,deadline_seconds=10800,match_timeout_seconds=600,
        runtime_kernel='masahirotatsuta/defence-ai4',runtime_version=2,
        weights_kernel='masahirotatsuta/defence-ai11',weights_version=1,
        max_measurement_seconds_per_agent=.25,initializer='eager_dependency',
        measurement_uses_current_observed_targets_only=True,
        measurement_note='Reuse existing raw-double calcRNorm results. Additional audited isLaunchableAt reads only; no state-changing APIs.')
    helpers = dict(values['COMP_FILES'])
    helpers.pop('fresh_analysis.py',None)
    helpers.update({name:(HERE/name).read_text() for name in (
        'shadow_core.py','shadow_runtime.py','shadow_verify.py','export_shadow.py')})
    validate = (ARCHIVE/'helpers/compare_validate.py').read_text()
    validate = validate.replace('import random\n','import random\nimport hashlib\n')
    validate = validate.replace('dest, seed, variant =', 'dest, seed, mode =')
    validate = validate.replace("from experiment_runtime import Runtime, install\n    runtime = Runtime(dest, variant, recorder)",
        """from shadow_runtime import ShadowRuntime, install
    assert mode in ('baseline','shadow')
    variant = 'A'
    def rng_digest():
        n = np.random.get_state()
        blob = (repr(random.getstate()).encode() + n[1].tobytes()
                + repr((n[0],n[2],n[3],n[4])).encode() + torch.get_rng_state().numpy().tobytes())
        return hashlib.sha256(blob).hexdigest()
    runtime = ShadowRuntime(dest, recorder, mode=='shadow', rng_digest,
                            sys.argv[sys.argv.index('--color')+1])""")
    validate = validate.replace('recorder.reset(self.env.manager, self.matchInfo)\n',
        "recorder.reset(self.env.manager, self.matchInfo)\n            runtime.pipeline(self.env.manager, 'reset')\n")
    validate = validate.replace('runtime.flush(action_time, saved_actions)',
        "runtime.pipeline(self.env.manager, 'after_step')\n            runtime.flush(action_time, saved_actions)")
    validate = validate.replace('dict(variant=variant, gates=install(runtime))',
        'dict(variant=variant, measurement_mode=mode, gates=install(runtime))')
    ast.parse(validate)
    assert "mode=='shadow'" in validate and validate.count('runtime.pipeline(') == 2
    helpers['shadow_validate.py'] = validate
    (HERE/'shadow_validate.py').write_text(validate)
    runner = (HERE/'run_shadow.py').read_text()
    all_helpers = {**values['HELPER_FILES'],**helpers}
    for name,source in all_helpers.items():
        ast.parse(source,filename=name)
    spec['helper_sha256'] = {n:digest(v.encode()) for n,v in all_helpers.items()}
    spec['runner_sha256'] = digest(runner.encode())
    audited = ['simulator/src/Fighter.cpp','simulator/src/Missile.cpp',
        'simulator/include/util/TableData.h','simulator/user_plugins/BasicAgentUtility/src/util/MissileRangeUtility.cpp',
        str((ARCHIVE/'payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py').relative_to(ROOT))]
    spec['local_source_sha256'] = {n:digest((ROOT/n).read_bytes()) for n in audited}
    spec['plan_id'] = digest(json.dumps(spec,sort_keys=True,ensure_ascii=False).encode())
    lines = []
    for line in codes[0].splitlines(True):
        if line.startswith('PART = '):
            continue
        if line.startswith('COMP_SPEC = '):
            line = f'COMP_SPEC = {spec!r}\n'
        if line.startswith('COMP_FILES = '):
            line = f'COMP_FILES = {helpers!r}\n'
        lines.append(line)
    first = ''.join(lines)
    first = first.replace('DEADLINE = STARTED+6*3600','DEADLINE = STARTED+3*3600')
    first = first.replace("(f'cpu_b42_l50_p{PART}_'", "('cpu_shadow_gates_'")
    first = first.replace('planned_matches=40, part=PART','planned_matches=9')
    first = first.replace("'B42/L50追加探索の保存先:'", "'射撃ゲート計測の保存先:'")
    first = first.replace("'第4/4回・新規40戦'", "'診断9試合・固定L50・学習なし'")
    assert not any(isinstance(n,ast.Name) and n.id=='PART' for n in ast.walk(ast.parse(first)))
    assert "OUT = Path('/kaggle/working')/('cpu_shadow_gates_'" in first
    assert 'DEADLINE = STARTED+3*3600' in first
    generated = [first,codes[1],codes[2],runner]
    intro = (HERE/'START_HERE.md').read_text()
    cells = [dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    markdown = intro
    for i,code in enumerate(generated,1):
        ast.parse(code,filename=f'cell{i}')
        cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    notebook = dict(nbformat=4,nbformat_minor=4,metadata=original['metadata'],cells=cells)
    stem = ROOT/'kaggle_nb/notebooks/cpu_shadow_gates'
    stem.with_suffix('.ipynb').write_text(json.dumps(notebook,ensure_ascii=False,indent=1)+'\n')
    Path(str(stem)+'_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('生成: cpu_shadow_gates.ipynb / 診断9試合 / plan',spec['plan_id'])
    return generated,spec


if __name__ == '__main__':
    build()
