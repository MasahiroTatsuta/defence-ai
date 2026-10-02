"""Freeze all four notebooks using the diagnosed helpers byte for byte."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIAG = ROOT/'experiments/2026-10-02_target-fallback-implementation'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build():
    read = lambda p: json.loads(p.read_text())
    verified = read(DIAG/'recovery_verification.json')
    old = read(DIAG/'manifest.json')
    assert verified['complete'] and verified['error_matches']==0
    assert verified['plan_id']==old['plan_id'] and verified['completed_matches']==16
    subprocess.run(['git','cat-file','-e','d7b724f^{commit}'],cwd=ROOT,check=True)
    nb = read(ROOT/'kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb')
    codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['COMP_SPEC']==old
    helpers={**values['HELPER_FILES'],**values['COMP_FILES']}
    assert {n:digest(s.encode()) for n,s in helpers.items()}==old['helper_sha256']
    runner=(HERE/'run_part.py').read_text()
    spec=copy.deepcopy(old)
    design=spec['exploration_design']
    spec.update(experiment='tf1_fresh_exploration',revision=1,
        preexploration_commit='d7b724f',diagnostic_plan_id=old['plan_id'],
        diagnostic_verification_sha256=digest((DIAG/'recovery_verification.json').read_bytes()),
        planned_matches=160,planned_parts=4,deadline_seconds=21600,
        previous_results_included=False,performance_samples_added=0,
        variants=['A','TF1'],colors=['Red','Blue'],opponents=['H4','BenchMark'],
        seeds=design['independent_new_seeds'],parts=design['parts'],anchors={},
        schedule=[c for part in design['parts'] for c in part['schedule']],
        runner_sha256=digest(runner.encode()))
    spec.pop('plan_id')
    spec['plan_id']=digest(json.dumps(spec,sort_keys=True,ensure_ascii=False).encode())
    from fresh_analysis import validate_plan
    validate_plan(spec)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    for part in range(1,5):
        first=''.join(f'COMP_SPEC = {spec!r}\n' if line.startswith('COMP_SPEC = ') else line
            for line in codes[0].splitlines(True))
        first=first.replace('STARTED = time.monotonic()',f'PART = {part}\nSTARTED = time.monotonic()')
        first=first.replace('DEADLINE = STARTED+3*3600','DEADLINE = STARTED+6*3600')
        first=first.replace("('cpu_tf1_diagnostic_'+", "(f'cpu_tf1_fresh_p{PART}_'+")
        first=first.replace('planned_matches=16, run_id=OUT.name','planned_matches=40, part=PART, run_id=OUT.name')
        first=first.replace('TF1実装診断の保存先:', 'TF1比較の保存先:').replace('診断16試合・固定L50・学習なし','40試合・固定L50・学習なし')
        generated=[first,codes[1],codes[2],runner]
        intro=(HERE/'START_HERE.md').read_text()+f'\nこのNotebookは第{part}回40試合、seed {spec["parts"][part-1]["seeds"][0]}〜{spec["parts"][part-1]["seeds"][-1]}です。\n'
        cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
        markdown=intro
        for i,code in enumerate(generated,1):
            ast.parse(code)
            cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
            markdown+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
        built=copy.deepcopy(nb);built['cells']=cells
        stem=ROOT/f'kaggle_nb/notebooks/cpu_tf1_fresh_part{part}'
        stem.with_suffix('.ipynb').write_text(json.dumps(built,ensure_ascii=False,indent=1)+'\n')
        Path(str(stem)+'_cells.md').write_text(markdown)
    print('160試合/4分割40、固定plan:',spec['plan_id'])
    return spec,helpers


if __name__=='__main__':
    build()
