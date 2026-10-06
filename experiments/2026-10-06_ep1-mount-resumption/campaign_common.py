"""EP1 execution provenance, no ML imports on the local Mac."""
from pathlib import Path
import sys
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESUME = ROOT/'experiments/2026-10-03_tf1-resumption'
PROPOSAL = ROOT/'experiments/2026-10-06_escort-target-ranking'
FROZEN = ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(RESUME))
from common import read, sha, digest, codes, code_hashes, expected_agent


def save(path,value):
    path = Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    temp.replace(path)


def plan():
    p=read(HERE/'campaign.json')
    assert digest({k:v for k,v in p.items() if k!='campaign_id'})==p['campaign_id']
    assert p['preimplementation_commit']=='afd3ff6' and not p['auto_adopt'] and p['maximum_parallel_jobs']==2
    prior=read(ROOT/'experiments/2026-10-06_ep1-retry/campaign.json')
    assert p['previous_campaign_id']==read(ROOT/'experiments/2026-10-06_ep1-resumption/campaign.json')['campaign_id']
    repair=read(HERE/'anchor_repair.json');assert repair['status']=='passed'
    assert p['anchors']['1']==repair['replacement_anchor']
    assert p['retain_failed_151']
    assert p['retain_failed_124'] and p['retain_failed_129'] and not p['reuse_failed_reference_as_same_CPU_pair']
    assert p['docker_image']==prior['docker_image'] and p['fixed_weight_sha256']==prior['fixed_weight_sha256']
    assert sha(PROPOSAL/'validation_plan.json')==p['validation_plan_sha256']
    assert sha(HERE/'selection_probe.py')==sha(PROPOSAL/'selection_probe.py')
    assert sha(HERE/'execution.json')==p['execution_sha256']
    assert p['core_helper_sha256']==read(RESUME/'manifest.json')['helper_sha256']
    assert p['extra_helper_sha256']==prior['extra_helper_sha256']
    for n,h in p['local_dependencies_sha256'].items():assert sha(ROOT/n)==h,n
    for n,h in p['source_pins'].items():assert sha(ROOT/n)==h,n
    for n,h in p['extra_helper_sha256'].items():assert sha(HERE/n)==h,n
    assert sha(HERE/'run_batch.py')==p['runner_sha256']==prior['runner_sha256']
    inherited=read(HERE/'inheritance.json')
    assert inherited['jobs']==[1,2,3,4,6] and inherited['diagnostic_matches']==14 and not inherited['failed_job_reused']
    assert len(p['jobs'])==21 and [j['job'] for j in p['jobs']]==list(range(1,22))
    assert [sum(j['planned_matches'] for j in p['jobs'] if j['phase']==phase) for phase in (1,2,3)]==[0,2,160]
    for j in p['jobs']:
        number=j['job']
        expected=[] if number==1 else [1] if number<=3 else [1,number-2]
        assert j['requires']==expected and j['lane']==(0 if number==1 else (number-2)%2)
        assert j['planned_matches']==len(j['schedule']) and j['version']==1 and j['timeout_seconds']==21600
        assert sha(ROOT/j['notebook'])==j['notebook_sha256']
        assert j['run_prefix']==f'cpu_ep1_mount_j{number:02d}_'
        assert all(not x.endswith('/defence-ai102') for x in j['kernel_inputs'])
        expected_inputs=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']+(['masahirotatsuta/defence-ai126'] if number==1 else [])
        assert j['kernel_inputs']==expected_inputs
        old_job=prior['jobs'][4 if number==1 else number+4]
        assert j['schedule']==old_job['schedule'] and j['phase']==old_job['phase']
    cards=[c for j in p['jobs'][1:] for c in j['schedule']]
    assert cards==[dict(c,phase=3) for c in read(PROPOSAL/'validation_plan.json')['stages'][2]['cards']]
    assert len({(c['seed'],c['color'],c['opponent'],c['variant']) for c in cards})==160
    return p
