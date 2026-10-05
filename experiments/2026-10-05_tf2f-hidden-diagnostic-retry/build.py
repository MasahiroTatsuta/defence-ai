"""One isolated saved notebook; old failed campaign remains unchanged."""
import ast
import copy
import base64
from campaign_common import *

def build():
    previous = ROOT/'experiments/2026-10-05_tf2-feedback-channel'
    p = read(previous/'campaign.json');spec = read(RESUME/'manifest.json')
    old = ROOT/p['anchors']['0']['path']
    new = next((previous/'job01/recovered/files').iterdir())/'matches/00_26100410_Blue_BenchMark_TF2S'
    snapshots = []
    for label,path in (('old',old),('new',new)):
        entry, = read(path/'feedback_capture_manifest.json')['snapshots']
        snapshots.append(dict(label=label,source_file=str((path/entry['file']).relative_to(ROOT)),
            file=entry['file'],source_match=path.name,source_run=path.parent.parent.name,
            sha256=entry['sha256'],bytes=entry['bytes']))
    extra = {n:(HERE/n).read_text() for n in ('snapshot_core.py','logits_check.py','diagnose_hidden.py')}
    dependencies = [RESUME/'common.py',RESUME/'api.py',ROOT/'experiments/2026-10-02_tf1-fresh/fresh_analysis.py',ROOT/'kaggle_nb/fetch_kernel.py']
    sources = [previous/'campaign.json',ROOT/'experiments/2026-10-05_tf2f-recovery/verification.json']
    execution = dict(schema=1,preimplementation_commit='b4e3085',snapshots=snapshots,
        core_helper_sha256=spec['helper_sha256'],extra_helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in extra.items()},
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in sources},
        local_dependencies_sha256={str(f.relative_to(ROOT)):sha(f) for f in dependencies},
        runner_sha256=sha(HERE/'run_diagnostic.py'),maximum_parallel_jobs=1,diagnostic_matches=0,performance_matches=0,
        auto_adopt=False,docker_image=p['docker_image'],fixed_weight_sha256=p['fixed_weight_sha256'])
    execution['execution_id'] = digest(execution);save(HERE/'execution.json',execution)
    base = read(ROOT/'kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb');cells = codes(base)
    first = cells[0].replace('BATCH = 1','BATCH = 1\nJOB = 1')
    first = first.replace("f'cpu_tf1_resume_b{BATCH:02d}_'","'cpu_hidden_j01_'")
    first = first.replace('planned_matches=8, batch=BATCH','planned_matches=0, batch=BATCH, job=1, phase=0')
    first += '\nEMBEDDED_SNAPSHOT = '+repr(base64.b64encode((ROOT/snapshots[1]['source_file']).read_bytes()).decode())+'\n'
    first += '\nEXTRA_FILES = '+repr(extra)+'\nEXTRA_SHA = '+repr(execution['extra_helper_sha256'])+'\nDIAG_EXEC = '+repr(execution)+'\n'
    first += "for name,content in EXTRA_FILES.items():\n    (HELPERS/name).write_text(content)\n    assert sha(HELPERS/name)==EXTRA_SHA[name]\n"
    first += "state['execution_id']=DIAG_EXEC['execution_id']\nsave(OUT/'summary.json',state)\nsave(OUT/'diagnostic_execution.json',DIAG_EXEC)\n"
    nb = copy.deepcopy(base);nb['cells'] = [dict(cell_type='markdown',metadata={},source='TF2F hidden bytes / single-step observer neutrality / CPU offline / no fights')]
    for code in (first,cells[1],cells[2],(HERE/'run_diagnostic.py').read_text()):
        ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
    path = ROOT/'kaggle_nb/notebooks/cpu_tf2f_hidden_diagnostic_retry.ipynb';save(path,nb)
    job = dict(job=1,phase=0,planned_matches=0,schedule=[],name='job01',lane=0,requires=[],slug='defence-ai94',
        version=1,timeout_seconds=21600,notebook=str(path.relative_to(ROOT)),notebook_sha256=sha(path),run_prefix='cpu_hidden_j01_',
        kernel_inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11','masahirotatsuta/defence-ai64'])
    campaign = dict(execution,execution_sha256=sha(HERE/'execution.json'),jobs=[job]);campaign['campaign_id'] = digest(campaign)
    save(HERE/'campaign.json',campaign);assert plan() == campaign

if __name__ == '__main__':build()
