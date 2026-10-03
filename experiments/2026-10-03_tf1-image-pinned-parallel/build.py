"""Freeze API-only execution revision; retain all performance notebook code bytes."""
import copy
import ast
from transport import *
from common import notebook,validate_execution,digest

SMOKE_FINISH="""from weight_inputs import activate
assert state['status']=='ready_to_evaluate' and not state['matches']
agent=REPO/'SubmissionAgent'
(agent/'__init__.py').write_text(COMP_SPEC['agent_text']['original'])
expected=activate('L50',WEIGHTS,agent,COMP_SPEC,SPEC)
(agent/'__init__.py').write_text(COMP_SPEC['agent_text']['eager_dependency'])
expected['__init__.py']=COMP_SPEC['agent_sha256']['eager_dependency']
for n,h in expected.items():assert sha(agent/n)==h,n
for n,h in SPEC['base_files'].items():assert sha(PAYLOAD/n)==h,n
for n,h in COMP_SPEC['helper_sha256'].items():assert sha(HELPERS/n)==h,n
save(OUT/'agent_manifest.json',expected)
state.update(status='image_environment_smoke_complete',planned_matches=0,
    performance_samples_added=0,auto_adopt=False,elapsed_seconds=time.monotonic()-STARTED)
save(OUT/'summary.json',state)
print('旧イメージ環境復元/CPU/固定L50検査完了。対戦0、性能追加0。',flush=True)
"""

def build():
    original=read(RESUME/'manifest.json');validate_execution(original)
    nb=read(notebook(1));cells=codes(nb)
    first=cells[0].replace("OUT = Path('/kaggle/working')/(f'cpu_tf1_resume_b{BATCH:02d}_'",
        "OUT = Path('/kaggle/working')/('cpu_tf1_image_smoke_'")
    first=first.replace('planned_matches=8, batch=BATCH','planned_matches=0, batch=BATCH')
    first=first.replace('DEADLINE = STARTED+6*3600','DEADLINE = STARTED+3600')
    first=first.replace('8試合・固定L50・学習なし','環境復元のみ・対戦0')
    assert "COMP_SPEC = "+repr(original) in first
    generated=[first,cells[1],cells[2],SMOKE_FINISH]
    built=copy.deepcopy(nb);built['cells']=[dict(cell_type='markdown',metadata={},source='旧イメージ固定の環境復元検査。対戦0・CPU/offline。')]
    for s in generated:
        ast.parse(s);built['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True)))
    smoke_path=ROOT/'kaggle_nb/notebooks/cpu_tf1_image_smoke.ipynb';save(smoke_path,built)
    smoke=dict(name='smoke',slug='defence-ai19',version=1,batch=0,planned_matches=0,timeout_seconds=3600,
        notebook=str(smoke_path.relative_to(ROOT)),notebook_sha256=sha(smoke_path),run_prefix='cpu_tf1_image_smoke_')
    save(HERE/'smoke_spec.json',smoke)
    jobs=[]
    for batch in range(1,20):
        p=notebook(batch);jobs.append(dict(name=f'batch{batch:02d}',batch=batch,lane=(batch-1)%2,
            slug='defence-ai18' if batch==1 else f'defence-ai{18+batch}',version=2 if batch==1 else 1,
            planned_matches=original['batches'][batch-1]['planned_matches'],timeout_seconds=21600,
            notebook=str(p.relative_to(ROOT)),notebook_sha256=sha(p),run_prefix=f'cpu_tf1_resume_b{batch:02d}_',
            original_indices=[c['original_index'] for c in original['batches'][batch-1]['schedule']]))
    campaign=dict(schema=1,source_execution_plan_id=original['plan_id'],source_spec_sha256=sha(RESUME/'manifest.json'),
        statistical_design_unchanged=True,helper_sha256=original['helper_sha256'],fixed_weight_sha256=original['fixed_weight_sha256'],
        docker_image=image(),docker_image_pinning_type='original',maximum_parallel_jobs=2,
        previous_success_required='same_lane_previous_batch_raw_reverified',stop_new_starts_on_any_failure=True,
        performance_planned_matches=160,legacy_matches=12,new_matches=148,smoke=smoke,jobs=jobs,auto_adopt=False)
    campaign['campaign_id']=digest(campaign);save(HERE/'campaign.json',campaign)
    return campaign

if __name__=='__main__':print('固定計画:',build()['campaign_id'])
