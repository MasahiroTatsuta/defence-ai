"""配布ZIP同士を全CRC/SHA比較。配布コードのimport、展開、依存更新は行わない。"""
import ast
import csv
import difflib
import hashlib
import io
import json
import shutil
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOWNLOAD = Path.home() / 'Downloads/simulator_dist_v120.zip'
OLD = ROOT / 'zip_data/simulator_dist_v1.1.0.zip'
NEW = ROOT / 'zip_data/simulator_dist_v1.2.0.zip'


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024**2), b''):
            value.update(chunk)
    return value.hexdigest()


def index(archive):
    infos = archive.infolist()
    assert len({info.filename for info in infos}) == len(infos)
    result = {}
    for info in infos:
        path = PurePosixPath(info.filename)
        assert not path.is_absolute() and '..' not in path.parts and '\\' not in info.filename
        if info.is_dir():
            continue
        value = hashlib.sha256()
        with archive.open(info) as stream:
            for chunk in iter(lambda: stream.read(1024**2), b''):
                value.update(chunk)
        result[info.filename] = dict(sha256=value.hexdigest(), bytes=info.file_size, crc32=f'{info.CRC:08x}')
    return result


def wheel(old_bytes, new_bytes):
    with zipfile.ZipFile(io.BytesIO(old_bytes)) as old, zipfile.ZipFile(io.BytesIO(new_bytes)) as new:
        a, b = index(old), index(new)
        changed = sorted(name for name in a.keys() & b.keys() if a[name]['sha256'] != b[name]['sha256'])
        python_changes = []
        for name in changed:
            if name.endswith('.py'):
                before, after = old.read(name).decode('utf-8-sig'), new.read(name).decode('utf-8-sig')
                python_changes.append(dict(path=name, AST_equal=ast.dump(ast.parse(before)) == ast.dump(ast.parse(after))))
        return dict(files_old=len(a), files_new=len(b), CRC_all_members_passed=True,
                    changed_members=changed, added_members=sorted(b.keys()-a.keys()),
                    removed_members=sorted(a.keys()-b.keys()), python_changes=python_changes,
                    new_native_sha256={name: b[name]['sha256'] for name in b if name.endswith(('.so', '.dylib'))},
                    metadata={name: new.read(name).decode('utf-8') for name in b if name.endswith('.dist-info/METADATA')})


def reserve():
    live = ROOT / 'experiments/2026-11-02_pmix-live-backend'
    completion = live / 'main_completion.json'
    assert json.loads(completion.read_bytes())['status'] == 'main_recovered_verified_and_settled'
    old_budget = ROOT / 'experiments/2026-11-02_pmix-audit/budget.json'
    inherited = json.loads(old_budget.read_bytes())['new_components_bytes']['new_main_originals']
    assert inherited == 1024**3
    main_size = sum(p.stat().st_size for root in (live / 'runs').glob('main_*')
                    for p in root.rglob('*') if p.is_file())
    assert main_size <= 256*1024**2
    # Downloads原本とrepo保存の2コピー、全監査出力も保守512MiB内。
    assert 2*DOWNLOAD.stat().st_size + 16*1024**2 <= 512*1024**2
    budget = json.loads((live / 'budget.json').read_bytes())
    proof = dict(status='reallocated_inside_completed_main_reservation',
                 inherited_main_reservation_bytes=inherited,
                 completed_main_retained_bytes_at_audit=main_size,
                 completed_main_continuing_cap_bytes=256*1024**2,
                 v120_two_archive_copies_and_audit_cap_bytes=512*1024**2,
                 unreallocated_safety_bytes=256*1024**2,
                 main_completion_sha256=sha(completion),
                 original_main_budget_sha256=sha(old_budget),
                 unchanged_live_budget_sha256=sha(live / 'budget.json'),
                 unchanged_cpu_full_budget_sha256=sha(ROOT / 'experiments/2026-11-04_pmix-cpu-plan/full_future_budget.json'),
                 total_reserved_bytes_unchanged=budget['total_reserved_bytes'],
                 retention_cap_bytes=budget['retention_cap_bytes'],
                 old_originals_deleted=False, GPU_and_CPU_conditions_changed=False)
    assert sum(proof[k] for k in ('completed_main_continuing_cap_bytes',
           'v120_two_archive_copies_and_audit_cap_bytes', 'unreallocated_safety_bytes')) == inherited
    (HERE / 'retention_allocation.json').write_text(json.dumps(proof, ensure_ascii=False, indent=2)+'\n')


