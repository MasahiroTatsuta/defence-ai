"""Freeze readonly12 -> behavior12 -> fresh160, 32 new private CPU jobs."""
import ast
import copy
from campaign_common import *


def build():
    protocol=read(PROPOSAL/'validation_plan.json');spec=read(RESUME/'manifest.json')
    assert [s['matches'] for s in protocol['stages']]==[12,12,160]
    assert read(PROPOSAL/'verification.json')['status']=='passed'
    cases=read(PROPOSAL/'diagnostic_cases.json')
    assert len(cases)==8 and protocol['missing_diagnostic_categories']==['escort_dead_control']
    names=['selection_probe.py','ep2_runtime.py','nn_tree.py','nn_capture.py','ep2_validate.py','ep2_verify.py','logits_check.py','reference_checks.py','check_worker.py','check_host.py']
    extra={n:(HERE/n).read_text() for n in names};anchors={};conditions={}
    sources=[PROPOSAL/n for n in ('design.json','validation_plan.json','verification.json','diagnostic_cases.json','changed_inputs.json','verify.py')]
    sources += [RESUME/'manifest.json',ROOT/'experiments/2026-10-07_ep1-final-recovery/verification.json',
        ROOT/'experiments/2026-10-06_ep1-retry/checker_regression.json']
    for c in protocol['conditions']:
        i=c['condition'];path=ROOT/c['anchor'];report_path=path.parents[4]/'recovery_report.json';report=read(report_path)
        row=next(r for r in report['matches'] if r['directory'].split('/')[-1]==path.name)
        assert row['variant']=='A' and report['status']=='job_complete_raw_verified'
        for n,h in row['files_sha256'].items():assert sha(path/n)==h,n
        run,match=c['anchor'].split('/files/')[1].split('/',1)
        anchors[str(i)]=dict(path=c['anchor'],source_run=run,source_match=match,files_sha256=row['files_sha256'],kernel=report['kernel'],version=report['version'])
        checks=[{k:point[k] for k in ('category','time_s','asset','input_sha256')} for point in cases if point['source_match']==c['anchor']]
        assert set(p['category'] for p in checks)==set(c['categories'])
        conditions[i]=dict(c,checks=checks);sources.append(report_path)
    sources += [TEMPLATE/n for n in ('remote.py','controller.py','ep1_verify.py','nn_tree.py','nn_capture.py','logits_check.py','reference_checks.py')]
    deps=[RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    execution=dict(experiment='EP2_escort_closing_target_ranking',preimplementation_commit='3b654af',
        validation_plan_sha256=sha(PROPOSAL/'validation_plan.json'),maximum_parallel_jobs=2,auto_adopt=False,
        docker_image=protocol['docker_image'],performance_seeds=protocol['stages'][2]['seeds'],
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in sources},local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in deps},
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        runner_sha256=sha(HERE/'run_batch.py'),fixed_weight_sha256=spec['fixed_weight_sha256'],anchors=anchors,
        match_timeout_seconds=1800,Notebook_seconds=21600,action_seconds=3.0,memory_gib=7.5,
        unobserved_guard_categories=['escort_dead_control'],primary=protocol['primary'],
        inherited_diagnostic_matches=4,inheritance_sha256=sha(HERE/'inheritance.json'),baseline='ordinary A/L50; EP2 only, no additional fallback',
        previous_campaign_id=read(ROOT/'experiments/2026-10-07_ep2-execution/campaign.json')['campaign_id'],old_failures_preserved=True)
    execution['execution_id']=digest(execution);save(HERE/'execution.json',execution)
    schedules=[]
    for phase in (1,2,3):
        cards=[dict(c,phase=phase) for c in protocol['stages'][phase-1]['schedule']]
        size=2 if phase<3 else 8
        for start in range(0,len(cards),size):
            batch=cards[start:start+size]
            if phase<3:batch=[dict(c,condition_spec=conditions[c['condition']]) for c in batch]
            schedules.append((phase,batch))
    schedules=schedules[2:]
    assert len(schedules)==30
    base=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb');cells=codes(base);jobs=[]
    for number,(phase,cards) in enumerate(schedules,1):
        job_spec=dict(job=number,phase=phase,planned_matches=len(cards),schedule=cards)
        first=cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first=first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_ep2_retry_j{JOB:02d}_'")
        first=first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first=first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)","print('EP2護衛接近標的順位:', OUT, '固定L50・段階検査・自動採用なし', flush=True)")
        first+='\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nJOB_SPEC = '+repr(job_spec)
        first+='\nEXEC_ID = '+repr(execution['execution_id'])+'\nEP_EXEC = '+repr(execution)+'\n'
        first+="for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first+="state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'ep2_execution.json',EP_EXEC)\n"
        nb=copy.deepcopy(base);nb['cells']=[dict(cell_type='markdown',metadata={},source=f'EP2 job{number:02d} / phase{phase} / CPU offline / 全NN原票 / 自動採用なし')]
        for code in (first,cells[1],cells[2],(HERE/'run_batch.py').read_text()):
            ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path=ROOT/f'kaggle_nb/notebooks/cpu_ep2_retry_job{number:02d}.ipynb';save(path,nb)
        requires,lane=dependencies(number);inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
        if phase<3:inputs+=sorted({anchors[str(c['condition'])]['kernel'] for c in cards})
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=lane,requires=requires,slug=f'defence-ai{195+number}',version=1,
            timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),run_prefix=f'cpu_ep2_retry_j{number:02d}_',kernel_inputs=inputs))
    campaign=dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    campaign['campaign_id']=digest(campaign);save(HERE/'campaign.json',campaign);assert plan()==campaign
    print('EP2固定: 読取り12→動作12→新規160、30 Notebook、196..225 (正式4戦を継承、新規180戦)、段階最初1対単独・最大2系統')


if __name__=='__main__':build()
