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
    p = read(HERE / 'campaign.json')
    assert digest({k:v for k,v in p.items() if k != 'campaign_id'}) == p['campaign_id']
    assert p['preimplementation_commit'] == 'dbaf901'
    assert p['source_design_sha256'] == sha(ROOT / 'experiments/2026-10-04_tf2-postmortem/next_plan.json')
    assert p['source_spec_sha256'] == sha(RESUME / 'manifest.json')
    assert p['core_helper_sha256'] == read(RESUME / 'manifest.json')['helper_sha256']
    for n,h in p['local_dependencies_sha256'].items(): assert sha(ROOT/n) == h, n
    for n,h in p['extra_helper_sha256'].items(): assert sha(HERE/n) == h, n
    assert p['runner_sha256'] == sha(HERE / 'run_batch.py')
    assert p['replay_runner_sha256'] == sha(HERE / 'run_replay.py')
    assert p['execution_sha256'] == sha(HERE / 'execution.json')
    assert p['diagnostic_matches'] == 12 and p['performance_matches'] == 0 and not p['auto_adopt']
    assert [j['planned_matches'] for j in p['jobs']] == [2,4,6,0]
    assert [j['job'] for j in p['jobs']] == [1,2,3,4]
    assert [j['requires'] for j in p['jobs']] == [[],[1],[1],[1,2,3]]
    for job in p['jobs']:
        assert job['version'] == 1 and job['timeout_seconds'] == 21600
        assert sha(ROOT/job['notebook']) == job['notebook_sha256']
        assert job['run_prefix'] == f"cpu_feedback_j{job['job']:02d}_"
    return p
