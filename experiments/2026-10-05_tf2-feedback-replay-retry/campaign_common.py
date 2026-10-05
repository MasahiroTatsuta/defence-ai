"""Separate retry provenance; original diagnostics and failed replay stay immutable."""
from pathlib import Path
import sys
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESUME = ROOT/'experiments/2026-10-03_tf1-resumption'
ORIGINAL = ROOT/'experiments/2026-10-04_tf2-feedback-diagnostic'
RECOVERY = ROOT/'experiments/2026-10-05_tf2-feedback-recovery'
FROZEN = ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(RESUME))
from common import read, sha, digest, codes, code_hashes, expected_agent


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    temporary.replace(path)


def plan():
    p = read(HERE/'campaign.json')
    assert digest({k:v for k,v in p.items() if k != 'campaign_id'}) == p['campaign_id']
    assert p['preimplementation_commit'] == 'd87517f'
    assert p['diagnostic_matches'] == p['performance_matches'] == 0 and not p['auto_adopt']
    assert p['maximum_parallel_jobs'] == 1
    assert p['core_helper_sha256'] == read(RESUME/'manifest.json')['helper_sha256']
    for n,h in p['local_dependencies_sha256'].items(): assert sha(ROOT/n) == h,n
    for n,h in p['source_pins'].items(): assert sha(ROOT/n) == h,n
    for n,h in p['extra_helper_sha256'].items(): assert sha(HERE/n) == h,n
    assert sha(HERE/'run_replay.py') == p['replay_runner_sha256']
    assert sha(HERE/'execution.json') == p['execution_sha256']
    assert len(p['snapshots']) == 9 and len({s['sha256'] for s in p['snapshots']}) == 9
    for s in p['snapshots']:
        path = ROOT/s['source_file']
        assert sha(path) == s['sha256'] and path.stat().st_size == s['bytes']
    assert [j['snapshot_indices'] for j in p['jobs']] == [[0],list(range(1,9))]
    assert [j['requires'] for j in p['jobs']] == [[],[1]]
    for job in p['jobs']:
        assert job['version'] == 1 and job['planned_matches'] == 0 and job['phase'] == 2
        assert job['kernel_inputs'] == ['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11',
                                      'masahirotatsuta/defence-ai64','masahirotatsuta/defence-ai65','masahirotatsuta/defence-ai66']
        assert sha(ROOT/job['notebook']) == job['notebook_sha256']
    return p
