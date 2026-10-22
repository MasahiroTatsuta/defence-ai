"""全API原本・保存4セル・環境と実2戦をstdlibのみで再検査。"""
import json,subprocess,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from recover import codes


def inventory(archive):
    archive=Path(archive);inv=read(archive/'inventory.json')
    assert set(inv)=={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    for name,pin in inv.items():
        p=(archive/name).resolve();assert p.is_relative_to(archive.resolve()) and p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256']
    return inv


def verify(attempt):
    import launch
    attempt=Path(attempt);archive=attempt/'job01/recovered';spec=read(attempt/'spec.json');job=read(attempt/'job.json')
    meta=read(archive/'metadata.json');launch.metadata_matches(meta,spec,read(attempt/'release.json'))
    assert read(archive/'status.json')['status']=='complete'
    assert codes(read(archive/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    inv=inventory(archive)
    assert {'files/'+(r.get('fileName') or r['fileNameNullable']) for r in read(archive/'output-list.json')}=={n for n in inv if n.startswith('files/')}
    root,=(archive/'files').iterdir();assert root.name.startswith(job['run_prefix'])
    assert read(root/'environment.json')==spec['bundle_environment']
    assert read(root/'campaign.json')==spec and read(root/'job.json')==job
    assert read(root/'allocation.json')==read(attempt/'release.json')['allocation']
    for n,pin in spec['implementation_files'].items():assert sha(root/'implementation'/n)==pin,n
    for n,pin in spec['helpers_sha256'].items():assert sha(root/'helpers'/n)==pin,n
    receipt=read(root/'native_receipt.json');assert receipt['verified_matches']==6 and receipt['verified_pairs']==3 and receipt['performance_samples_added']==0
    assert receipt['inventory_sha256']==sha(root/'evidence_inventory.json')
    for n,pin in read(root/'evidence_inventory.json').items():
        p=root/n;assert p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'],n
    inheritance=spec['first_pair_inheritance'];translated=read(root/'first_recovery.json')
    for key,value in inheritance['report'].items():
        if key not in ('run_root','saved_version_audit_file'):assert translated[key]==value
    assert sha(root/'first_gate/saved_version_audit.json')==inheritance['report']['saved_version_audit_sha256']
    first=read(root/'first_inheritance.json')
    assert first['kernel_ref']==inheritance['report']['kernel_ref'] and first['source_completion_sha256']==inheritance['completion_sha256'] and first['source_report_sha256']==inheritance['report_sha256'] and first['source_native_receipt_sha256']==inheritance['native_receipt_sha256'] and first['path_translation_only']
    plan=read(root/'implementation/plan.json');cards=plan['cards'][2:]
    native=read(root/'run/state.json')
    assert native['stage']=='remaining' and native['status']=='complete_pending_api_recovery' and native['native_completed_matches']==6 and native['failure'] is None
    assert set(p.name for p in (root/'run').iterdir() if p.is_dir())==set(c['card_id'] for c in cards)
    report=attempt/'independent_neutrality.json'
    if any(attempt.glob('independent_neutrality*')):
        # 過去レポートを上書きせず、再検査時は別名へ。
        import time
        report=attempt/('independent_neutrality_'+str(time.time_ns())+'.json')
    pairs=[]
    for left,right in zip(cards[::2],cards[1::2]):
        pair_file=report.with_name(report.stem+'_'+left['block_id']+'.json')
        command=[sys.executable,'-B',str(root/'implementation/verify_neutrality.py'),'--baseline',str(root/'run'/left['card_id']),'--detail',str(root/'run'/right['card_id']),'--out',str(pair_file)]
        completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
        save(pair_file.with_suffix('.process.json'),dict(returncode=completed.returncode,stdout=completed.stdout,stderr=completed.stderr))
        if completed.returncode:raise ValueError('independent audit failed: '+completed.stderr[-4000:])
        neutral=read(pair_file);assert neutral['status']=='passed' and neutral['nn_behavior_tolerance']==0
        assert neutral==read(root/'run'/(left['block_id']+'_neutrality.json'))
        pairs.append(dict(block_id=left['block_id'],file=str(pair_file.resolve()),sha256=sha(pair_file)))
    save(report,dict(status='passed',verified_matches=6,verified_pairs=3,nn_behavior_tolerance=0,reports=pairs,performance_samples_added=0))
    saved=attempt/'saved_version_audit.json'
    value=dict(status='passed',kaggle_saved_version_metadata_verified=True,plan_sha256=spec['detail_plan_sha256'],build_manifest_sha256=spec['detail_build_sha256'],kernel_ref=meta['ref'],version=1,cpu_only=True,internet_enabled=False,raw_inventory_sha256=sha(root/'run/inventory.json'),archive_inventory_sha256=sha(archive/'inventory.json'),notebook_sha256=sha(archive/'notebook.ipynb'))
    if saved.exists():assert read(saved)==value
    else:save(saved,value)
    return dict(status='api_and_all_files_verified',role='mission_remaining_recovery',kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,verified_matches=6,verified_pairs=3,performance_samples_added=0,observer_neutral=True,
        plan_sha256=spec['detail_plan_sha256'],build_manifest_sha256=spec['detail_build_sha256'],run_root=str((root/'run').resolve()),
        raw_inventory_sha256=sha(root/'run/inventory.json'),archive_inventory_sha256=sha(archive/'inventory.json'),saved_version_audit_file=str(saved.resolve()),saved_version_audit_sha256=sha(saved),
        independent_audit_file=str(report.resolve()),independent_audit_sha256=sha(report),raw_files=len(inv),output_bytes=sum(v['bytes'] for v in inv.values()))
