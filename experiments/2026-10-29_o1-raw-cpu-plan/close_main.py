"""raw本学習の確定票からだけθを公開し、全旧原票と後続予算を保持。"""
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp

def close():
    main=ROOT/'experiments/2026-10-29_o1-raw-main'
    done=read(main/'completion.json');gate=read(main/'main_gate.json')
    assert done['status']=='raw_main_all_originals_verified' and done['accepted_main_pairs']==1
    assert done['all_gpu_reservations_released'] and done['reported_gpu_usage_seconds']<=46800
    assert gate['status']=='all_o1_raw_main_api_outputs_verified'
    native=[p for p in (main/'runs').glob('*/job01/recovered/files/*/native_verification.json') if sha(p)==gate['native_verification_sha256']]
    assert len(native)==1;native=native[0];v=read(native)
    assert v['status']=='passed' and v['mode']=='main' and set(v['arms'])=={'Ctrain','O1_raw'}
    for arm in v['arms']:
        a=gate['arms'][arm];assert a['normal_shutdown'] and a['elapsed_seconds']>=10800 and a['completed_matches']>=16 and a['optimizer_updates']>=1000 and a['epoch']>=3 and a['strict_cpu_load']
        assert sha(native.parent/v['arms'][arm]['checkpoint'])==a['checkpoint_sha256']==v['arms'][arm]['checkpoint_sha256']
    roots=[ROOT/'experiments'/n for n in ('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry','2026-10-28_o1-gpu-target-retry','2026-10-28_o1-gpu-recheck','2026-10-28_o1-gpu-recheck-dataset','2026-10-29_o1-main','2026-10-29_o1-raw-live','2026-10-29_o1-raw-live-v2','2026-10-29_o1-raw-live-v3','2026-10-29_o1-raw-live-v4','2026-10-29_o1-raw-main')]
    originals=[]
    for root in roots:
        for p in sorted((root/'runs').glob('*/job01/recovered/inventory.json')):
            inv=read(p);arc=p.parent
            assert {str(f.relative_to(arc)) for f in arc.rglob('*') if f.is_file() and f!=p}==set(inv)
            for name,pin in inv.items():assert sha(arc/name)==pin['sha256'] and (arc/name).stat().st_size==pin['bytes']
            assert read(arc/'status.json')['status'] in ('complete','error','cancelAcknowledged')
            originals.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p),raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values())))
    proof=dict(status='all_main_originals_verified',kernel_ref=gate['kernel_ref'],native_root=str(native.parent.resolve()),native_verification_sha256=sha(native),archive_inventory_sha256=gate['api_inventory_sha256'],arms=v['arms'],main_gate_sha256=sha(main/'main_gate.json'),teacher_contract=gate['teacher_contract'],source_archive_sha256=gate['source_archive_sha256'])
    save(HERE/'main_proof.json',proof)
    save(HERE/'all_gpu_settlement.json',dict(status='all_gpu_originals_settled',reported_gpu_usage_seconds=done['reported_gpu_usage_seconds'],old_spending_not_reset=True,study_cap_seconds=46800,raw=originals,settlement_sha256=sha(main/'settled_budget.json'),at=stamp()))
    proposal=read(ROOT/'experiments/2026-10-29_o1-restart-review/budget_proposal.json')
    comps={k:v for k,v in proposal['all_existing_non_gpu_components_retained'].items() if not k.startswith('gpu_')}
    assert comps['new_inventory_and_protocol_metadata']==128*1024**2
    comps['new_inventory_and_protocol_metadata']=256*1024**2
    comps.update(retained_old_gpu_originals_and_transfer=proposal['retained_gpu_source_api_bytes_and_transfer'],raw_source_and_smoke_api_retention=(32+256)*1024**2,raw_main_api_retention=1024**3,raw_inspection_retry_retention=256*1024**2,public_review_and_interim_rule_audit_addenda=2*1024**2)
    total=sum(comps.values());assert total<=10*1024**3
    full=dict(status='all_gpu_recovered_full_future_reserved',components=comps,total_reserved_bytes=total,cap_bytes=10*1024**3,gpu_study_cap_seconds=46800,all_prior_gpu_failed_originals_retained=True,all_gpu_settlement_sha256=sha(HERE/'all_gpu_settlement.json'),main_proof_sha256=sha(HERE/'main_proof.json'),gpu_components_still_reserved_at_full_original_caps=True,metadata_reallocation='128 -> 256 MiB within unchanged 10 GiB; native/host copies and all future job notebooks included',launch_ready=False)
    save(HERE/'full_future_budget.json',full)
    return dict(status=proof['status'],kernel_ref=proof['kernel_ref'],total_reserved_bytes=total)

if __name__=='__main__':print(close())
