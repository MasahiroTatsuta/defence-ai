"""Pinned isolated diagnostic; no local model execution."""
from pathlib import Path
import sys
import hashlib
import json
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESUME = ROOT/'experiments/2026-10-03_tf1-resumption'
FROZEN = ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(RESUME))
from common import read, sha, digest, codes, code_hashes, expected_agent

def save(path,value):
    path = Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n');tmp.replace(path)

def plan():
    p = read(HERE/'campaign.json')
    assert digest({k:v for k,v in p.items() if k != 'campaign_id'}) == p['campaign_id']
    assert p['preimplementation_commit'] == 'a660d92'
    assert sha(HERE/'design.json') == p['source_design_sha256']
    assert p['maximum_parallel_jobs']==1 and len(p['jobs'])==1
    assert p['diagnostic_matches']==p['performance_matches']==0 and not p['auto_adopt']
    assert p['diagnostic_forward_calls']==p['conditional_resume_forward_calls']==8
    for n,h in p['source_pins'].items():assert sha(ROOT/n)==h,n
    for n,h in p['local_dependencies_sha256'].items():assert sha(ROOT/n)==h,n
    assert p['core_helper_sha256']==read(RESUME/'manifest.json')['helper_sha256']
    for n,h in p['extra_helper_sha256'].items():assert sha(HERE/n)==h,n
    assert sha(HERE/'run_diagnostic.py')==p['runner_sha256']
    assert sha(HERE/'execution.json')==p['execution_sha256']
    for pin in p['states']:
        directory=ROOT/pin['source_directory'];entry=pin['entry']
        assert sha(directory/entry['file'])==entry['sha256'] and (directory/entry['file']).stat().st_size==entry['bytes']
        assert sha(directory/entry['full_input_file'])==entry['full_input_sha256']
        assert sha(directory/'feedback_capture_manifest.json')==pin['manifest_sha256']
    job,=p['jobs']
    assert job['slug']=='defence-ai123' and job['version']==1 and job['planned_matches']==0 and not job['schedule'] and not job['requires']
    assert sha(ROOT/job['notebook'])==job['notebook_sha256']
    return p
