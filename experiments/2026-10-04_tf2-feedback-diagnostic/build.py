"""Build all gated capture/replay Notebooks before a single remote POST."""
import ast
import copy
from campaign_common import *


def build():
    post = ROOT/'experiments/2026-10-04_tf2-postmortem'
    design, analysis = read(post/'next_plan.json'), read(post/'analysis.json')
    assert sha(post/'analysis.json') == design['basis_analysis_sha256']
    assert sha(post/'feedback.json') == design['basis_feedback_sha256']
    spec = read(RESUME/'manifest.json')
    previous = read(PREVIOUS/'campaign.json')
    reports = [read(PREVIOUS/f'job{i:02d}/recovery_report.json') for i in range(7,27)]
    proof = read(PREVIOUS/'final_recovery_verification.json')
    assert proof['status'] == 'all184_outputs_recovered_independently_raw_verified'
    lookup = {}
    for report in reports:
        assert sha(PREVIOUS/f"job{report['job']:02d}/recovery_report.json") == proof['reports_sha256'][str(report['job'])]
        for row in report['matches']:
            if row['variant'] == 'TF2':
                lookup[(row['seed'],row['color'],row['opponent'])] = (report,row)
    cases, anchors = [], {}
    for index, case in enumerate(design['cases']):
        case = copy.deepcopy(case)
        case['case'] = index
        events = [e for e in analysis['events'] if e['pair_id'] == case['pair_id'] and e['time_s'] == case['first_change_s']]
        case['capture_assets'] = sorted({e['asset'] for e in events}) if events else [f"{case['color']}/{case['color']}F{i}" for i in range(1,5)]
        cases.append(case)
        report,row = lookup[(case['seed'],case['color'],case['opponent'])]
        path = PREVIOUS/f"job{report['job']:02d}/recovered/files"/report['run_id']/row['directory']
        assert row['fallback']['first_change_time'] == case['first_change_s']
        for n,h in row['files_sha256'].items(): assert sha(path/n) == h, (index,n)
        anchors[str(index)] = dict(path=str(path.relative_to(ROOT)), files_sha256=row['files_sha256'])
    helper_names = ['shared_core.py','shared_runtime.py','shared_validate.py','shared_verify.py',
        'snapshot_core.py','capture_runtime.py','capture_validate.py','capture_verify.py','replay_snapshots.py']
    extra = {n:(HERE/n).read_text() for n in helper_names}
    for n,h in previous['extra_helper_sha256'].items(): assert sha(HERE/n) == h, n
    extra_sha = {n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()}
    for n,h in spec['helper_sha256'].items(): assert sha(FROZEN/'helpers'/n) == h, n
    groups = [cases[:1],cases[1:3],cases[3:]]
    schedules = []
    for group in groups:
        cards = []
        for case in group:
            for enabled in (False,True):
                cards.append(dict(phase=1,case=case['case'],seed=case['seed'],color=case['color'],
                    opponent=case['opponent'],variant='TF2',capture_enabled=enabled,capture_case=case))
        schedules.append(cards)
    dependencies = [RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    execution = dict(schema=1,preimplementation_commit='dbaf901',source_design_sha256=sha(post/'next_plan.json'),
        source_analysis_sha256=sha(post/'analysis.json'),source_spec_sha256=sha(RESUME/'manifest.json'),
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in dependencies},
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256=extra_sha,runner_sha256=sha(HERE/'run_batch.py'),
        replay_runner_sha256=sha(HERE/'run_replay.py'),fixed_weight_sha256=spec['fixed_weight_sha256'],
        maximum_parallel_jobs=2,docker_image=design['docker_image'],cases=cases,anchors=anchors,
        diagnostic_matches=12,performance_matches=0,match_seconds=1800,notebook_seconds=21600,
        action_seconds=3.,rss_gib=7.5,auto_adopt=False,
        stage2='only after independent local raw verification of all12; no replay during simulation',
        schedule=[dict(job=i+1,phase=1,schedule=cards) for i,cards in enumerate(schedules)])
    execution['execution_id'] = digest(execution)
    save(HERE/'execution.json',execution)
    original_nb = read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb')
    original_cells = codes(original_nb)
    jobs = []
    for number in range(1,5):
        phase = 1 if number < 4 else 2
        cards = schedules[number-1] if number < 4 else []
        job_spec = dict(job=number,phase=phase,planned_matches=len(cards),schedule=cards)
        first = original_cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first = first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_feedback_j{JOB:02d}_'")
        first = first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first = first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
            "print('TF2射撃入力診断:', OUT, '固定L50・性能標本追加0', flush=True)")
        first += '\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(extra_sha)+'\nJOB_SPEC = '+repr(job_spec)+'\nEXEC_ID = '+repr(execution['execution_id'])+'\nFEEDBACK_EXEC = '+repr(execution)+'\n'
        first += "for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first += "state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'feedback_execution.json',FEEDBACK_EXEC)\n"
        generated = [first,original_cells[1],original_cells[2],(HERE/('run_batch.py' if phase==1 else 'run_replay.py')).read_text()]
        nb = copy.deepcopy(original_nb)
        nb['cells'] = [dict(cell_type='markdown',metadata={},source=f'TF2射撃履歴診断 {number} / 性能標本追加0 / CPU・offline')]
        for code in generated:
            ast.parse(code)
            nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path = ROOT/f'kaggle_nb/notebooks/cpu_feedback_job{number:02d}.ipynb'
        save(path,nb)
        inputs = ['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
        if phase == 2: inputs.extend(f'masahirotatsuta/defence-ai{i}' for i in range(64,67))
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=1 if number==3 else 0,
            requires=[] if number==1 else [1] if phase==1 else [1,2,3],slug=f'defence-ai{63+number}',
            version=1,timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),
            run_prefix=f'cpu_feedback_j{number:02d}_',kernel_inputs=inputs))
    campaign = {k:v for k,v in execution.items() if k not in ('schedule','execution_id')}
    campaign.update(execution_id=execution['execution_id'],execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    campaign['campaign_id'] = digest(campaign)
    save(HERE/'campaign.json',campaign)
    assert plan() == campaign
    print('12 diagnostic fights -> isolated replay; snapshot count',sum(len(c['capture_assets']) for c in cases))


if __name__ == '__main__': build()
