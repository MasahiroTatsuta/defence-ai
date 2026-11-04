"""audit.pyをimportせず全CSV/SHA/CRC・更新wheel RECORD・保持枠を再検査。"""
import ast
import base64
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    manifest = json.loads((HERE / 'manifest.json').read_bytes())
    a, b = ROOT / manifest['old_zip']['path'], ROOT / manifest['new_zip']['path']
    assert digest(a.read_bytes()) == manifest['old_zip']['sha256']
    assert digest(b.read_bytes()) == manifest['new_zip']['sha256']
    assert b.read_bytes() == Path(manifest['new_zip']['download']).read_bytes()
    rows = list(csv.DictReader((HERE / 'inventory.csv').open()))
    assert len(rows) == len({row['path'] for row in rows}) == manifest['files_new'] == 7187
    wheel_records = {}
    with zipfile.ZipFile(a) as old, zipfile.ZipFile(b) as new:
        old_names = {i.filename for i in old.infolist() if not i.is_dir()}
        new_names = {i.filename for i in new.infolist() if not i.is_dir()}
        assert old_names == new_names == {row['path'] for row in rows}
        counts = Counter()
        for row in rows:
            before, after = old.read(row['path']), new.read(row['path'])
            assert digest(before) == row['old_sha256'] and len(before) == int(row['old_bytes'])
            assert digest(after) == row['new_sha256'] and len(after) == int(row['new_bytes'])
            status = 'same' if before == after else 'changed'
            assert status == row['status']
            counts[status] += 1
            if status == 'changed' and row['path'].endswith('.whl'):
                with zipfile.ZipFile(io.BytesIO(after)) as wheel:
                    record = next(name for name in wheel.namelist() if name.endswith('.dist-info/RECORD'))
                    checked = 0
                    for name, hash_pin, size in csv.reader(io.StringIO(wheel.read(record).decode())):
                        if not hash_pin:
                            assert name == record
                            continue
                        raw = wheel.read(name)
                        algorithm, expected = hash_pin.split('=', 1)
                        assert algorithm == 'sha256'
                        actual = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip('=')
                        assert actual == expected and len(raw) == int(size)
                        checked += 1
                    wheel_records[row['path']] = checked
        assert dict(counts) == manifest['comparison'] == {'same': 7173, 'changed': 14}
        assert old.read('dist/linux/requirements.txt') == new.read('dist/linux/requirements.txt')
    for row in rows:
        local = ROOT / row['path']
        if row['current_repo_sha256']:
            assert digest(local.read_bytes()) == row['current_repo_sha256'], 'working source changed during audit'
    allocation = json.loads((HERE / 'retention_allocation.json').read_bytes())
    live = ROOT / 'experiments/2026-11-02_pmix-live-backend'
    assert digest((live / 'budget.json').read_bytes()) == allocation['unchanged_live_budget_sha256']
    assert digest((ROOT / 'experiments/2026-11-04_pmix-cpu-plan/full_future_budget.json').read_bytes()) == allocation['unchanged_cpu_full_budget_sha256']
    main_bytes = sum(p.stat().st_size for root in (live / 'runs').glob('main_*') for p in root.rglob('*') if p.is_file())
    assert main_bytes <= allocation['completed_main_continuing_cap_bytes']
    audit_bytes = sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file())
    assert 2*b.stat().st_size + audit_bytes + 8*1024**2 <= allocation['v120_two_archive_copies_and_audit_cap_bytes']
    usage = json.loads((HERE / 'agent_usage.json').read_bytes())
    publication = ROOT / 'experiments/2026-11-04_pmix-cpu-plan/publication/completion.json'
    assert digest(publication.read_bytes()) == usage['publication_receipt_sha256']
    candidate_manifest = Path(json.loads(publication.read_bytes())['manifest_file'])
    assert digest(candidate_manifest.read_bytes()) == usage['candidate_manifest_sha256']
    for role, pin in usage['arms'].items():
        candidate = candidate_manifest.parent / (role+'.zip')
        assert digest(candidate.read_bytes()) == pin['zip_sha256']
        with zipfile.ZipFile(candidate) as archive:
            code = archive.read('R8ContestPyAgentSample01.py')
            assert digest(code) == pin['agent_code_sha256']
            assert b'parent.setFlightControllerMode("fromDirAndVel")' in code
            assert b'allIRST.sort(key=lambda x: x[1])' in code
            config = json.loads(archive.read('agent_config.json'))
            for key in ('maxEnemy2DNum', 'use_altitude_command', 'pitchTable', 'use_virtual_simulator'):
                assert config[key] == pin[key]
            calls = []
            for name in archive.namelist():
                if name.endswith('.py'):
                    for node in ast.walk(ast.parse(archive.read(name))):
                        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ('getCRS', 'getCRSes'):
                            calls.append(dict(member=name, line=node.lineno, call=node.func.attr))
            assert calls == pin['forbidden_coordinate_getter_direct_calls'] == []
    report = dict(status='passed_static_only', archive_files_verified=7187,
                  changed_files=14, nested_updated_wheels_verified=len(wheel_records),
                  updated_wheel_RECORD_entries_checked=wheel_records,
                  downloads_and_repo_zip_exact_bytes_equal=True, all_outer_CRC_and_SHA_passed=True,
                  all_current_audited_repo_files_unchanged=True, linux_requirements_unchanged=True,
                  active_pipeline_budgets_unchanged=True, reallocation_within_settled_main_reservation=True,
                  audit_bytes=audit_bytes, native_execution=False, runtime_compatibility_verified=False)
    (HERE / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
