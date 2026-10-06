"""Only the missing same-CPU pair, then the original fresh160 schedule."""
import ast
import copy
from campaign_common import *
from inheritance import validate


def build():
    assert len(validate())==5
    prior=read(ROOT/'experiments/2026-10-06_ep1-retry/campaign.json')
    execution=read(ROOT/'experiments/2026-10-06_ep1-resumption/execution.json')
    repair=read(HERE/'anchor_repair.json');assert repair['status']=='passed'
    execution['anchors']['1']=repair['replacement_anchor']
    execution.pop('execution_id')
    execution.update(preimplementation_commit='afd3ff6',previous_campaign_id=read(ROOT/'experiments/2026-10-06_ep1-resumption/campaign.json')['campaign_id'],
        inherited_diagnostic_matches=14,retain_failed_129=True,remaining_diagnostic_matches=2,retain_failed_151=True)
    execution['source_pins'].update(repair['source_pins'])
    execution['source_pins'][str((HERE/'anchor_repair.json').relative_to(ROOT))]=sha(HERE/'anchor_repair.json')
    execution['source_pins'][str((HERE/'inheritance.json').relative_to(ROOT))]=sha(HERE/'inheritance.json')
    execution['execution_id']=digest(execution);save(HERE/'execution.json',execution)
    extra={n:(HERE/n).read_text() for n in execution['extra_helper_sha256']}
    base=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb');cells=codes(base);jobs=[]
    old_jobs=[prior['jobs'][4],*prior['jobs'][6:]]
    for number,old_job in enumerate(old_jobs,1):
        phase,cards=old_job['phase'],old_job['schedule']
        job_spec=dict(job=number,phase=phase,planned_matches=len(cards),schedule=cards)
        first=cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first=first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_ep1_mount_j{JOB:02d}_'")
        first=first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first=first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
                            "print('EP1マウント参照修復からの再開:', OUT, '固定L50・自動採用なし', flush=True)")
        first+='\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nJOB_SPEC = '+repr(job_spec)
        first+='\nEXEC_ID = '+repr(execution['execution_id'])+'\nEP_EXEC = '+repr(execution)+'\n'
        first+="for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first+="state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'ep1_execution.json',EP_EXEC)\n"
        nb=copy.deepcopy(base);nb['cells']=[dict(cell_type='markdown',metadata={},source=f'EP1 resume job{number:02d} / phase{phase} / CPU offline / inherited14 / no adoption')]
        for code in (first,cells[1],cells[2],(HERE/'run_batch.py').read_text()):
            ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path=ROOT/f'kaggle_nb/notebooks/cpu_ep1_mount_job{number:02d}.ipynb';save(path,nb)
        requires=[] if number==1 else [1] if number<=3 else [1,number-2]
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=0 if number==1 else (number-2)%2,requires=requires,
            slug=f'defence-ai{171+number}',version=1,timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),
            notebook_sha256=sha(path),run_prefix=f'cpu_ep1_mount_j{number:02d}_',kernel_inputs=[x.replace('/defence-ai102','/defence-ai126') for x in old_job['kernel_inputs']]))
    campaign=dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    campaign['campaign_id']=digest(campaign);save(HERE/'campaign.json',campaign)
    assert plan()==campaign
    print('継承14 + 不足2 → 元160、21 Notebook、172..192、最大2系統')


if __name__=='__main__':build()
