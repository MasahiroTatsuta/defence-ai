"""Build TF1 diagnosis from the fixed, verified offline CPU notebook."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT/'experiments/2026-09-30_b42-l50-fresh/recovered/cpu_b42_l50_p4_20261001T003312Z_6c3406'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def build():
    notebook = read(ROOT/'kaggle_nb/notebooks/cpu_shadow_gates.ipynb')
    codes = [''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code']
    values = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    prior = values['COMP_SPEC']
    keep = ('weight_zip_name','weight_zip_sha256','weight_zip_bytes','weight_manifest',
        'checkpoint_text','agent_text','agent_sha256','base_spec','cases','anchors',
        'runtime_kernel','runtime_version','weights_kernel','weights_version')
    spec = {k:copy.deepcopy(prior[k]) for k in keep}
    protocol = read(ROOT/'experiments/2026-10-02_target-fallback-review/comparison_plan.json')
    precommit = '0583f52'
    subprocess.check_call(['git','cat-file','-e',precommit+'^{commit}'],cwd=ROOT)
    spec.update(schema=1,revision=1,experiment='target_fallback_diagnostic',auto_adopt=False,
        candidate_changes=True,planned_matches=16,performance_samples_added=0,
        deadline_seconds=10800,match_timeout_seconds=600,initializer='eager_dependency',
        fixed_weight_sha256=protocol['fixed_weight_sha256'],preimplementation_commit=precommit,
        source_measurement_plan_id=prior['plan_id'],design_protocol_id=protocol['protocol_id'],
        schedule=protocol['first_stage']['schedule'],candidate_rule=protocol['candidate_rule'],
        exploration_design=protocol['second_stage'],required_diagnostics=protocol['required_diagnostics'])
    helpers = {k:v for k,v in values['COMP_FILES'].items()
        if k not in ('shadow_validate.py','shadow_verify.py','export_shadow.py')}
    local = ('fallback_core.py','fallback_runtime.py','fallback_validate.py',
        'fallback_verify.py','inspect_decisions.py','check_outputs.py','export_fallback.py')
    helpers.update({n:(HERE/n).read_text() for n in local})
    all_helpers = {**values['HELPER_FILES'], **helpers}
    for n, source in all_helpers.items():
        ast.parse(source,filename=n)
    runner = (HERE/'run_diagnostic.py').read_text()
    spec['helper_sha256'] = {n:digest(v.encode()) for n,v in all_helpers.items()}
    spec['runner_sha256'] = digest(runner.encode())
    spec['plan_id'] = digest(json.dumps(spec,sort_keys=True,ensure_ascii=False).encode())
    lines = []
    for line in codes[0].splitlines(True):
        if line.startswith('COMP_SPEC = '):
            line = f'COMP_SPEC = {spec!r}\n'
        if line.startswith('COMP_FILES = '):
            line = f'COMP_FILES = {helpers!r}\n'
        lines.append(line)
    first = ''.join(lines).replace('cpu_shadow_gates_', 'cpu_tf1_diagnostic_')
    first = first.replace('planned_matches=9','planned_matches=16')
    first = first.replace('射撃ゲート計測の保存先:', 'TF1実装診断の保存先:')
    first = first.replace('診断9試合・固定L50・学習なし','診断16試合・固定L50・学習なし')
    generated = [first,codes[1],codes[2],runner]
    intro = (HERE/'START_HERE.md').read_text()
    cells = [dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    markdown = intro
    for i,code in enumerate(generated,1):
        ast.parse(code,filename=f'cell{i}')
        cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    notebook.update(cells=cells)
    stem = ROOT/'kaggle_nb/notebooks/cpu_target_fallback_diagnostic'
    stem.with_suffix('.ipynb').write_text(json.dumps(notebook,ensure_ascii=False,indent=1)+'\n')
    Path(str(stem)+'_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('生成: cpu_target_fallback_diagnostic.ipynb / 16試合 / plan',spec['plan_id'])
    return generated,spec,all_helpers


if __name__ == '__main__':
    build()
