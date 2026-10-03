"""Fixed TF2 campaign provenance; standard library only."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREVIOUS=ROOT/'experiments/2026-10-03_tf1-image-pinned-parallel'
RESUME=ROOT/'experiments/2026-10-03_tf1-resumption'
FROZEN=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(RESUME))
from common import read,sha,digest,codes,code_hashes,expected_agent


def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');temp.replace(path)


def plan():
    p=read(HERE/'campaign.json')
    assert digest({k:v for k,v in p.items() if k!='campaign_id'})==p['campaign_id']
    assert p['preimplementation_commit']=='3b31090' and p['maximum_parallel_jobs']==2
    assert p['diagnostic_reuse']['failure_capture_sha256']==sha(HERE/'failure_capture.json')
    assert p['jobs'][0]['reuse_completed_diagnostics'] is True and p['diagnostic_reuse']['reused_matches']==2
    assert p['source_design_sha256']==sha(ROOT/'experiments/2026-10-04_tf1-postmortem/next_plan.json')
    assert p['source_spec_sha256']==sha(RESUME/'manifest.json')
    for n,h in p['local_dependencies_sha256'].items():assert sha(ROOT/n)==h,n
    assert p['runner_sha256']==sha(HERE/'run_batch.py')
    assert p['core_helper_sha256']==read(RESUME/'manifest.json')['helper_sha256']
    for n,h in p['extra_helper_sha256'].items():assert sha(HERE/n)==h,n
    assert len(p['jobs'])==26 and [j['job'] for j in p['jobs']]==list(range(1,27))
    assert [sum(j['planned_matches'] for j in p['jobs'] if j['phase']==s) for s in range(1,4)]==[12,12,160]
    for j in p['jobs']:
        assert j['version']==1 and j['timeout_seconds']==21600
        assert j['planned_matches']==len(j['schedule']) and j['planned_matches']%2==0
        assert sha(ROOT/j['notebook'])==j['notebook_sha256']
        assert j['run_prefix']==f"cpu_tf2_j{j['job']:02d}_"
    cards=[c for j in p['jobs'] if j['phase']==3 for c in j['schedule']]
    assert len({(c['seed'],c['color'],c['opponent'],c['variant']) for c in cards})==160
    assert sorted({c['seed'] for c in cards})==list(range(26100410,26100430))
    assert p['auto_adopt'] is False
    return p