def main():
    reserve()
    if NEW.exists():
        assert sha(NEW) == sha(DOWNLOAD), 'refuse overwrite of retained distribution'
    else:
        shutil.copy2(DOWNLOAD, NEW)
    assert sha(NEW) == sha(DOWNLOAD)
    with zipfile.ZipFile(OLD) as old, zipfile.ZipFile(NEW) as new:
        a, b = index(old), index(new)
        assert 'バージョン: 1.2.0' in new.read('README.md').decode('utf-8')
        assert 'バージョン: 1.1.0' in old.read('README.md').decode('utf-8')
        names = sorted(a.keys() | b.keys())
        rows, wheels = [], {}
        for name in names:
            before, after = a.get(name), b.get(name)
            status = 'added' if before is None else 'removed' if after is None else 'same' if before['sha256'] == after['sha256'] else 'changed'
            current = ROOT / name
            current_sha = sha(current) if current.is_file() else None
            rows.append(dict(path=name, status=status, old_sha256=before['sha256'] if before else '',
                             new_sha256=after['sha256'] if after else '',
                             old_bytes=before['bytes'] if before else '', new_bytes=after['bytes'] if after else '',
                             current_repo_sha256=current_sha or ''))
            if status == 'changed' and Path(name).suffix in ('.md', '.cpp', '.h', '.py', '.json', '.txt', '.yaml'):
                target = HERE / 'diffs' / (name+'.diff')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(''.join(difflib.unified_diff(old.read(name).decode('utf-8').splitlines(True),
                                      new.read(name).decode('utf-8').splitlines(True),
                                      fromfile='v1.1.0/'+name, tofile='v1.2.0/'+name)))
            if name.startswith('dist/') and name.endswith('.whl'):
                item = dict(status=status, old_sha256=before['sha256'], new_sha256=after['sha256'])
                if status == 'changed':
                    item.update(wheel(old.read(name), new.read(name)))
                wheels[name] = item
        evidence = HERE / 'evidence'
        evidence.mkdir(exist_ok=True)
        (evidence / 'README_v1.2.0.md').write_bytes(new.read('README.md'))
        (evidence / 'linux_requirements_v1.2.0.txt').write_bytes(new.read('dist/linux/requirements.txt'))
        result = dict(status='static_archive_comparison_passed_not_runtime_validated',
                      old_zip=dict(path=str(OLD.relative_to(ROOT)), bytes=OLD.stat().st_size, sha256=sha(OLD)),
                      new_zip=dict(path=str(NEW.relative_to(ROOT)), download=str(DOWNLOAD), bytes=NEW.stat().st_size, sha256=sha(NEW)),
                      files_old=len(a), files_new=len(b), archive_entries=len(new.infolist()),
                      uncompressed_bytes=sum(i.file_size for i in new.infolist()),
                      all_old_and_new_CRC_passed=True, comparison=dict(Counter(row['status'] for row in rows)),
                      changed_paths=[row['path'] for row in rows if row['status']=='changed'],
                      added_paths=sorted(b.keys()-a.keys()), removed_paths=sorted(a.keys()-b.keys()),
                      linux_requirements_identical=old.read('dist/linux/requirements.txt')==new.read('dist/linux/requirements.txt'),
                      wheels=wheels, current_repo_files_modified=False, local_native_execution=False,
                      active_kaggle_inputs_changed=False, server_distribution_version_verified=False)
    with (HERE / 'inventory.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (HERE / 'manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({key: result[key] for key in ('status', 'files_old', 'files_new', 'comparison', 'new_zip')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
