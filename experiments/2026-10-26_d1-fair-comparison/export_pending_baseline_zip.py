"""D1の結論を保留したまま、既検証の固定R0を同一bytesで出力する。"""
import ast
import hashlib
import shutil
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from common import HERE, ROOT, read, save, sha, stamp


def main():
    import launch
    from audit import inventory
    from recover import codes
    state = read(HERE/'state.json')
    assert state['active_attempts'] and not state['errors']
    assert not (HERE/'main_gate.json').exists()
    old = ROOT/'experiments/2026-10-22_r0-final-zip'
    proof = read(old/'completion.json')
    assert proof['status'] == 'submission_zip_offline_verified'
    assert proof['verified_matches'] == 7 and proof['canonical_match_errors'] == 0
    assert proof['all_required_functions_actual_policy_verified']
    assert proof['actual_zip_bytes_equal_local_desktop_and_after_matches']
    audited = []
    for item in proof['canonical']:
        a = old/item['attempt']
        arc = a/'job01/recovered'
        inv = inventory(arc)
        r = read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json') == item['report_sha256']
        assert r['submission_zip_offline_verified_for_assigned_cards']
        assert r['zip_sha256'] == proof['package']['zip_sha256']
        assert codes(read(arc/'notebook.ipynb')) == codes(read(a/'notebook.ipynb'))
        launch.metadata_matches(read(arc/'metadata.json'), read(a/'spec.json'), read(a/'release.json'))
        audited.append(dict(attempt=str(a.relative_to(ROOT)), verified_matches=item['verified_matches'],
                            raw_files=len(inv), inventory_sha256=sha(arc/'inventory.json'),
                            report_sha256=sha(a/'job01/recovery_report.json')))
    source = ROOT/'submissions/learnerr0_e30_20261024_ready.zip'
    pin = proof['package']
    assert sha(source) == pin['zip_sha256']
    with zipfile.ZipFile(source) as archive:
        names = archive.namelist()
        assert archive.testzip() is None and len(names) == len(set(names)) == 13
        assert all(Path(n).name == n for n in names)
        assert {n: hashlib.sha256(archive.read(n)).hexdigest() for n in names} == pin['files_sha256']
        functions = {n.name for n in ast.parse(archive.read('__init__.py'), feature_version=(3, 10)).body
                     if isinstance(n, ast.FunctionDef)}
        assert {'getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'} <= functions
        for name in names:
            if name.endswith('.py'):
                ast.parse(archive.read(name), feature_version=(3, 10))
    date = (datetime.now(timezone.utc)+timedelta(hours=9)).strftime('%Y%m%d')
    destination = ROOT/'submissions'/f'learnerr0_e30_{date}_ready.zip'
    desktop = Path.home()/'Desktop'/destination.name
    ledger = read(HERE/'lease_adjustments.json')
    key = 'pending_baseline_zip_extra_reserved_bytes'
    extra = 2*source.stat().st_size+2*1024**2
    if key not in ledger:
        candidate = dict(ledger, future_reserved_bytes=ledger['future_reserved_bytes']+extra, **{key: extra})
        from resources import reserve
        assert reserve(read(HERE/'campaign.json'), state, candidate)['fits']
        save(HERE/'lease_adjustments.json', candidate)
    else:
        assert ledger[key] == extra
    reservation = launch.resource(read(HERE/'campaign.json'), state)
    assert reservation['fits']
    for path in (destination, desktop):
        if path.exists():
            assert sha(path) == pin['zip_sha256']
        else:
            shutil.copy2(source, path)
    assert sha(destination) == sha(desktop) == pin['zip_sha256']
    assert destination.stat().st_size < 64_000_000
    save(HERE/'baseline_export_state.json', state)
    save(HERE/'zip_readiness_pending.json', dict(
        status='verified_fixed_R0_zip_exported_D1_comparison_pending', completed_utc=stamp(),
        package=dict(name=destination.name, path=str(destination.relative_to(ROOT)), desktop_path=str(desktop),
                     zip_sha256=sha(destination), zip_bytes=destination.stat().st_size,
                     files_sha256=pin['files_sha256']),
        actual_zip_cpu_offline_seven_reaudited=True, new_zip_validation_matches_run=0,
        reused_due_to_identical_zip_bytes=True, prior_zip_completion_sha256=sha(old/'completion.json'),
        prior_zip_audits=audited, crc_flat13_all_sha_four_functions_python310_checked=True,
        campaign_state_snapshot_sha256=sha(HERE/'baseline_export_state.json'),
        full_future_and_new_zip_reservation=reservation, extra_zip_and_receipt_reserved_bytes=extra,
        D1_comparison_complete=False, D1_verdict='pending', D1_adopted=False,
        current_active_attempts=state['active_attempts'], running_or_recovery_pending=len(state['active_attempts']),
        all_monitor_pids_exited=False, policy_or_weights_changed=False,
        new_training_runs=0, new_gpu_runs=0, local_ml_ray_runs=0, competition_submission=False,
        public_zip_identity_verified=False, known_environment_metadata_conflicts_preserved=2))
    print(dict(zip=str(destination), desktop=str(desktop), bytes=destination.stat().st_size,
               sha256=sha(destination), D1_verdict='pending'))


if __name__ == '__main__':
    main()
