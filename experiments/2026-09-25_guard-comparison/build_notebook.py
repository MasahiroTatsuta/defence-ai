"""既存オフライン復元3セルと保存版4traceを再利用する24戦比較Notebook。"""
import ast
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TRACE=ROOT/'experiments/2026-09-24_h4-trace'
ARCHIVE=TRACE/'recovered/h4_trace_20260924T155830Z_7bb3a2'


def wrapper():
    text=(TRACE/'trace_validate.py').read_text()
    replacements={
        'dest, seed = Path(sys.argv[1]), int(sys.argv[2])':'dest, seed, variant = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]',
        "sys.argv = ['validate.py']+sys.argv[3:]":"sys.argv = ['validate.py']+sys.argv[4:]",
        'recorder = Recorder(dest, Fighter, Missile)':'recorder = Recorder(dest, Fighter, Missile)\n    from experiment_runtime import Runtime, install\n    runtime = Runtime(dest, variant, recorder)',
        'recorder.after_step(self.env.manager, saved_actions, action_time)':'recorder.after_step(self.env.manager, saved_actions, action_time)\n            runtime.flush(action_time, saved_actions)',
        "runpy.run_path('validate.py',run_name='__main__')":"save(dest/'instrumentation.json', dict(variant=variant, gates=install(runtime)))\n        runpy.run_path('validate.py',run_name='__main__')",
        'recorder.close(completed)':'recorder.close(completed)\n        runtime.close(completed)',
        "note='診断ログ時間は行動計測の外側。3秒/7.5GiB制限は維持。'":"note='Policy/帰投/行動コピーは3秒計測内。gzip保存は計測外。観測/射撃ゲート計測は環境側。7.5GiB制限維持。'",
    }
    for old,new in replacements.items():
        assert text.count(old)==1,old;text=text.replace(old,new)
    return text


def build():
    notebook=json.loads((ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb').read_text())
    cells=[''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code']
    assert len(cells)==4
    helpers={name:(TRACE/name).read_text() for name in ('trace_io.py','compare_trace.py')}
    helpers.update({name:(HERE/name).read_text() for name in ('guard_core.py','instrument_deploy.py','experiment_runtime.py','compare_results.py')})
    helpers['compare_validate.py']=wrapper()
    (HERE/'compare_validate.py').write_text(helpers['compare_validate.py'])
    baseline={}
    for seed in (24092401,24092402):
        for color in ('Red','Blue'):
            dest=ARCHIVE/f'matches/{seed}_{color}_0';result=json.loads((dest/'0/validation_results.json').read_text())
            detail=next(iter(result['details'].values()))
            baseline[f'{seed}_{color}']=dict(trace=json.loads((dest/'trace_manifest.json').read_text()),
                rng_sha256=hashlib.sha256((dest/'rng_initial.json').read_bytes()).hexdigest(),
                result={k:result[k] for k in ('own','status','win','loss','draw')},detail={k:v for k,v in detail.items() if k!='finishedTime'})
    spec=dict(seeds=[24092401,24092402],variants=['A','B','C'],colors=['Red','Blue'],repeats=2,
        planned_matches=24,deadline_seconds=10800,match_timeout_seconds=600,baseline_commit='9eb2bd3',
        baseline_run=ARCHIVE.name,baseline=baseline,guard_enter_m=120000,guard_leave_m=90000,
        helper_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in helpers.items()},
        base_notebook_code_sha256=[hashlib.sha256(c.encode()).hexdigest() for c in cells[:3]])
    addition=f'\nDIAG_SPEC = {spec!r}\nDIAG_FILES = {helpers!r}\n'+'''for name,content in DIAG_FILES.items():
    (HELPERS/name).write_text(content)
    assert sha(HELPERS/name)==DIAG_SPEC['helper_sha256'][name]
state['diagnostic']=DIAG_SPEC
save(OUT/'diagnostic_spec.json',DIAG_SPEC)
save(OUT/'summary.json',state)
'''
    codes=[cells[0].replace('submission_offline_','guard_compare_').replace('planned_matches=8','planned_matches=24')+addition,cells[1],cells[2],(HERE/'run_comparison.py').read_text()]
    intro=(HERE/'plan.md').read_text()
    nb=dict(nbformat=4,nbformat_minor=4,metadata=notebook['metadata'],cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]);md=intro
    for i,code in enumerate(codes,1):
        ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        md+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data=json.dumps(nb,ensure_ascii=False,indent=1)+'\n';assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/guard_comparison.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/guard_comparison_cells.md').write_text(md)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('guard_comparison.ipynb:',len(data.encode()),'bytes; 4 cells; 24 planned matches')
    return codes,spec


if __name__=='__main__':build()
