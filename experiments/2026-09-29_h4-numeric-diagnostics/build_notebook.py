"""成功Inputを維持し、比較Bだけの数値診断Notebookを生成。"""
import ast
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-09-28_h4-gpu-comparison'
HELPERS=('numeric_diagnostics.py','patch_training.py','diagnostic_logs.py','runtime.py','launch_diagnostic.py',
         'prepare_diagnostic.py','selftest_gpu.py','verify_diagnostic.py')

def build():
    nb=json.loads((ROOT/'kaggle_nb/notebooks/gpu_h4_comparison.ipynb').read_text())
    codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    code=codes[0];tree=ast.parse(code)
    assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='HELPERS')
    helpers=ast.literal_eval(assignment.value)
    helpers.update({name:(HERE/name).read_text() for name in HELPERS})
    lines=code.splitlines(True);lines[assignment.lineno-1:assignment.end_lineno]=[f'HELPERS={helpers!r}\n'];code=''.join(lines)
    code=code.replace('SMOKE_STARTED+8*3600','SMOKE_STARTED+19800').replace("'gpu_h4_compare_'","'gpu_h4_diag_'")
    code=code.replace("state=dict(status='preparing',comparison_revision=1", "from patch_training import main as patch_training\npatch_training(PAYLOAD)\nSOURCE_HASHES['sample/handyrl/train.py']=hashlib.sha256((PAYLOAD/'sample/handyrl/train.py').read_bytes()).hexdigest()\nstate=dict(status='preparing',diagnostic_revision=1")
    code=code.replace('training_target_seconds_per_arm=10800,notebook_budget_seconds=28800','training_target_updates=20000,notebook_budget_seconds=19800')
    code=code.replace('GPU比較の保存先:','数値診断の保存先:')
    setup=codes[1].replace('/tmp/gpu_h4_compare_venv310','/tmp/gpu_h4_diag_venv310')
    prepare=codes[2].replace("helpers/prepare_pair.py","helpers/prepare_diagnostic.py").replace("OUT/'prepare_pair.log'","OUT/'prepare_diagnostic.log'")
    prepare=prepare.replace("    for color in ('Blue','Red'):", "    run([PY,str(PAYLOAD/'helpers/selftest_gpu.py'),str(OUT/'selftest')],OUT/'selftest.log',\n        timeout=300,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)\n    assert json.loads((OUT/'selftest/selftest.json').read_text())['status']=='passed'\n    for color in ('Blue','Red'):")
    train='''assert state['status']=='ready_to_train'
dest=OUT/'B_h4'
try:
    if SMOKE_DEADLINE-time.monotonic()<4*3600+25*60:
        raise TimeoutError('診断を短縮せず停止: 残り時間が不足しています')
    state.update(status='training',active_arm='B_h4');save(OUT/'summary.json',state)
    seconds=run([PY,'-u',str(PAYLOAD/'helpers/launch_diagnostic.py'),str(dest/'training_config.yaml')],
        dest/'training.log',timeout=4*3600+20*60,deadline=SMOKE_DEADLINE-5*60,cwd=REPO,env=env)
    run([PY,str(PAYLOAD/'helpers/verify_diagnostic.py'),str(dest)],dest/'diagnostic_check.log',
        timeout=240,deadline=SMOKE_DEADLINE,cwd=REPO,env=dict(env,CUDA_VISIBLE_DEVICES=''))
    report=json.loads((dest/'diagnostic_check.json').read_text())
    assert report['status'] in ('completed_without_reproduction','diagnostic_budget_exhausted')
    state.update(status=report['status'],diagnostic_check=report,training_process_seconds=seconds)
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    failure=dest/'numeric_diagnostics/failure.json'
    if failure.exists():state['numeric_failure']=json.loads(failure.read_text())
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-SMOKE_STARTED
    state['saved_checkpoints']=sorted(str(p.relative_to(OUT)) for p in OUT.glob('*/training/*/policies/checkpoints/Learner-*.pth'))
    save(OUT/'summary.json',state)
    print('診断結果:',state['status'],'保存先:',OUT)
'''
    intro=(HERE/'plan.md').read_text();result=dict(nbformat=4,nbformat_minor=4,metadata=nb['metadata'],cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]);md=intro
    for i,cell in enumerate((code,setup,prepare,train),1):
        ast.parse(cell);result['cells'].append(dict(cell_type='code',metadata={},source=cell.splitlines(True),execution_count=None,outputs=[]))
        md+=f'\n## セル{i}\n\n```python\n{cell.rstrip()}\n```\n'
    (ROOT/'kaggle_nb/notebooks/gpu_h4_diagnostics.ipynb').write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    (ROOT/'kaggle_nb/notebooks/gpu_h4_diagnostics_cells.md').write_text(md)
    from patch_training import patch
    src=OLD/'recovered/gpu_h4_compare_20260928T115539Z_e085a7/payload/sample/handyrl/train.py'
    (HERE/'manifest.json').write_text(json.dumps(dict(helper_sha256={n:hashlib.sha256(v.encode()).hexdigest() for n,v in helpers.items()},
        training_before_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),training_after_sha256=hashlib.sha256(patch(src.read_text()).encode()).hexdigest(),
        checkpoint_before_changes='6c03b90'),indent=2)+'\n')
    return result

if __name__=='__main__':build();print('Generated numeric diagnostics Notebook')
