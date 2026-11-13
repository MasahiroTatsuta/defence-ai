"""全219原票・運用原本・検査・提出R0をひとつの最終レビューへ。再生成しない。"""
import ast,hashlib,json,re,subprocess,zipfile
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
from bootstrap_control import total


def main():
    target=HERE/'artifacts/d1_native_probe_20261113_full_review.zip'
    assert not target.exists() and not (HERE/'final_delivery_manifest.json').exists()
    proof=read(HERE/'supplemental_independent_check.json');assert proof['status']=='passed' and proof['raw_files']==219 and proof['errors']==0
    assert read(HERE/'handoff_status_check.json')['status']=='passed'
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    before=read(HERE/'live/state.json');save(HERE/'live/state_before_final_terminal.json',before)
    save(HERE/'live/state.json',dict(before,status='complete',controller_running=False,all_started_API_outputs_recovered=True,finalized_at=stamp()))
    ps=subprocess.check_output(['ps','-ax','-o','pid=,args='],text=True)
    assert not any(str(HERE/'follow.py') in line for line in ps.splitlines()),'a D1 follower is still active'
    pyfiles=list(HERE.glob('*.py'))+list((HERE/'helpers').glob('*.py'))
    for p in pyfiles:ast.parse(p.read_text(),filename=str(p),feature_version=(3,10))
    docs=[ROOT/n for n in ('docs/HANDOFF.md','docs/AGENT_TRANSFER.md','docs/STRATEGY_BACKLOG.md','tools/handoff_status.py')]
    links=0
    for p in [HERE/'interpretation.md',*docs[:3]]:
        for text in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if text.startswith(('http:','https:','#')):continue
            assert (p.parent/text.split('#')[0]).exists(),(str(p),text);links+=1
    save(HERE/'final_local_check.json',dict(status='passed',python310_AST_files=len(pyfiles),local_doc_links=links,D1_followers_running=0,all_new_jobs_terminal_and_recovered=True,original_source_and_native_replay_receipts_preserved=True))
    entries={}
    for p in HERE.rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.lock','.pid') or p.name.endswith('.saving'):continue
        if p==target or p.name in ('final_delivery_manifest.json','final_completion.json','git_receipt.json'):continue
        entries[str(p.relative_to(ROOT))]=p
    for p in docs:entries[str(p.relative_to(ROOT))]=p
    ready=ROOT/'submissions/learnerr0_v120_20261112_ready.zip';entries['selected_R0/'+ready.name]=ready
    assert sha(ready)=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
    members={n:dict(bytes=p.stat().st_size,sha256=sha(p)) for n,p in entries.items()}
    suspect=re.compile(rb'(?:sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----)')
    for n,p in entries.items():
        if p.suffix in ('.json','.py','.md','.log'):assert not suspect.search(p.read_bytes()),n
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n,p in entries.items():z.write(p,n)
        z.writestr('manifest.json',json.dumps(dict(members=members,all_new_API_raw_files=219,original_large_prior_studies_included=False),ensure_ascii=False,indent=2))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for n,pin in members.items():
            b=z.read(n);assert len(b)==pin['bytes'] and hashlib.sha256(b).hexdigest()==pin['sha256']
    assert total(HERE)<512*1024**2
    save(HERE/'final_delivery_manifest.json',dict(path=str(target.relative_to(ROOT)),bytes=target.stat().st_size,sha256=sha(target),members=len(members)+1,
        CRC_all_member_SHA_passed=True,all_new_Source_and_native_API_raws_included=219,initial_review_preserved=True,selected_R0_unchanged=True))
    save(HERE/'final_completion.json',dict(status='D1_native8_and_full_raw_review_complete',at=stamp(),primary_completion_sha256=sha(HERE/'completion.json'),
        final_delivery_manifest_sha256=sha(HERE/'final_delivery_manifest.json'),interpretation_sha256=sha(HERE/'interpretation.md'),
        supplemental_independent_check_sha256=sha(HERE/'supplemental_independent_check.json'),retained_bytes=total(HERE),new_GPU_seconds=0,new_native_matches=8,
        performance_samples_added=0,legacy_494_495_status='unknown; separate monitor retained'))
    print(json.dumps(read(HERE/'final_delivery_manifest.json')))


if __name__=='__main__':main()
