"""Freeze one image-pinned Notebook; same CPU avoids a second allocation shift."""
import ast
import copy
from campaign_common import *


def build():
    design=read(HERE/'design.json');spec=read(RESUME/'manifest.json')
    prior=ROOT/'experiments/2026-10-05_tf2f-ammo-diagnostic'
    assert design['source_campaign_id']==read(prior/'campaign.json')['campaign_id']
    sources=[
        prior/'campaign.json',ROOT/'experiments/2026-10-06_tf2f-ammo-recovery/verification.json',
        ROOT/'experiments/2026-10-06_tf2f-ammo-recovery/failed_replay_analysis.json']
    assert sha(sources[1])==design['source_verification_sha256'] and sha(sources[2])==design['failed_122_source_sha256']
    states=copy.deepcopy(design['states'])
    for pin in states:
        dest=ROOT/pin['source_directory'];entry=pin['entry']
        assert sha(dest/entry['file'])==entry['sha256'] and sha(dest/entry['full_input_file'])==entry['full_input_sha256']
        pin['local_name']=f"c{pin['condition_index']:02d}_{pin['variant']}"
        pin['standalone_policy_sha256']=sha(dest/'standalone_policy_source.py')
    names=['snapshot_core.py','ammo_core.py','logits_check.py','evidence_core.py','evidence_one.py','evidence_verify.py']
    for n in names[:3]:assert sha(HERE/n)==sha(prior/n)
    extra={n:(HERE/n).read_text() for n in names}
    dependencies=[RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    execution=dict(design,states=states,source_design_sha256=sha(HERE/'design.json'),core_helper_sha256=spec['helper_sha256'],
        extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in sources},
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in dependencies},
        runner_sha256=sha(HERE/'run_diagnostic.py'),fixed_weight_sha256=spec['fixed_weight_sha256'])
    execution['execution_id']=digest(execution);save(HERE/'execution.json',execution)
    base=read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb');cells=codes(base)
    first=cells[0].replace('BATCH = 1','BATCH = 1\nJOB = 1')
    first=first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","'cpu_ammo_hidden_j01_'")
    first=first.replace('planned_matches=8, batch=BATCH','planned_matches=0, batch=BATCH, job=1, phase=0')
    first=first.replace("print('TF1再開の保存先:', OUT, '8試合・固定L50・学習なし', flush=True)",
        "print('hidden側録診断:', OUT, '8診断→成功時8再開・同CPU・対戦なし', flush=True)")
    first+='\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nDIAG_EXEC = '+repr(execution)+'\n'
    first+="for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
    first+="state['execution_id']=DIAG_EXEC['execution_id']\nsave(OUT/'summary.json',state)\nsave(OUT/'diagnostic_execution.json',DIAG_EXEC)\n"
    nb=copy.deepcopy(base);nb['cells']=[dict(cell_type='markdown',metadata={},source='hidden厳密再現の証拠診断8推論→同CPUで残り8推論（完全一致時のみ）。CPU offline、対戦/学習/性能加算0。')]
    for code in (first,cells[1],cells[2],(HERE/'run_diagnostic.py').read_text()):
        ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
    path=ROOT/'kaggle_nb/notebooks/cpu_ammo_hidden_diagnostic.ipynb';save(path,nb)
    job=dict(job=1,phase=0,name='job01',lane=0,requires=[],planned_matches=0,schedule=[],slug='defence-ai123',version=1,
        timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),run_prefix='cpu_ammo_hidden_j01_',
        kernel_inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11',
            'masahirotatsuta/defence-ai118','masahirotatsuta/defence-ai120','masahirotatsuta/defence-ai121'])
    p=dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=[job]);p['campaign_id']=digest(p);save(HERE/'campaign.json',p)
    assert plan()==p
    print('Notebook固定: 8証拠診断、厳密ゲート後のみ同CPUで8再開。新規対戦0。')


if __name__=='__main__':build()
