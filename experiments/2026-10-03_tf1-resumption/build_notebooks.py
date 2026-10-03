"""Generate 19 self-contained notebooks without touching the frozen protocol."""
import copy
import subprocess
from common import *

def build():
    subprocess.run(['git','cat-file','-e','d0c945b^{commit}'],cwd=ROOT,check=True)
    protocol=read(PROTOCOL/'manifest.json');original=read(FRESH/'manifest.json')
    source=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_fresh_part1.ipynb')
    cells=codes(source);values=literals(cells[0]);assert values['COMP_SPEC']==original
    helpers={**values['HELPER_FILES'],**values['COMP_FILES']}
    assert {n:text_sha(s) for n,s in helpers.items()}==protocol['core_helper_sha256']
    spec=copy.deepcopy(original)
    spec.update(experiment='tf1_fresh_resumption_execution',revision=1,
        preimplementation_commit='d0c945b',source_plan_id=original['plan_id'],
        resume_protocol_id=protocol['plan_id'],protocol_sha256=sha(PROTOCOL/'manifest.json'),
        batches=protocol['batches'],execution=protocol['execution'],match_timeout_seconds=1800,
        runner_sha256=sha(HERE/'run_batch.py'),source_analysis_sha256=sha(FRESH/'fresh_analysis.py'))
    spec.pop('plan_id');spec['plan_id']=digest(spec)
    validate_execution(spec);save(HERE/'manifest.json',spec)
    for batch in range(1,20):
        count=spec['batches'][batch-1]['planned_matches']
        first=''.join(f'COMP_SPEC = {spec!r}\n' if line.startswith('COMP_SPEC = ')
            else f'BATCH = {batch}\n' if line.startswith('PART = ')
            else line for line in cells[0].splitlines(True))
        first=first.replace("OUT = Path('/kaggle/working')/(f'cpu_tf1_fresh_p{PART}_'",
            "OUT = Path('/kaggle/working')/(f'cpu_tf1_resume_b{BATCH:02d}_'")
        first=first.replace('planned_matches=40, part=PART',f'planned_matches={count}, batch=BATCH')
        first=first.replace('TF1比較の保存先:', 'TF1再開の保存先:').replace('40試合・固定L50・学習なし',f'{count}試合・固定L50・学習なし')
        assert literals(first)['COMP_SPEC']==spec and literals(first)['BATCH']==batch
        generated=[first,cells[1],cells[2],(HERE/'run_batch.py').read_text()]
        intro=(HERE/'DESIGN.md').read_text()+f'\n第{batch}回、元index {spec["batches"][batch-1]["schedule"][0]["original_index"]}〜{spec["batches"][batch-1]["schedule"][-1]["original_index"]}、{count}試合。\n'
        nb=copy.deepcopy(source);nb['cells']=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
        markdown=intro
        for i,s in enumerate(generated,1):
            ast.parse(s);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True)))
            markdown+=f'\n## セル{i}\n\n```python\n{s.rstrip()}\n```\n'
        save(notebook(batch),nb)
        Path(str(notebook(batch).with_suffix(''))+'_cells.md').write_text(markdown)
        check_notebook(batch,spec)
    return spec,helpers

if __name__=='__main__':
    spec,_=build();print('19回/148試合、元30 helper保持、実行plan:',spec['plan_id'])
