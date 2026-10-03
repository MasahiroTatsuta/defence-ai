"""Create the full dormant campaign before launching any remote process."""
import ast
import copy
from campaign_common import *


def build():
    design=read(ROOT/'experiments/2026-10-04_tf1-postmortem/next_plan.json')
    spec=read(RESUME/'manifest.json')
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb')
    cells=codes(nb)
    extra={n:(HERE/n).read_text() for n in ('shared_core.py','shared_runtime.py','shared_validate.py','shared_verify.py')}
    extra_sha={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()}
    helpers={n:(FROZEN/'helpers'/n).read_text() for n in spec['helper_sha256']}
    assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()}==spec['helper_sha256']
    case_schedules=[]
    for phase,modes in ((1,('TF1','TF1S')),(2,('A','TF2'))):
        schedule=[]
        for i,case in enumerate(design[f'phase{phase}']['cases']):
            for mode in modes:
                schedule.append(dict(phase=phase,case=i,seed=case['seed'],color=case['color'],
                    opponent=case['opponent'],variant=mode))
        case_schedules.extend([(phase,schedule[:2]),(phase,schedule[2:8]),(phase,schedule[8:])])
    evaluation=[]
    for i,seed in enumerate(design['phase3']['seeds']):
        for oi,opponent in enumerate(('H4','BenchMark')):
            for ci,color in enumerate(('Red','Blue')):
                modes=('A','TF2') if (i+oi+ci)%2==0 else ('TF2','A')
                for mode in modes:
                    evaluation.append(dict(phase=3,seed=seed,color=color,opponent=opponent,variant=mode))
    case_schedules.extend((3,evaluation[i:i+8]) for i in range(0,160,8))
    original=read(ROOT/'experiments/2026-10-04_tf1-postmortem/analysis.json')
    # Freeze local saved replay anchors, without changing Kaggle Input versions.
    all_rows=read(PREVIOUS/'final_aggregate.json')
    reports=[read(PREVIOUS/f'batch{i:02d}/recovery_report.json') for i in range(1,20)]
    legacy=read(RESUME/'legacy_import.json')
    lookup={r['original_index']:(ROOT/'experiments/2026-10-02_tf1-fresh/part1_recovered/files'/legacy['matches'][0]['provenance']['run_id']/r['directory'],r) for r in legacy['matches']}
    for report in reports:
        job=report['batch']
        for r in report['matches']:
            lookup[r['original_index']]=(PREVIOUS/f'batch{job:02d}/recovered/files'/report['run_id']/r['directory'],r)
    anchors={}
    for i,case in enumerate(design['phase1']['cases']):
        anchors[str(i)]={}
        for v,k in (('A','a_original_index'),('TF1','tf1_original_index')):
            path,row=lookup[case[k]]
            assert all(row[n]==case[n] for n in ('seed','color','opponent')) and row['variant']==v
            for name,h in row['files_sha256'].items():assert sha(path/name)==h,(i,name)
            anchors[str(i)][v]=dict(path=str(path.relative_to(ROOT)),files_sha256=row['files_sha256'])
    dependencies=[RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    old=ROOT/'experiments/2026-10-04_tf2-unattended'
    execution=dict(schema=2,preimplementation_commit='3b31090',source_design_sha256=sha(ROOT/'experiments/2026-10-04_tf1-postmortem/next_plan.json'),
        diagnostic_reuse=dict(failure_capture_sha256=sha(HERE/'failure_capture.json'),
            old_campaign_sha256=sha(old/'campaign.json'),old_execution_sha256=sha(old/'execution.json'),
            source_path=str(old.relative_to(ROOT)),reused_matches=2,historical_notebook_status='error',historical_errors=1,
            scope='completed read-only diagnostics only; original failed files and locks unchanged; performance samples0'),
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in dependencies},
        source_spec_sha256=sha(RESUME/'manifest.json'),source_analysis_sha256=sha(ROOT/'experiments/2026-10-04_tf1-postmortem/analysis.json'),
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256=extra_sha,
        runner_sha256=sha(HERE/'run_batch.py'),fixed_weight_sha256=spec['fixed_weight_sha256'],
        maximum_parallel_jobs=2,docker_image=design['execution_constraints']['docker_image'],anchors=anchors,
        diagnostic_matches=24,performance_matches=160,total_matches=184,match_seconds=1800,notebook_seconds=21600,
        action_seconds=3.,rss_gib=7.5,auto_adopt=False,
        unattended_revision='Fix cross-process raw-ID checker after failure capture; independently reverify two completed diagnostic matches, then run remaining182 with same gates. Historical failed source unchanged. No automatic source edits or Git changes.',
        timestamp_gate='received live missile motion.time TT age between 0 and 1s; no inference of unexposed datalink send time',
        schedule=[dict(job=i+1,phase=phase,schedule=cards) for i,(phase,cards) in enumerate(case_schedules)])
    execution['execution_id']=digest(execution);save(HERE/'execution.json',execution)
    jobs=[]
    for job,(phase,cards) in enumerate(case_schedules,1):
        job_spec=dict(job=job,phase=phase,planned_matches=len(cards),schedule=cards)
        first=cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {job}')
        first=first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_tf2_j{JOB:02d}_'")
        first=first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first=first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",f"print('TF2 段階{phase} / 第{job}回:', OUT, '{len(cards)}試合・固定L50・学習なし', flush=True)")
        first+='\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(extra_sha)+'\nJOB_SPEC = '+repr(job_spec)+'\nEXEC_ID = '+repr(execution['execution_id'])+'\n'
        first+="for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first+="state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'tf2_execution.json',"+repr(execution)+")\n"
        generated=[first,cells[1],cells[2],(HERE/'run_batch.py').read_text()]
        built=copy.deepcopy(nb);built['cells']=[dict(cell_type='markdown',metadata={},source=f'TF2 段階{phase} / 第{job}回 / {len(cards)}試合。CPU・offline、段階通過は原票回収検査後。')]
        for code in generated:
            ast.parse(code);built['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path=ROOT/f'kaggle_nb/notebooks/cpu_tf2_recovery_job{job:02d}.ipynb';save(path,built)
        requires=([1] if job in (2,3) else [1,2,3] if job==4 else [1,2,3,4] if job in (5,6)
            else list(range(1,7)) if job>=7 else [])
        lane=0 if job in (1,2,4,5) else 1 if job in (3,6) else (job-7)%2
        jobs.append(dict(job_spec,name=f'job{job:02d}',lane=lane,requires=requires,
            slug=f'defence-ai{37+job}',version=1,timeout_seconds=21600,
            notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),run_prefix=f'cpu_tf2_j{job:02d}_'))
        if job==1:jobs[-1]['reuse_completed_diagnostics']=True
    campaign={k:v for k,v in execution.items() if k not in ('schedule','execution_id')}
    campaign.update(execution_id=execution['execution_id'],execution_sha256=sha(HERE/'execution.json'),jobs=jobs,
        phase_transition='every prerequisite raw-reverified; first pair before remaining diagnostics; all24diagnostics before160performance',
        main_statistic='20 seed means of red/blue paired H4 TF2-A; >=2SE/SE>0 and no adverse >=2SE for independent retest only')
    campaign['campaign_id']=digest(campaign);save(HERE/'campaign.json',campaign)
    assert plan()==campaign
    print('26 jobs / 24 diagnostic + 160 performance; dormant TF2; campaign',campaign['campaign_id'])


if __name__=='__main__':build()
