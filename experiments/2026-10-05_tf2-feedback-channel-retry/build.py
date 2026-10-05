"""Freeze all23 notebooks: first pair -> remaining10 -> fresh160, no automatic adoption."""
import ast
import copy
from campaign_common import *


def build():
    design = read(HERE/'design.json')
    retry = ROOT/'experiments/2026-10-05_tf2-feedback-replay-retry'
    old = ROOT/'experiments/2026-10-04_tf2-feedback-diagnostic'
    proof = read(retry/'final_recovery_verification.json')
    assert proof['replay_snapshots_verified'] == 9 and proof['invalid_logits'] == proof['invalid_hidden'] == 0
    spec = read(RESUME/'manifest.json')
    names = ['shared_core.py','shared_runtime.py','shared_validate.py','shared_verify.py',
             'snapshot_core.py','capture_runtime.py','capture_verify.py','logits_check.py',
             'channel_core.py','channel_runtime.py','channel_capture.py','channel_validate.py','channel_verify.py']
    extra = {n:(HERE/n).read_text() for n in names}
    for n in names[:6]: assert sha(HERE/n) == sha(old/n)
    assert (HERE/'capture_verify.py').read_text() == (old/'capture_verify.py').read_text().replace("len(times) == row['trace']['steps']","len(times) == checked['trace']['steps']")
    assert sha(HERE/'logits_check.py') == sha(retry/'logits_check.py')
    anchors = copy.deepcopy(design['anchors'])
    for anchor in anchors.values():
        source = ROOT/anchor['path']
        for n,h in anchor['files_sha256'].items(): assert sha(source/n) == h,n
        source_run,source_match = anchor['path'].split('/files/')[1].split('/',1)
        anchor.update(source_run=source_run,source_match=source_match)
    expected = {str(i):[] for i in range(6)}
    diagnosis = ROOT/'experiments/2026-10-05_tf2f-hidden-diagnostic-retry/job01/recovery_report.json'
    diagnostic = read(diagnosis)
    assert diagnostic['status'] == 'job_complete_raw_verified' and diagnostic['exact_checks']['old']['hidden_matches_saved']
    assert all(r['monitor_equal'] and r['repeat_equal'] for r in diagnostic['exact_checks'].values())
    assert not design['reuse_old70_completed_baseline']
    source_pins = [retry/'final_recovery_verification.json',old/'execution.json',RESUME/'manifest.json',diagnosis,HERE/'checker_regression.json',ROOT/'experiments/2026-10-05_tf2f-recovery/verification.json']
    for row in proof['rows']:
        path = ROOT/row['source_result'];result = read(path);source_pins.append(path)
        minimal = {label:{k:result[label][k] for k in ('action','observation_sha256','hidden_after_sha256','rng_after_sha256')}
                   for label in ('original','intervention')}
        minimal['asset'] = result['asset']
        expected[str(row['case'])].append(minimal)
    dependencies = [RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    execution = dict(design,source_design_sha256=sha(HERE/'design.json'),
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in source_pins},
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in dependencies},
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        runner_sha256=sha(HERE/'run_batch.py'),fixed_weight_sha256=spec['fixed_weight_sha256'],
        anchors=anchors,expected_first=expected)
    execution['execution_id'] = digest(execution)
    save(HERE/'execution.json',execution)
    groups = [design['cases'][:1],design['cases'][1:3],design['cases'][3:]]
    schedules = []
    for cases in groups:
        cards=[]
        for case in cases:
            for mode in ('TF2S','TF2F'):
                cards.append(dict(phase=1,case=case['case'],seed=case['seed'],color=case['color'],opponent=case['opponent'],
                                  variant=mode,capture_case=case,capture_enabled=True))
        schedules.append(cards)
    for i,seed in enumerate(design['performance_seeds']):
        cards=[]
        for color in ('Blue','Red'):
            for opponent in ('H4','BenchMark'):
                for mode in (('A','TF2F') if i%2==0 else ('TF2F','A')):
                    cards.append(dict(phase=2,seed=seed,color=color,opponent=opponent,variant=mode,capture_enabled=False,
                        capture_case=dict(capture_time_s=0.,capture_assets=[],first_change_s=None)))
        schedules.append(cards)
    base = read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb')
    cells = codes(base)
    jobs=[]
    for number,cards in enumerate(schedules,1):
        phase = 1 if number<=3 else 2
        job_spec=dict(job=number,phase=phase,planned_matches=len(cards),schedule=cards)
        first=cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first=first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_channel_retry_j{JOB:02d}_'")
        first=first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first=first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
                            "print('TF2F射撃履歴経路:', OUT, '固定L50・CPU・自動採用なし', flush=True)")
        first+='\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nJOB_SPEC = '+repr(job_spec)
        first+='\nEXEC_ID = '+repr(execution['execution_id'])+'\nCHANNEL_EXEC = '+repr(execution)+'\n'
        first+="for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first+="state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'channel_execution.json',CHANNEL_EXEC)\n"
        nb=copy.deepcopy(base);nb['cells']=[dict(cell_type='markdown',metadata={},source=f'TF2F射撃履歴経路 job{number:02d} / 固定L50 / CPU offline / 自動採用なし')]
        for code in [first,cells[1],cells[2],(HERE/'run_batch.py').read_text()]:
            ast.parse(code)
            nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path=ROOT/f'kaggle_nb/notebooks/cpu_channel_retry_job{number:02d}.ipynb';save(path,nb)
        requires=[] if number==1 else [1] if number<=3 else [1,2,3] if number<=5 else [1,2,3,number-2]
        lane=0 if number<=2 else 1 if number==3 else (number-4)%2
        inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
        if phase==1: inputs.extend(f'masahirotatsuta/defence-ai{i}' for i in (64,65,66))
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=lane,requires=requires,slug=f'defence-ai{94+number}',version=1,
            timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),run_prefix=f'cpu_channel_retry_j{number:02d}_',kernel_inputs=inputs))
    campaign=dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    campaign['campaign_id']=digest(campaign);save(HERE/'campaign.json',campaign)
    assert plan()==campaign
    print('Frozen23 notebooks: diagnostic12 then fresh160; max2; no automatic adoption')


if __name__ == '__main__': build()
