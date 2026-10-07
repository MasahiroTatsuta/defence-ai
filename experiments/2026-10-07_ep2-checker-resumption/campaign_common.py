"""Frozen EP2 provenance and full stage gates; stdlib only on Mac."""
from pathlib import Path
import sys
import hashlib
import json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RESUME=ROOT/'experiments/2026-10-03_tf1-resumption'
PROPOSAL=ROOT/'experiments/2026-10-07_escort-approach-ranking'
TEMPLATE=ROOT/'experiments/2026-10-06_ep1-mount-resumption'
FROZEN=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(RESUME))
from common import read,sha,digest,codes,code_hashes,expected_agent


def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n');temp.replace(path)


def dependencies(number):
    if number==1:return [],0
    if number<=4:return [1]+([number-2] if number==4 else []),(number-2)%2
    if number==5:return list(range(1,5)),0
    if number<=10:return list(range(1,6))+([number-2] if number>=8 else []),(number-6)%2
    return list(range(1,11))+([] if number<=12 else [number-2]),(number-11)%2


def plan():
    p=read(HERE/'campaign.json');protocol=read(PROPOSAL/'validation_plan.json')
    assert digest({k:v for k,v in p.items() if k!='campaign_id'})==p['campaign_id']
    assert p['preimplementation_commit']=='3b654af' and not p['auto_adopt'] and p['maximum_parallel_jobs']==2
    assert p['docker_image']==protocol['docker_image'] and p['fixed_weight_sha256']==protocol['fixed_weight_sha256']
    assert p['performance_seeds']==protocol['stages'][2]['seeds']
    assert protocol['missing_diagnostic_categories']==p['unobserved_guard_categories']==['escort_dead_control']
    assert sha(PROPOSAL/'validation_plan.json')==p['validation_plan_sha256']
    assert sha(HERE/'selection_probe.py')==sha(PROPOSAL/'selection_probe.py')==protocol['rule_sha256']
    assert sha(HERE/'execution.json')==p['execution_sha256']
    assert digest({k:v for k,v in read(HERE/'execution.json').items() if k!='execution_id'})==p['execution_id']
    assert p['core_helper_sha256']==read(RESUME/'manifest.json')['helper_sha256']
    for key,base in [('local_dependencies_sha256',ROOT),('source_pins',ROOT),('extra_helper_sha256',HERE)]:
        for n,h in p[key].items():assert sha(base/n)==h,n
    for name in ('nn_tree.py','nn_capture.py','logits_check.py','reference_checks.py'):
        assert sha(HERE/name)==sha(TEMPLATE/name),'common NN evidence helper changed'
    assert sha(HERE/'run_batch.py')==p['runner_sha256']
    assert len(p['jobs'])==30 and [j['job'] for j in p['jobs']]==list(range(1,31))
    assert [sum(j['planned_matches'] for j in p['jobs'] if j['phase']==i) for i in (1,2,3)]==[8,12,160]
    for j in p['jobs']:
        number=j['job'];requires,lane=dependencies(number)
        assert (j['requires'],j['lane'])==(requires,lane)
        assert j['planned_matches']==len(j['schedule']) and j['version']==1 and j['timeout_seconds']==21600
        assert j['slug']==f'defence-ai{195+number}' and j['run_prefix']==f'cpu_ep2_retry_j{number:02d}_'
        assert sha(ROOT/j['notebook'])==j['notebook_sha256']
        expected=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
        if j['phase']<3:expected+=sorted({p['anchors'][str(c['condition'])]['kernel'] for c in j['schedule']})
        assert j['kernel_inputs']==expected and not any(s.endswith('/defence-ai102') for s in expected)
    for phase in (1,2,3):
        cards=[c for j in p['jobs'] if j['phase']==phase for c in j['schedule']]
        observed=[{k:v for k,v in c.items() if k!='condition_spec'} for c in cards]
        expected=[dict(c,phase=phase) for c in protocol['stages'][phase-1]['schedule']]
        if phase==1:expected=expected[4:]
        assert observed==expected
    assert len({(c['seed'],c['color'],c['opponent'],c['variant']) for j in p['jobs'][10:] for c in j['schedule']})==160
    assert p['inherited_diagnostic_matches']==4 and sha(HERE/'inheritance.json')==p['inheritance_sha256']
    return p
