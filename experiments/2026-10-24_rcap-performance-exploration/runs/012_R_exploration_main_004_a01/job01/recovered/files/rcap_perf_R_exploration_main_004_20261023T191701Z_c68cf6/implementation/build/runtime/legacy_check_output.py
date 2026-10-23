"""Notebook出力の全SHA/カード/同CPU検査票を、回収側でも再照合する。nativeなし。"""
import sys
from pathlib import Path
from pool_data import read,save,sha


def verify(root,spec,job):
    root=Path(root)
    if read(root/'campaign.json')!=spec or read(root/'job.json')!=job:
        raise ValueError('saved campaign/job changed')
    if read(root/'environment.json')!=spec['bundle_environment']:
        raise ValueError('runtime environment mismatch')
    for name,pin in spec['helpers_sha256'].items():
        if sha(root/'helpers'/name)!=pin: raise ValueError('helper code mismatch')
    inv=read(root/'evidence_inventory.json')
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','pool_receipt.json','complete.log')}
    if set(inv)!=actual: raise ValueError('missing/extra output file')
    for name,pin in inv.items():
        p=(root/name).resolve()
        if not p.is_relative_to(root.resolve()) or sha(p)!=pin:
            raise ValueError('output inventory mismatch')
    inner=root/'run';state=read(inner/'summary.json')
    if state['status']!='complete_pending_api_recovery' or state['active_match'] is not None:
        raise ValueError('incomplete/failed job retained without release')
    if read(inner/'job.json')!=job or read(inner/'binding.json')!=spec['cpu_binding']:
        raise ValueError('inner execution binding changed')
    if state['completed_blocks']!=[g[0]['block_id'] for g in job['blocks']]:
        raise ValueError('incomplete block list')
    matches=0
    for i,group in enumerate(job['blocks'],1):
        r=read(inner/f'block_{i:03d}.json')
        if r['status']!='passed' or r['cards']!=group or not r['same_cpu'] or not r['initial_state_rng_equal'] or r['verification_python'][:2]!=[3,10]:
            raise ValueError('block verification missing/changed')
        for name,pin in r['evidence_sha256'].items():
            p=(inner/'matches'/name).resolve()
            if not p.is_relative_to((inner/'matches').resolve()) or sha(p)!=pin: raise ValueError('block raw mismatch')
        matches+=len(group)
        for card in group:
            projection=read(inner/'matches'/card['card_id']/'metrics.json')['projection_sha256']
            base=spec['cpu_binding']['c0_members']
            if projection['PoolOpponent']!=base: raise ValueError('fixed opponent weights/config changed')
            focal=projection['PoolFocal']
            expected=dict(base)
            if card['variant'] in ('A','B'):
                candidate=spec['cpu_binding']['trained'][card['variant']]
                expected['model.pth']=candidate['checkpoint']['sha256']
                import hashlib,json
                raw=(json.dumps(candidate['checkpoint'],sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
                expected['checkpoint.json']=hashlib.sha256(raw).hexdigest()
            if focal!=expected: raise ValueError('candidate projection differs outside model.pth')
    if state['native_verified_matches']!=matches: raise ValueError('match count mismatch')
    return dict(status='all_files_verified',job=job['job'],verified_matches=matches,
                binding_sha256=spec['cpu_binding']['binding_sha256'],stage_started_utc=state['stage_started_utc'])


def complete(root):
    root=Path(root);spec=read(root/'campaign.json');job=read(root/'job.json')
    save(root/'evidence_inventory.json',{str(p.relative_to(root)):sha(p) for p in root.rglob('*')
        if p.is_file() and p.name not in ('evidence_inventory.json','pool_receipt.json','complete.log')})
    report=verify(root,spec,job)
    if sum(p.stat().st_size for p in root.rglob('*') if p.is_file())+16384>job['output_lease_bytes']:
        raise ValueError('Notebook output exceeds allocated global lease')
    report.update(status='native_complete_pending_api_recovery',campaign_id=spec['campaign_id'],
                  inventory_sha256=sha(root/'evidence_inventory.json'),verification_python=list(sys.version_info[:3]))
    prior=read(root/'first_recovery.json')['verified_matches'] if job['requires'] else 0
    report['diagnostic_verified_full_matches']=report['verified_matches']+prior
    save(root/'pool_receipt.json',report)


def prerequisites(root,inputs):
    from artifacts import find_inputs
    root=Path(root);spec=read(root/'campaign.json');job=read(root/'job.json');gates=read(root/'recovery_gates.json')
    if set(gates)!={str(n) for n in job['requires']}: raise ValueError('first API recovery gate missing')
    for key,g in gates.items():
        found=[p for p in find_inputs(inputs,'pool_receipt.json') if sha(p)==g['receipt_sha256']]
        if len(found)!=1 or g['status']!='api_and_all_files_verified' or g['binding_sha256']!=spec['cpu_binding']['binding_sha256']:
            raise ValueError('predecessor recovered input missing/changed')
        oldroot=found[0].parent;receipt=read(found[0]);oldjob=spec['jobs'][int(key)-1]
        report=verify(oldroot,spec,oldjob)
        if g['stage_started_utc']!=report['stage_started_utc']: raise ValueError('predecessor clock changed')
        if receipt['inventory_sha256']!=sha(oldroot/'evidence_inventory.json') or receipt['verified_matches']!=report['verified_matches']:
            raise ValueError('predecessor receipt mismatch')
        save(root/'first_recovery.json',g)


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='complete': complete(Path(sys.argv[2]))
    elif mode=='prerequisites': prerequisites(Path(sys.argv[2]),sys.argv[3])
    else: raise ValueError(mode)
