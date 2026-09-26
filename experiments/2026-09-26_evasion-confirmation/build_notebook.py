"""保存版5の実行helperをそのまま使い、4再現+80比較の4セルNotebookを生成。"""
import ast
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREVIOUS=ROOT/'experiments/2026-09-25_guard-comparison'
ARCHIVE=PREVIOUS/'recovered/guard_compare_20260925T094145Z_e8ae40'


def build():
    nb=json.loads((ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb').read_text())
    base=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code'];assert len(base)==4
    names=('trace_io.py','compare_trace.py','guard_core.py','instrument_deploy.py','experiment_runtime.py','compare_results.py','compare_validate.py')
    helpers={n:(ARCHIVE/'helpers'/n).read_text() for n in names}
    helpers['inspect_decisions.py']=(PREVIOUS/'inspect_decisions.py').read_text()
    helpers.update({n:(HERE/n).read_text() for n in ('check_outputs.py','analyze.py')})
    baseline={}
    for v in ('A','C'):
        for c in ('Red','Blue'):
            dest=ARCHIVE/f'matches/{v}_24092401_{c}_0';result=json.loads((dest/'0/validation_results.json').read_text())
            detail=next(iter(result['details'].values()));decision=json.loads((dest/'decision_manifest.json').read_text())
            baseline[f'{v}_{c}']=dict(trace=json.loads((dest/'trace_manifest.json').read_text()),
                rng_sha256=hashlib.sha256((dest/'rng_initial.json').read_bytes()).hexdigest(),
                result={k:result[k] for k in ('own','status','win','loss','draw')},
                detail={k:v for k,v in detail.items() if k!='finishedTime'},
                decision={k:v for k,v in decision.items() if k not in ('recording_seconds','note')})
    seeds=list(range(26092601,26092621))
    schedule=[['anchor',24092401,c,v] for c in ('Red','Blue') for v in ('A','C')]
    for i,s in enumerate(seeds):
        for c in (('Red','Blue') if i%2==0 else ('Blue','Red')):
            for v in (('A','C') if i%2==0 else ('C','A')):schedule.append(['evaluation',s,c,v])
    spec=dict(seeds=seeds,variants=['A','C'],colors=['Red','Blue'],planned_matches=84,
        evaluation_matches=80,anchor_matches=4,deadline_seconds=8*3600,match_timeout_seconds=600,
        baseline_commit='8632ee2',baseline_run=ARCHIVE.name,baseline=baseline,schedule=schedule,
        primary='mean of 20 within-seed Red/Blue averages of paired C-A score differences; sample SE across seeds',
        threshold_se=2,auto_adopt=False,
        helper_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in helpers.items()},
        base_notebook_code_sha256=[hashlib.sha256(c.encode()).hexdigest() for c in base[:3]])
    addition=f'\nDIAG_SPEC = {spec!r}\nDIAG_FILES = {helpers!r}\n'+'''for name,content in DIAG_FILES.items():
    (HELPERS/name).write_text(content)
    assert sha(HELPERS/name)==DIAG_SPEC['helper_sha256'][name]
state['diagnostic']=DIAG_SPEC
save(OUT/'diagnostic_spec.json',DIAG_SPEC)
save(OUT/'summary.json',state)
'''
    first=base[0].replace('submission_offline_','evasion_confirm_').replace('planned_matches=8','planned_matches=84').replace('DEADLINE = STARTED+3*3600','DEADLINE = STARTED+8*3600')
    codes=[first+addition,base[1],base[2],(HERE/'run_confirmation.py').read_text()]
    intro=(HERE/'plan.md').read_text();markdown=intro
    out=dict(nbformat=4,nbformat_minor=4,metadata=nb['metadata'],cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))])
    for i,code in enumerate(codes,1):
        ast.parse(code);out['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data=json.dumps(out,ensure_ascii=False,indent=1)+'\n';assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/evasion_confirmation.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/evasion_confirmation_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('evasion_confirmation.ipynb:',len(data.encode()),'bytes; 4 cells; 4 anchors + 80 evaluation matches')
    return codes,spec


if __name__=='__main__':build()
