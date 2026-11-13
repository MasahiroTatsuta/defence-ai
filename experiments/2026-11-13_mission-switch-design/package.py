"""参照設計と予算票の成果物。提出候補や実行済み実験を生成しない。"""
from datetime import datetime,timezone
import ast,hashlib,json,re,zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,o):(HERE/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')


def main():
    archive=HERE/'artifacts/mission_switch_G1_design_20261113_review.zip'
    assert not archive.exists() and not (HERE/'completion.json').exists()
    for name in ['independent_check.json','reference_checks.json','handoff_status_check.json']:assert read(HERE/name)['status']=='passed'
    for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p),feature_version=(3,10))
    for n,h in read(HERE/'evidence_pins.json').items():assert sha(ROOT/n)==h
    links=0
    for p in list(HERE.glob('*.md'))+[ROOT/n for n in ('docs/HANDOFF.md','docs/STRATEGY_BACKLOG.md','docs/AGENT_TRANSFER.md')]:
        for text in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if text.startswith(('http:','https:','#')):continue
            assert (p.parent/text.split('#')[0]).exists(),(str(p),text);links+=1
    save('document_check.json',dict(status='passed',local_links_checked=links,python310_AST=True,Agent_or_simulator_changed=False))
    payload={str(p.relative_to(ROOT)):p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'artifacts' not in p.parts and p.suffix in ('.py','.md','.json','.log')}
    for n in ('docs/HANDOFF.md','docs/STRATEGY_BACKLOG.md','docs/AGENT_TRANSFER.md','tools/handoff_status.py'):payload[n]=ROOT/n
    for n in read(HERE/'evidence_pins.json'):payload['context/'+n]=ROOT/n
    ready=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
    assert sha(ready)=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
    with zipfile.ZipFile(ready) as z:assert z.testzip() is None and len(z.namelist())==13
    payload['unchanged_R0/'+ready.name]=ready
    manifest={n:dict(bytes=p.stat().st_size,sha256=sha(p)) for n,p in payload.items()}
    suspect=re.compile(rb'(?:sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----)')
    for p in payload.values():
        if p.suffix in ('.py','.md','.json','.log'):assert not suspect.search(p.read_bytes()),str(p)
    archive.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n,p in payload.items():z.write(p,n)
        z.writestr('manifest.json',json.dumps(dict(files=manifest,status='design_only_no_new_Agent_or_execution',new_matches=0,new_GPU_seconds=0),ensure_ascii=False,indent=2))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for n,pin in manifest.items():b=z.read(n);assert len(b)==pin['bytes'] and hashlib.sha256(b).hexdigest()==pin['sha256']
    actual=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file())
    assert actual+128*1024<32*1024**2
    save('artifact_manifest.json',dict(path=str(archive.relative_to(ROOT)),bytes=archive.stat().st_size,sha256=sha(archive),members=len(manifest)+1,CRC_and_all_SHA_passed=True,selected_R0_unchanged=True))
    save('completion.json',dict(status='G1_mission_switch_design_and_budget_complete',at=datetime.now(timezone.utc).isoformat(),
        design_sha256=sha(HERE/'design.md'),reference_sha256=sha(HERE/'reference.py'),independent_check_sha256=sha(HERE/'independent_check.json'),
        full_budget_sha256=sha(HERE/'full_pipeline_budget.json'),pilot_budget_sha256=sha(HERE/'pilot_budget.json'),
        artifact_manifest_sha256=sha(HERE/'artifact_manifest.json'),actual_design_retained_bytes=actual,
        actual_design_allocation_bytes=32*1024**2,global_actual_reserved_bytes=read(HERE/'analysis_budget.json')['global_reserved_bytes'],
        new_matches=0,new_GPU_seconds=0,new_POST=0,source_or_native_or_seed_execution_released=False,
        reference_replayed_cases=80,reference_calls=68600,candidate_Agent_implemented=False,full_pipeline_hours=67,pilot_hours=18,
        original_deadline_unchanged=True,performance_improvement_claimed=False))
    print(json.dumps(read(HERE/'artifact_manifest.json')))


if __name__=='__main__':main()
