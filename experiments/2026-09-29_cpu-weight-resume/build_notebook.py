"""元のCPU比較条件を固定し、記録修正と検証済み33戦の引継ぎを組み込む。"""
import ast
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT/'experiments/2026-09-29_cpu-weight-comparison'
RUN_ID = 'cpu_weights_20260929T063448Z_a7bf8a'
ARCHIVE = PREVIOUS/'recovered'/RUN_ID


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def build():
    nb = json.loads((ROOT/'kaggle_nb/notebooks/cpu_weight_comparison.ipynb').read_text())
    old = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    assignments = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(old[0]).body
                   if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
                   and n.targets[0].id in ('COMP_SPEC','COMP_FILES','HELPER_FILES')}
    spec = copy.deepcopy(assignments['COMP_SPEC']); helpers = dict(assignments['COMP_FILES'])
    initial_helpers = dict(assignments['HELPER_FILES'])
    initial_helpers['select_runtime_bundle.py'] = (HERE/'select_runtime_bundle.py').read_text()
    for name in ('trace_io.py','check_outputs.py','missile_state.py','resume_state.py','replay_check.py'):
        helpers[name] = (HERE/name).read_text()
    inventory = json.loads((PREVIOUS/'recovery_inventory.json').read_text())
    assert len(inventory) == 586
    report = json.loads((PREVIOUS/'recovery_report.json').read_text())
    spec.update(revision=3, planned_new_matches=99,
                resume=dict(kernel='masahirotatsuta/defence-ai8', version=2, run_id=RUN_ID,
                            completed_matches=33, failed_card=report['failed_card'],
                            files={n:v['sha256'] for n,v in inventory.items() if not n.endswith('.pyc')}),
                helper_sha256={n:digest(v.encode()) for n,v in {**initial_helpers, **helpers}.items()},
                change='Select pristine runtime bundle independently of discovery order; retain missile fix and 33-match resume')
    lines = old[0].splitlines(True)
    for i,line in enumerate(lines):
        if line.startswith('HELPER_FILES = '): lines[i] = f'HELPER_FILES = {initial_helpers!r}\n'
        if line.startswith('COMP_SPEC = '): lines[i] = f'COMP_SPEC = {spec!r}\n'
        if line.startswith('COMP_FILES = '): lines[i] = f'COMP_FILES = {helpers!r}\n'
    first = ''.join(lines).replace("('cpu_weights_'", "('cpu_weights_resume_'")
    start = first.index('    candidates = []\n')
    end = first.index("    assert metadata['source_run']", start)
    first = first[:start]+'''    from select_runtime_bundle import select_runtime_bundle
    BUNDLE, metadata, inspected = select_runtime_bundle('/kaggle/input', SPEC)
    state.update(input_bundle=str(BUNDLE), runtime_bundle_selection=inspected)
    save(OUT/'summary.json', state)
    print('使用するCPU準備環境:', BUNDLE, flush=True)
'''+first[end:]
    codes = [first, old[1], old[2], (HERE/'run_resume.py').read_text()]
    intro = (HERE/'plan.md').read_text(); markdown = intro
    out = dict(nbformat=4, nbformat_minor=4, metadata=nb['metadata'],
               cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    for i,code in enumerate(codes,1):
        ast.parse(code)
        out['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data = json.dumps(out,ensure_ascii=False,indent=1)+'\n'; assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/cpu_weight_resume.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/cpu_weight_resume_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('CPU再開Notebook:',len(data.encode()),'bytes; inherited 33 / new 99 / planned 132')
    return codes,spec


if __name__ == '__main__':
    build()
