"""Freeze EP1 read-only8 -> behavior8 -> fresh160, with source-verified gates."""
import ast
import copy
from campaign_common import *


def build():
    protocol = read(PROPOSAL/'validation_plan.json');spec = read(RESUME/'manifest.json')
    assert [s['planned_matches'] for s in protocol['stages']] == [8,8,160]
    assert read(PROPOSAL/'verification.json')['status'] == 'passed'
    names = ['selection_probe.py','ep1_runtime.py','nn_tree.py','nn_capture.py','ep1_validate.py','ep1_verify.py','logits_check.py','reference_checks.py']
    extra = {n:(HERE/n).read_text() for n in names}
    anchors = {}
    old = read(ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry/campaign.json')
    for i,c in enumerate(protocol['stages'][0]['conditions']):
        path = ROOT/c['source_match']
        report = read(path.parents[4]/'recovery_report.json')
        row = next(r for r in report['matches'] if r['directory'].split('/')[-1] == path.name)
        assert row['variant'] == 'A' and report['status'] == 'job_complete_raw_verified'
        for n,h in row['files_sha256'].items():assert sha(path/n) == h,n
        run,match = c['source_match'].split('/files/')[1].split('/',1)
        anchors[str(i)] = dict(path=c['source_match'],source_run=run,source_match=match,
            files_sha256=row['files_sha256'],kernel=report['kernel'],version=report['version'])
    sources = [PROPOSAL/n for n in ('design.json','validation_plan.json','verification.json','diagnostic_cases.json','changed_inputs.json')]
    sources.extend([RESUME/'manifest.json',ROOT/'experiments/2026-10-06_ep1-recovery/verification.json',ROOT/'experiments/2026-10-06_ep1-recovery/rng_analysis.json',ROOT/'experiments/2026-10-06_ep1-recovery/reference_analysis.json',HERE/'checker_regression.json'])
    deps = [RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    execution = dict(experiment='EP1_escort_target_ranking',preimplementation_commit='722f42b',
        validation_plan_sha256=sha(PROPOSAL/'validation_plan.json'),maximum_parallel_jobs=2,auto_adopt=False,
        docker_image=old['docker_image'],performance_seeds=protocol['stages'][2]['seeds'],
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in sources},
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in deps},
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        runner_sha256=sha(HERE/'run_batch.py'),fixed_weight_sha256=spec['fixed_weight_sha256'],anchors=anchors,
        match_timeout_seconds=1800,Notebook_seconds=21600,action_seconds=3.0,memory_gib=7.5,
        previous_campaign_id=read(ROOT/'experiments/2026-10-06_ep1-execution/campaign.json')['campaign_id'],
        retain_failed_124=True,reuse_failed_reference_as_same_CPU_pair=False,
        primary='H4 paired seed Red/Blue difference, positive >=2SE, SE>0 and no deterioration; confirmation only')
    execution['execution_id'] = digest(execution);save(HERE/'execution.json',execution)
    schedules = []
    for phase in (1,2):
        conditions = protocol['stages'][phase-1]['conditions']
        for group in ([0],[1],[2,3]):
            cards = []
            for i in group:
                c = conditions[i]
                for mode in protocol['stages'][phase-1]['variants']:
                    cards.append(dict(phase=phase,condition=i,condition_spec=c,
                        seed=c['seed'],color=c['color'],opponent=c['opponent'],variant=mode))
            schedules.append((phase,cards))
    schedule = protocol['stages'][2]['cards']
    for start in range(0,160,8):schedules.append((3,[dict(c,phase=3) for c in schedule[start:start+8]]))
    base = read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb');cells = codes(base);jobs = []
    for number,(phase,cards) in enumerate(schedules,1):
        job_spec = dict(job=number,phase=phase,planned_matches=len(cards),schedule=cards)
        first = cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first = first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_ep1_retry_j{JOB:02d}_'")
        first = first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first = first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
                              "print('EP1護衛距離標的順位:', OUT, '固定L50・段階検査・自動採用なし', flush=True)")
        first += '\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nJOB_SPEC = '+repr(job_spec)
        first += '\nEXEC_ID = '+repr(execution['execution_id'])+'\nEP_EXEC = '+repr(execution)+'\n'
        first += "for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first += "state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'ep1_execution.json',EP_EXEC)\n"
        nb = copy.deepcopy(base);nb['cells'] = [dict(cell_type='markdown',metadata={},source=f'EP1 job{number:02d} / phase{phase} / CPU offline / 全NN原票 / 固定条件 / 自動採用なし')]
        for code in (first,cells[1],cells[2],(HERE/'run_batch.py').read_text()):
            ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path = ROOT/f'kaggle_nb/notebooks/cpu_ep1_retry_job{number:02d}.ipynb';save(path,nb)
        requires = ([] if number == 1 else [1] if number <= 3 else [1,2,3] if number == 4
                    else [1,2,3,4] if number <= 6 else list(range(1,7)) if number <= 8 else [*range(1,7),number-2])
        lane = 0 if number in (1,2,4,5) else 1 if number in (3,6) else (number-7)%2
        inputs = ['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
        if phase < 3:inputs.extend(sorted({anchors[str(c['condition'])]['kernel'] for c in cards}))
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=lane,requires=requires,slug=f'defence-ai{124+number}',version=1,
            timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),
            run_prefix=f'cpu_ep1_retry_j{number:02d}_',kernel_inputs=inputs))
    campaign = dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    campaign['campaign_id'] = digest(campaign);save(HERE/'campaign.json',campaign)
    assert plan() == campaign
    print('EP1固定: 読取り8→動作8→新規160、26 Notebook、各段階の最初1対単独、最大2系統')


if __name__ == '__main__':build()
