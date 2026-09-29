"""固定81戦を保存したまま、初回行動だけを新規プロセスで比較する。"""
import ast
import copy
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN_ID = 'cpu_weights_resume_20260929T124741Z_beb663'
ARCHIVE = HERE/'recovered'/RUN_ID


def digest(data): return hashlib.sha256(data).hexdigest()
def read(path): return json.loads(Path(path).read_text())


def build():
    nb = read(ROOT/'kaggle_nb/notebooks/cpu_weight_resume.ipynb')
    codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
              if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
              and n.targets[0].id in ('SPEC','COMP_SPEC','COMP_FILES','HELPER_FILES')}
    base = values['SPEC']; spec = copy.deepcopy(values['COMP_SPEC'])
    helpers = dict(values['COMP_FILES'])
    helpers['first_action_probe.py'] = (HERE/'first_action_probe.py').read_text()
    for key in ('resume','planned_new_matches','schedule','planned_evaluation_matches','seeds','smoke_seeds','primary'):
        spec.pop(key)
    spec.update(revision=1, planned_matches=0, deadline_seconds=3600, match_timeout_seconds=180,
        experiment='cpu_startup_diagnostics',
        change='Temporary Agent eager dependency import; model load remains inside first timed action',
        helper_sha256={n:digest(v.encode()) for n,v in {**values['HELPER_FILES'],**helpers}.items()})
    original = (ARCHIVE/'payload/eval/SubmissionAgent/__init__.py').read_text()
    assert digest(original.encode()) == base['agent_files']['__init__.py']
    assert original.count('\nimport torch\n') == 1
    candidate = original.replace('\nimport torch\n', '\nimport torch\nfrom torch.fx.experimental.symbolic_shapes import expect_true as _torch_expect_true\n')
    # 唯一の変更が依存importであることをASTでも検査。重みロード/推論の移動は禁止。
    tree = ast.parse(candidate); original_tree = ast.parse(original)
    added = [n for n in tree.body if isinstance(n,ast.ImportFrom) and n.module=='torch.fx.experimental.symbolic_shapes']
    assert len(added)==1
    tree.body.remove(added[0]); assert ast.dump(tree)==ast.dump(original_tree)
    cards = [(w,c,26092914) for w in ('L50','A26','B42') for c in ('Red','Blue')]+[('L50','Blue',26092915)]
    reference = {}
    for weight,color,seed in cards:
        source = ARCHIVE/'matches'/f'evaluation_BenchMark_{seed}_{color}_{weight}'
        trace = read(source/'trace_manifest.json'); actions = None
        if trace['completed']:
            with gzip.open(source/'trace.jsonl.gz','rt') as f:
                next(f); first = json.loads(next(f))
            assert first['index']==1 and first['action_time']==0
            actions = {k:v for k,v in first['actions'].items() if k.startswith(color+'_')}
            assert len(actions)==4
        reference[f'{weight}_{color}_{seed}'] = dict(
            initial_state_sha256=trace['initial_state_sha256'], config_sha256=trace['config_sha256'],
            rng_sha256=digest((source/'rng_initial.json').read_bytes()), actions=actions)
    schedule = []
    for repeat in (1,2):
        for index,(weight,color,seed) in enumerate(cards):
            modes = ['original','eager_dependency']
            if (index+repeat)%2: modes.reverse()
            schedule.extend([weight,color,seed,repeat,mode] for mode in modes)
    diag = dict(source_kernel='masahirotatsuta/defence-ai9',source_version=2,source_run=RUN_ID,
        retained_matches=81,remaining_matches=51,planned_trials=28,full_matches=0,
        agent_text=dict(original=original,eager_dependency=candidate),
        agent_sha256=dict(original=digest(original.encode()),eager_dependency=digest(candidate.encode())),
        reference=reference,schedule=schedule,auto_adopt=False)
    lines = codes[0].splitlines(True)
    for i,line in enumerate(lines):
        if line.startswith('COMP_SPEC = '): lines[i]=f'COMP_SPEC = {spec!r}\n'
        if line.startswith('COMP_FILES = '): lines[i]=f'COMP_FILES = {helpers!r}\n'
    first = ''.join(lines).replace('STARTED+8*3600','STARTED+3600').replace("('cpu_weights_resume_'","('cpu_startup_'")
    first = first.replace('planned_matches=132','planned_matches=0, planned_trials=28')
    first = first.replace("print('CPU比較の保存先:', OUT, '予定:', COMP_SPEC['planned_matches'], '戦', flush=True)",
                          "print('CPU初回行動診断の保存先:', OUT, '予定: 28回 / 完走対戦数: 0', flush=True)")
    first += f'\nDIAG_SPEC = {diag!r}\nsave(OUT/"diagnostic_spec.json", DIAG_SPEC)\n'
    codes = [first,codes[1],codes[2],(HERE/'run_diagnostics.py').read_text()]
    intro = (HERE/'plan.md').read_text(); markdown = intro
    cells = [dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    for i,code in enumerate(codes,1):
        ast.parse(code)
        cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    output = dict(nbformat=4,nbformat_minor=4,metadata=nb['metadata'],cells=cells)
    data = json.dumps(output,ensure_ascii=False,indent=1)+'\n';assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/cpu_startup_diagnostics.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/cpu_startup_diagnostics_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(diag,ensure_ascii=False,indent=2)+'\n')
    print('CPU初回行動診断Notebook:',len(data.encode()),'bytes / 28 trials / no full matches')
    return codes,spec,diag


if __name__=='__main__': build()
