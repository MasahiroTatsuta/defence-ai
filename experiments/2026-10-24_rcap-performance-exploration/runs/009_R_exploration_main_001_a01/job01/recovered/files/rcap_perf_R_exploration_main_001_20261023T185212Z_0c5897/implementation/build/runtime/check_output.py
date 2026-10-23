"""旧失敗を保持した計時診断と、未着手3戦の前提・全原票を検査。"""
import sys
from pathlib import Path
from pool_data import read,save,sha
import legacy_check_output as legacy

def verify(root,spec,job):
    report=legacy.verify(root,spec,job)
    if job['kind']=='timing_pair':
        # SHA検査後の純stdlib helperだけを読んで中立性/clock ledgerを独立再生する。
        path=str(Path(root)/'helpers');sys.path.insert(0,path)
        try:
            from diagnose import verify_pair
            group=job['blocks'][0];inner=Path(root)/'run'
            actual=verify_pair([inner/'matches'/c['card_id'] for c in group],group)
            recorded=read(inner/'block_001.json')
            if {k:v for k,v in actual.items() if k!='verification_python'}!={k:v for k,v in recorded.items() if k!='verification_python'}:raise ValueError('diagnostic independent audit mismatch')
        finally:sys.path.remove(path)
        report.update(purpose='timing diagnosis only; original 274 stays failed',observer_neutral=True,
            legacy_violations=actual['matches'][0]['legacy_violations']+actual['matches'][1]['legacy_violations'],original_eighteen_matches_added=0)
    else:report.update(purpose='three previously unstarted BenchMark Red cards',original_eighteen_matches_added=3)
    return report

def complete(root):
    root=Path(root);spec=read(root/'campaign.json');job=read(root/'job.json')
    save(root/'evidence_inventory.json',{str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','pool_receipt.json','complete.log')})
    report=verify(root,spec,job)
    if sum(p.stat().st_size for p in root.rglob('*') if p.is_file())+16384>job['output_lease_bytes']:raise ValueError('output lease exceeded')
    report.update(status='native_complete_pending_api_recovery',campaign_id=spec['campaign_id'],inventory_sha256=sha(root/'evidence_inventory.json'),verification_python=list(sys.version_info[:3]))
    report['diagnostic_verified_full_matches']=report['verified_matches']
    save(root/'pool_receipt.json',report)

def prerequisites(root,inputs):
    from artifacts import find_inputs
    root=Path(root);spec=read(root/'campaign.json');job=read(root/'job.json');gates=read(root/'recovery_gates.json')
    if set(gates)!={str(n) for n in job['requires']}:raise ValueError('missing same-session diagnostic recovery gate')
    parent=spec['previous_first_gate']
    found=[p for p in find_inputs(inputs,'pool_receipt.json') if sha(p)==parent['receipt_sha256']]
    if len(found)!=1:raise ValueError('original first triple Input missing')
    priorroot=found[0].parent;oldspec=read(priorroot/'campaign.json');oldjob=read(priorroot/'job.json')
    if sha(priorroot/'helpers/check_output.py')!=spec['legacy_check_output_sha256'] or sha(priorroot/'cpu_binding.json')!=spec['previous_binding_file_sha256']:raise ValueError('original evidence changed')
    if read(priorroot/'cpu_binding.json')!=spec['cpu_binding']:raise ValueError('original binding semantics changed')
    oldreport=legacy.verify(priorroot,oldspec,oldjob)
    if oldreport['binding_sha256']!=parent['binding_sha256'] or oldreport['verified_matches']!=3:raise ValueError('original first triple not verified')
    for key,g in gates.items():
        found=[p for p in find_inputs(inputs,'pool_receipt.json') if sha(p)==g['receipt_sha256']]
        if len(found)!=1 or g['status']!='api_and_all_files_verified' or not g['observer_neutral']:raise ValueError('diagnostic API recovery not passed')
        priorroot=found[0].parent;report=verify(priorroot,spec,spec['jobs'][int(key)-1])
        if report['stage_started_utc']!=spec['original_stage_started_utc'] or report['stage_started_utc']!=g['stage_started_utc']:raise ValueError('stage clock reset forbidden')
        save(root/'first_recovery.json',g)
if __name__=='__main__':
    if sys.argv[1]=='complete':complete(Path(sys.argv[2]))
    elif sys.argv[1]=='prerequisites':prerequisites(Path(sys.argv[2]),sys.argv[3])
    else:raise ValueError('unknown phase')
