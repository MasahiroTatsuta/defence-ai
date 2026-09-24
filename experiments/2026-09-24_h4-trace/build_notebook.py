"""実行済みオフライン環境復元3セルを再利用し、診断を追加する。"""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def build():
    source = ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb'
    notebook = json.loads(source.read_text())
    cells = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
    assert len(cells) == 4
    helpers = {name:(HERE/name).read_text() for name in ('trace_io.py','trace_validate.py','compare_trace.py')}
    spec = dict(seeds=[24092401,24092402], opponent='H4', repeats=2, colors=['Red','Blue'],
        planned_matches=8, deadline_seconds=10800, match_timeout_seconds=600, trace_limit_bytes=128*1024**2,
        baseline_commit='782093f',
        helper_sha256={name:hashlib.sha256(text.encode()).hexdigest() for name,text in helpers.items()},
        base_notebook_code_sha256=[hashlib.sha256(c.encode()).hexdigest() for c in cells[:3]])
    addition = f'\nDIAG_SPEC = {spec!r}\nDIAG_FILES = {helpers!r}\n'+'''for name,content in DIAG_FILES.items():
    (HELPERS/name).write_text(content)
    assert sha(HELPERS/name) == DIAG_SPEC['helper_sha256'][name]
state['diagnostic'] = DIAG_SPEC
save(OUT/'diagnostic_spec.json',DIAG_SPEC)
save(OUT/'summary.json',state)
'''
    codes = [cells[0].replace('submission_offline_','h4_trace_')+addition,cells[1],cells[2],(HERE/'run_diagnostics.py').read_text()]
    intro = (HERE/'plan.md').read_text()
    nb = dict(nbformat=4,nbformat_minor=4,metadata=notebook['metadata'],
        cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))])
    md = intro
    for i,code in enumerate(codes,1):
        ast.parse(code)
        nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data = json.dumps(nb,ensure_ascii=False,indent=1)+'\n'
    assert len(data.encode()) < 1000000
    (ROOT/'kaggle_nb/notebooks/h4_guard_diagnostics.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/h4_guard_diagnostics_cells.md').write_text(md)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('h4_guard_diagnostics.ipynb:',len(data.encode()),'bytes; 4 cells, 8 planned matches')
    return codes,spec


if __name__ == '__main__':
    build()
