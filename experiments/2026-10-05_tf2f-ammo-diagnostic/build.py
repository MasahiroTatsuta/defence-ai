"""Freeze three preselected ammo conditions and all five staged notebooks."""
import ast
import copy
from campaign_common import *


def build():
    design=read(HERE/'design.json')
    spec=read(RESUME/'manifest.json')
    old=ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry'
    names=['shared_core.py','shared_runtime.py','shared_validate.py','shared_verify.py','snapshot_core.py',
        'capture_runtime.py','capture_verify.py','logits_check.py','channel_core.py','channel_runtime.py',
        'channel_capture.py','channel_validate.py','channel_verify.py','ammo_core.py','ammo_capture.py',
        'ammo_validate.py','ammo_verify.py','replay_one.py']
    extra={n:(HERE/n).read_text() for n in names}
    for n in names[:13]:
        if n=='capture_runtime.py':
            expected=(old/n).read_text().replace('action = policy_step(policy, observation, reward, done, info, name, observation_space, action_space)\n            started',
                'capture.before_infer()\n            action = policy_step(policy, observation, reward, done, info, name, observation_space, action_space)\n            started')
            expected=expected.replace('capture.pending.append(captured)','capture.after_infer(captured)\n            capture.pending.append(captured)')
            assert extra[n]==expected
        else: assert sha(HERE/n)==sha(old/n),n
    anchors={}
    for index,condition in enumerate(design['conditions']):
        anchors[str(index)]={}
        for mode,anchor in condition['anchors'].items():
            source=ROOT/anchor['path']
            for n,h in anchor['files_sha256'].items(): assert sha(source/n)==h,n
            run,match=anchor['path'].split('/files/')[1].split('/',1)
            anchors[str(index)][mode]=dict(anchor,source_run=run,source_match=match)
    pins=[ROOT/'experiments/2026-10-05_tf2f-postmortem'/n for n in
        ('next_plan.json','analysis.json','input_details.json','verification.json')]
    dependencies=[RESUME/'common.py',RESUME/'api.py',ROOT/'kaggle_nb/fetch_kernel.py',
        ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py']
    execution=dict(design,source_design_sha256=sha(HERE/'design.json'),
        source_pins={str(p.relative_to(ROOT)):sha(p) for p in pins},
        local_dependencies_sha256={str(p.relative_to(ROOT)):sha(p) for p in dependencies},
        core_helper_sha256=spec['helper_sha256'],
        extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        runner_sha256={n:sha(HERE/n) for n in ('run_capture.py','run_replay.py')},
        fixed_weight_sha256=spec['fixed_weight_sha256'],anchors=anchors)
    execution['execution_id']=digest(execution);save(HERE/'execution.json',execution)
    jobs=[];base=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb');cells=codes(base)
    definitions=[('capture',[0],[],0),('replay',[0],[1],0),('capture',[1],[1,2],0),
        ('capture',[2],[1,2],1),('replay',[1,2],[1,2,3,4],0)]
    for number,(kind,indices,requires,lane) in enumerate(definitions,1):
        cards=[]
        if kind=='capture':
            for index in indices:
                condition=design['conditions'][index]
                case=dict(case=index,capture_time_s=condition['capture_time_s'],capture_assets=[condition['asset']],
                    condition=condition['condition'],first_change_s=condition['capture_time_s']-3)
                for mode in ('A','TF2F'):
                    cards.append(dict(case=index,seed=condition['seed'],color=condition['color'],opponent=condition['opponent'],
                        variant=mode,capture_case=case,capture_enabled=True))
        phase=1 if kind=='capture' else 2
        job_spec=dict(job=number,phase=phase,kind=kind,condition_indices=indices,schedule=cards,
            planned_matches=len(cards),planned_inferences=4*len(indices) if kind=='replay' else 0)
        first=cells[0].replace('BATCH = 1',f'BATCH = 1\nJOB = {number}')
        first=first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'",f"f'cpu_ammo_j{{JOB:02d}}_'")
        first=first.replace('planned_matches=8, batch=BATCH',f'planned_matches={len(cards)}, batch=BATCH, job=JOB, phase={phase}')
        first=first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
            "print('残弾1値診断:', OUT, '固定L50・CPU・診断専用', flush=True)")
        first+='\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nJOB_SPEC = '+repr(job_spec)
        first+='\nEXEC_ID = '+repr(execution['execution_id'])+'\nAMMO_EXEC = '+repr(execution)+'\n'
        first+="for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
        first+="state['execution_id']=EXEC_ID\nsave(OUT/'summary.json',state)\nsave(OUT/'ammo_execution.json',AMMO_EXEC)\n"
        nb=copy.deepcopy(base);nb['cells']=[dict(cell_type='markdown',metadata={},source=f'残弾1値診断 job{number:02d} / 固定L50 / CPU offline / 3条件固定')]
        runner=(HERE/('run_capture.py' if kind=='capture' else 'run_replay.py')).read_text()
        for code in (first,cells[1],cells[2],runner):
            ast.parse(code)
            nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        path=ROOT/f'kaggle_nb/notebooks/cpu_ammo_job{number:02d}.ipynb';save(path,nb)
        inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
        inputs+=['masahirotatsuta/defence-ai114' if indices==[0] else 'masahirotatsuta/defence-ai98'] if kind=='capture' else \
            ['masahirotatsuta/defence-ai118'] if indices==[0] else ['masahirotatsuta/defence-ai120','masahirotatsuta/defence-ai121']
        jobs.append(dict(job_spec,name=f'job{number:02d}',lane=lane,requires=requires,slug=f'defence-ai{117+number}',version=1,
            timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),
            run_prefix=f'cpu_ammo_j{number:02d}_',kernel_inputs=inputs))
    campaign=dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=jobs)
    campaign['campaign_id']=digest(campaign);save(HERE/'campaign.json',campaign)
    assert plan()==campaign
    print('5 Notebook固定: 最初2捕捉→4推論→残り4捕捉→8推論。性能標本0。')


if __name__=='__main__':build()
