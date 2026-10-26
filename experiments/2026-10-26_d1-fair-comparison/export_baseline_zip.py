"""D1が事前ゲートを通らない場合、既検証の固定R0を同一bytesで出力。"""
import ast,hashlib,shutil,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def main():
    outcome=read(HERE/'completion.json')
    assert outcome['status'] in ('stopped_at_prespecified_gate_no_D1_adoption','stopped_resource_or_deadline_no_performance_verdict') and outcome['all_monitor_pids_exited']
    old=ROOT/'experiments/2026-10-22_r0-final-zip';proof=read(old/'completion.json');assert proof['status']=='submission_zip_offline_verified'
    assert proof['verified_matches']==7 and proof['canonical_match_errors']==0 and proof['all_required_functions_actual_policy_verified'] and proof['actual_zip_bytes_equal_local_desktop_and_after_matches']
    from audit import inventory
    from recover import codes
    import launch
    audited=[]
    for item in proof['canonical']:
        a=old/item['attempt'];arc=a/'job01/recovered';inv=inventory(arc);r=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==item['report_sha256'] and r['submission_zip_offline_verified_for_assigned_cards'] and r['zip_sha256']==proof['package']['zip_sha256']
        assert codes(read(arc/'notebook.ipynb'))==codes(read(a/'notebook.ipynb'))
        launch.metadata_matches(read(arc/'metadata.json'),read(a/'spec.json'),read(a/'release.json'))
        audited.append(dict(attempt=str(a.relative_to(ROOT)),verified_matches=item['verified_matches'],raw_files=len(inv),inventory_sha256=sha(arc/'inventory.json'),report_sha256=sha(a/'job01/recovery_report.json')))
    source=ROOT/'submissions/learnerr0_e30_20261024_ready.zip';pin=proof['package'];assert sha(source)==pin['zip_sha256']
    with zipfile.ZipFile(source) as archive:
        assert archive.testzip() is None and len(archive.namelist())==len(set(archive.namelist()))==13
        assert all(Path(n).name==n for n in archive.namelist())
        assert {n:hashlib.sha256(archive.read(n)).hexdigest() for n in archive.namelist()}==pin['files_sha256']
        functions={n.name for n in ast.parse(archive.read('__init__.py'),feature_version=(3,10)).body if isinstance(n,ast.FunctionDef)}
        assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<=functions
        for name in archive.namelist():
            if name.endswith('.py'):ast.parse(archive.read(name),feature_version=(3,10))
    date=(datetime.now(timezone.utc)+timedelta(hours=9)).strftime('%Y%m%d')
    destination=ROOT/'submissions'/f'learnerr0_e30_{date}_ready.zip';desktop=Path.home()/'Desktop'/destination.name
    for path in (destination,desktop):
        if path.exists():assert sha(path)==pin['zip_sha256']
        else:shutil.copy2(source,path)
    assert sha(destination)==sha(desktop)==pin['zip_sha256'] and destination.stat().st_size<64_000_000
    total=outcome['all_retained_with_current_protocol_and_receipt_allowance_bytes']+2*destination.stat().st_size
    assert total<=outcome['cap_bytes']
    save(HERE/'zip_readiness.json',dict(status='verified_fixed_R0_zip_exported_D1_not_adopted',completed_utc=stamp(),
        reason=outcome['stop_reason'],package=dict(name=destination.name,path=str(destination.relative_to(ROOT)),desktop_path=str(desktop),zip_sha256=sha(destination),zip_bytes=destination.stat().st_size,files_sha256=pin['files_sha256']),
        actual_zip_cpu_offline_seven_reaudited=True,new_zip_validation_matches_run=0,reused_due_to_identical_zip_bytes=True,
        prior_zip_completion_sha256=sha(old/'completion.json'),prior_zip_audits=audited,required_four_functions_static_checked=True,
        crc_flat13_all_sha_local_desktop_equal=True,exploration_completion_sha256=sha(HERE/'completion.json'),
        all_retained_with_new_zip_copies_bytes=total,cap_bytes=outcome['cap_bytes'],D1_adopted=False,policy_or_weights_changed=False,
        new_training_runs=0,new_gpu_runs=0,local_ml_ray_runs=0,competition_submission=False,
        all_monitor_pids_exited=True,known_environment_metadata_conflicts_preserved=2,public_zip_identity_verified=False))
    print(dict(zip=str(destination),bytes=destination.stat().st_size,sha256=sha(destination),desktop=str(desktop)))


if __name__=='__main__':main()
