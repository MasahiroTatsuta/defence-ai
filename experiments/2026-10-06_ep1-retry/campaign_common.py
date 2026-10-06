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
    p = read(HERE/'campaign.json')
    assert digest({k:v for k,v in p.items() if k != 'campaign_id'}) == p['campaign_id']
    assert p['preimplementation_commit'] == '722f42b' and not p['auto_adopt'] and p['maximum_parallel_jobs'] == 2
    prior = read(ROOT/'experiments/2026-10-06_ep1-execution/campaign.json')
    assert p['previous_campaign_id'] == prior['campaign_id']
    assert p['retain_failed_124'] and not p['reuse_failed_reference_as_same_CPU_pair']
    assert p['docker_image'] == prior['docker_image'] and p['fixed_weight_sha256'] == prior['fixed_weight_sha256']
    regression = read(HERE/'checker_regression.json')
    assert regression['status'] == 'passed' and regression['real_completed_reference_NN_calls'] == 1548
    assert regression['checker_sha256'] == sha(HERE/'ep1_verify.py') and regression['reference_checker_sha256'] == sha(HERE/'reference_checks.py')
    for n,h in regression['unchanged_execution_files'].items():assert sha(HERE/n) == h,n
    assert sha(PROPOSAL/'validation_plan.json') == p['validation_plan_sha256']
    assert sha(HERE/'selection_probe.py') == sha(PROPOSAL/'selection_probe.py')
    assert sha(HERE/'execution.json') == p['execution_sha256']
    assert p['core_helper_sha256'] == read(RESUME/'manifest.json')['helper_sha256']
    for n,h in p['local_dependencies_sha256'].items():assert sha(ROOT/n) == h,n
    for n,h in p['source_pins'].items():assert sha(ROOT/n) == h,n
    for n,h in p['extra_helper_sha256'].items():assert sha(HERE/n) == h,n
    assert sha(HERE/'run_batch.py') == p['runner_sha256']
    assert len(p['jobs']) == 26 and [j['job'] for j in p['jobs']] == list(range(1,27))
    assert [sum(j['planned_matches'] for j in p['jobs'] if j['phase'] == phase) for phase in (1,2,3)] == [8,8,160]
    for j in p['jobs']:
        number = j['job']
        expected = ([] if number == 1 else [1] if number <= 3 else [1,2,3] if number == 4
                    else [1,2,3,4] if number <= 6 else list(range(1,7)) if number <= 8 else [*range(1,7),number-2])
        assert j['requires'] == expected
        assert j['planned_matches'] == len(j['schedule']) and j['version'] == 1 and j['timeout_seconds'] == 21600
        assert sha(ROOT/j['notebook']) == j['notebook_sha256']
        assert j['run_prefix'] == f'cpu_ep1_retry_j{number:02d}_'
        assert j['schedule'] == prior['jobs'][number-1]['schedule'] and j['phase'] == prior['jobs'][number-1]['phase']
    cards = [c for j in p['jobs'][6:] for c in j['schedule']]
    assert cards == [dict(c,phase=3) for c in read(PROPOSAL/'validation_plan.json')['stages'][2]['cards']]
    assert len({(c['seed'],c['color'],c['opponent'],c['variant']) for c in cards}) == 160
    return p
