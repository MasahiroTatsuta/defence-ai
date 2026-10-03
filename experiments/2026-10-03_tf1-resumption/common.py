"""Frozen execution provenance; standard library only."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FRESH = ROOT/'experiments/2026-10-02_tf1-fresh'
PROTOCOL = ROOT/'experiments/2026-10-03_tf1-resumption-plan'
FROZEN = ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
sys.path.append(str(FRESH))
from fresh_analysis import KEY, expected_agent, estimate, evidence, validate_plan

def read(p): return json.loads(Path(p).read_text())
def save(p,v): Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v): return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def text_sha(s): return hashlib.sha256(s.encode()).hexdigest()
def notebook(batch): return ROOT/f'kaggle_nb/notebooks/cpu_tf1_resume_batch{batch:02d}.ipynb'
def codes(nb): return [''.join(c['source']) if isinstance(c['source'],list) else c['source'] for c in nb['cells'] if c['cell_type']=='code']
def code_hashes(nb): return [text_sha(c) for c in codes(nb)]
def literals(code):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(code).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('PART','BATCH','SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}

def validate_execution(spec):
    assert digest({k:v for k,v in spec.items() if k!='plan_id'})==spec['plan_id']
    protocol=read(PROTOCOL/'manifest.json');original=read(FRESH/'manifest.json')
    validate_plan(original)
    assert digest({k:v for k,v in protocol.items() if k!='plan_id'})==protocol['plan_id']
    assert sha(PROTOCOL/'manifest.json')==spec['protocol_sha256']
    assert sha(FRESH/'manifest.json')==protocol['source_spec_sha256']
    assert spec['resume_protocol_id']==protocol['plan_id'] and spec['source_plan_id']==original['plan_id']
    assert spec['experiment']=='tf1_fresh_resumption_execution' and spec['preimplementation_commit']=='d0c945b'
    # Only execution/provenance fields may differ from the original candidate and design.
    allowed={'plan_id','experiment','revision','preimplementation_commit','runner_sha256','match_timeout_seconds'}
    assert all(spec[k]==v for k,v in original.items() if k not in allowed)
    assert spec['batches']==protocol['batches'] and spec['execution']==protocol['execution']
    assert spec['schedule']==protocol['full_design_schedule']
    assert spec['helper_sha256']==protocol['core_helper_sha256']
    assert spec['fixed_weight_sha256']==protocol['fixed_weight_sha256']
    assert spec['match_timeout_seconds']==1800 and spec['deadline_seconds']==21600
    assert spec['auto_adopt'] is False
    assert sha(FRESH/'fresh_analysis.py')==spec['source_analysis_sha256']
    assert sha(ROOT/'experiments/2026-10-03_tf1-baseline-diagnostic/recovery_verification.json')==protocol['diagnostic_gate']['recovery_verification_sha256']
    return protocol,original

def check_notebook(batch,spec):
    nb=read(notebook(batch));cells=codes(nb);values=literals(cells[0])
    assert len(cells)==4 and values['BATCH']==batch and values['COMP_SPEC']==spec
    assert values['SPEC']==spec['base_spec']
    assert {n:text_sha(s) for n,s in {**values['HELPER_FILES'],**values['COMP_FILES']}.items()}==spec['helper_sha256']
    assert text_sha(cells[3])==spec['runner_sha256']
    assert sha(HERE/'run_batch.py')==spec['runner_sha256']
    for s in cells: ast.parse(s)
    return nb
