"""Immutable feedback diagnostic provenance, standard library only."""
from pathlib import Path
import sys
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESUME = ROOT / 'experiments/2026-10-03_tf1-resumption'
PREVIOUS = ROOT / 'experiments/2026-10-04_tf2-recovery'
FROZEN = ROOT / 'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(RESUME))
from common import read, sha, digest, codes, code_hashes, expected_agent


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def plan():
    p = read(HERE/'campaign.json')
    assert digest({k:v for k,v in p.items() if k != 'campaign_id'}) == p['campaign_id']
    assert p['preimplementation_commit'] == '8126bf9'
    assert sha(HERE/'design.json') == p['source_design_sha256']
    assert sha(ROOT/'experiments/2026-10-05_tf2f-postmortem/next_plan.json') == p['original_plan_sha256']
    assert p['core_helper_sha256'] == read(RESUME/'manifest.json')['helper_sha256']
    for n,h in p['local_dependencies_sha256'].items(): assert sha(ROOT/n) == h,n
    for n,h in p['source_pins'].items(): assert sha(ROOT/n) == h,n
    for n,h in p['extra_helper_sha256'].items(): assert sha(HERE/n) == h,n
    for n,h in p['runner_sha256'].items(): assert sha(HERE/n) == h,n
    assert sha(HERE/'execution.json') == p['execution_sha256']
    assert p['maximum_parallel_jobs'] == 2 and not p['auto_adopt']
    assert [j['job'] for j in p['jobs']] == [1,2,3,4,5]
    assert [j['requires'] for j in p['jobs']] == [[],[1],[1,2],[1,2],[1,2,3,4]]
    assert [j['planned_matches'] for j in p['jobs']] == [2,0,2,2,0]
    assert [j['planned_inferences'] for j in p['jobs']] == [0,4,0,0,8]
    for j in p['jobs']:
        assert j['version'] == 1 and j['timeout_seconds'] == 21600
        assert sha(ROOT/j['notebook']) == j['notebook_sha256']
        assert j['run_prefix'] == f"cpu_ammo_j{j['job']:02d}_"
    return p
