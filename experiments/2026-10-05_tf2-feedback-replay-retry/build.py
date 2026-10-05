"""Build two new CPU/offline replay notebooks without touching historical jobs."""
import ast
import copy
from campaign_common import *


def build():
    proof = read(RECOVERY/'verification.json')
    assert proof['status'] == 'all12_diagnostics_and_failed_replay_recovered_independently_raw_verified'
    assert proof['diagnostic_matches_verified'] == 12 and proof['snapshots_saved_sha_verified'] == 9
    original = read(ORIGINAL/'campaign.json')
    spec = read(RESUME/'manifest.json')
    extra = {n:(HERE/n).read_text() for n in ('snapshot_core.py','logits_check.py','replay_snapshots.py')}
    assert sha(HERE/'snapshot_core.py') == sha(ORIGINAL/'snapshot_core.py')
    dependencies = [RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    sources = [RECOVERY/'verification.json',ORIGINAL/'campaign.json',ORIGINAL/'execution.json',
               ORIGINAL/'job04/failure_report.json',RESUME/'manifest.json']
    for job in range(1,4):
        sources.extend([ORIGINAL/f'job{job:02d}/recovery_report.json',ORIGINAL/f'job{job:02d}/recovered/inventory.json'])
    for s in proof['snapshots']:
        sources.append((ROOT/s['source_file']).parent/'feedback_capture_manifest.json')
    execution = dict(schema=1,preimplementation_commit='d87517f',original_execution_id=original['execution_id'],
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in sources},
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in dependencies},
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        replay_runner_sha256=sha(HERE/'run_replay.py'),fixed_weight_sha256=spec['fixed_weight_sha256'],
        maximum_parallel_jobs=1,docker_image=original['docker_image'],snapshots=proof['snapshots'],
        diagnostic_matches=0,performance_matches=0,notebook_seconds=21600,action_seconds=3.,rss_gib=7.5,auto_adopt=False,
        prerequisite='original12 independently reverified; first1 fully reproduced before remaining8')
    execution['execution_id'] = digest(execution)
    save(HERE/'execution.json',execution)
    base = read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb')
    cells = codes(base)
    jobs = []
    for number,indices in ((1,[0]),(2,list(range(1,9)))):
        job_spec = dict(job=number,phase=2,planned_matches=0,schedule=[],snapshot_indices=indices)
        first = cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first = first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","f'cpu_feedback_retry_j{JOB:02d}_'")
        first = first.replace('planned_matches=8, batch=BATCH','planned_matches=0, batch=BATCH, job=JOB, phase=2')
        first = first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
                              "print('TF2再推論修正:', OUT, '固定L50・対戦追加0', flush=True)")
        first += '\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nJOB_SPEC = '+repr(job_spec)
        first += '\nEXEC_ID = '+repr(execution['execution_id'])+'\nRETRY_EXEC = '+repr(execution)+'\n'
        first += "for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first += "state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'retry_execution.json',RETRY_EXEC)\n"
        nb = copy.deepcopy(base)
        nb['cells'] = [dict(cell_type='markdown',metadata={},source=f'TF2保存状態の再推論修正 {number} / 対戦追加0 / CPU・offline')]
        for code in [first,cells[1],cells[2],(HERE/'run_replay.py').read_text()]:
            ast.parse(code)
            nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path = ROOT/f'kaggle_nb/notebooks/cpu_feedback_retry_job{number:02d}.ipynb'
        save(path,nb)
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=0,requires=[] if number==1 else [1],
            slug=f'defence-ai{67+number}',version=1,timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),
            notebook_sha256=sha(path),run_prefix=f'cpu_feedback_retry_j{number:02d}_',
            kernel_inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11',
                           'masahirotatsuta/defence-ai64','masahirotatsuta/defence-ai65','masahirotatsuta/defence-ai66']))
    p = {k:v for k,v in execution.items() if k != 'execution_id'}
    p.update(execution_id=execution['execution_id'],execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    p['campaign_id'] = digest(p)
    save(HERE/'campaign.json',p)
    assert plan() == p
    print('first1 -> independent check -> remaining8; performance samples0')


if __name__ == '__main__': build()
