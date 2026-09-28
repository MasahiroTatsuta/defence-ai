"""保存版6の復元/計測を再利用し、射撃しきい値の16戦Notebookを生成。"""
import ast
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREVIOUS=ROOT/'experiments/2026-09-26_evasion-confirmation'
ARCHIVE=PREVIOUS/'recovered/evasion_confirm_20260926T120911Z_cc2803'


def build():
    nb=json.loads((ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb').read_text())
    base=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code'];assert len(base)==4
    names=('trace_io.py','compare_trace.py','guard_core.py','instrument_deploy.py','experiment_runtime.py','compare_results.py','compare_validate.py')
    helpers={n:(ARCHIVE/'helpers'/n).read_text() for n in names}
    helpers.update({n:(HERE/n).read_text() for n in ('experiment_runtime.py','inspect_decisions.py','check_outputs.py','analyze.py','threshold_core.py','compare_validate.py','action_timing.py')})
    baseline={}
    for seed in (26092604,26092606):
        for c in ('Red','Blue'):
            dest=ARCHIVE/f'matches/evaluation_A_{seed}_{c}';result=json.loads((dest/'0/validation_results.json').read_text())
            detail=next(iter(result['details'].values()));decision=json.loads((dest/'decision_manifest.json').read_text())
            baseline[f'{seed}_{c}']=dict(trace=json.loads((dest/'trace_manifest.json').read_text()),
                rng_sha256=hashlib.sha256((dest/'rng_initial.json').read_bytes()).hexdigest(),
                result={k:result[k] for k in ('own','status','win','loss','draw')},
                detail={k:v for k,v in detail.items() if k!='finishedTime'},
                decision={k:v for k,v in decision.items() if k not in ('recording_seconds','note')})
    seeds=[26092604,26092606]
    spec=dict(seeds=seeds,variants=['A','D'],colors=['Red','Blue'],repeats=2,planned_matches=16,
        deadline_seconds=3*3600,match_timeout_seconds=600,threshold_index=5,threshold_value=0.5,
        baseline_commit='57dafd6',baseline_run=ARCHIVE.name,diagnostic_revision=2,baseline=baseline,auto_adopt=False,
        schedule=[[v,s,c,r] for v in ('A','D') for s in seeds for c in ('Red','Blue') for r in (0,1)],
        helper_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in helpers.items()},
        base_notebook_code_sha256=[hashlib.sha256(c.encode()).hexdigest() for c in base[:3]])
    addition=f'\nDIAG_SPEC = {spec!r}\nDIAG_FILES = {helpers!r}\n'+'''for name,content in DIAG_FILES.items():
    (HELPERS/name).write_text(content)
    assert sha(HELPERS/name)==DIAG_SPEC['helper_sha256'][name]
state['diagnostic']=DIAG_SPEC
save(OUT/'diagnostic_spec.json',DIAG_SPEC)
save(OUT/'summary.json',state)
'''
    first=base[0].replace('submission_offline_','shot_threshold_').replace('planned_matches=8','planned_matches=16')
    codes=[first+addition,base[1],base[2],(HERE/'run_comparison.py').read_text()]
    intro=(HERE/'plan.md').read_text();markdown=intro
    out=dict(nbformat=4,nbformat_minor=4,metadata=nb['metadata'],cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))])
    for i,code in enumerate(codes,1):
        ast.parse(code);out['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data=json.dumps(out,ensure_ascii=False,indent=1)+'\n';assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/shot_threshold_diagnostics_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('shot_threshold_diagnostics.ipynb:',len(data.encode()),'bytes; 4 cells; 16 diagnostic matches')
    return codes,spec


if __name__=='__main__':build()
