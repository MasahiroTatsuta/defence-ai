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
    assert p['preimplementation_commit'] == 'b4e3085'
    assert sha(HERE/'design.json') == p['source_design_sha256']
    assert sha(HERE/'basis.json') == read(HERE/'design.json')['basis_sha256']
    assert p['core_helper_sha256'] == read(RESUME/'manifest.json')['helper_sha256']
    for n,h in p['local_dependencies_sha256'].items(): assert sha(ROOT/n) == h,n
    for n,h in p['source_pins'].items(): assert sha(ROOT/n) == h,n
    for n,h in p['extra_helper_sha256'].items(): assert sha(HERE/n) == h,n
    assert sha(HERE/'run_batch.py') == p['runner_sha256']
    assert sha(HERE/'execution.json') == p['execution_sha256']
    assert p['maximum_parallel_jobs'] == 2 and not p['auto_adopt']
    assert len(p['jobs']) == 23 and [j['job'] for j in p['jobs']] == list(range(1,24))
    assert [sum(j['planned_matches'] for j in p['jobs'] if j['phase']==phase) for phase in (1,2)] == [12,160]
    assert [j['planned_matches'] for j in p['jobs'][:3]] == [2,4,6]
    assert [j['requires'] for j in p['jobs'][:5]] == [[],[1],[1],[1,2,3],[1,2,3]]
    for j in p['jobs']:
        assert j['planned_matches'] == len(j['schedule']) and j['version'] == 1 and j['timeout_seconds'] == 21600
        assert sha(ROOT/j['notebook']) == j['notebook_sha256']
        assert j['run_prefix'] == f"cpu_channel_retry_j{j['job']:02d}_"
    cards = [c for j in p['jobs'][3:] for c in j['schedule']]
    assert len({(c['seed'],c['color'],c['opponent'],c['variant']) for c in cards}) == 160
    assert sorted({c['seed'] for c in cards}) == list(range(26100510,26100530))
    return p
