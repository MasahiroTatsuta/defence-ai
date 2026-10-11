"""標準ライブラリだけで配布zipを検査。配布コードのimport/実行/展開はしない。"""
import argparse
import ast
import csv
import difflib
import hashlib
import io
import json
from collections import Counter
from pathlib import Path, PurePosixPath
import subprocess
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_wheel(new_bytes, old_path):
    with zipfile.ZipFile(io.BytesIO(new_bytes)) as new, zipfile.ZipFile(old_path) as old:
        new_files = {i.filename: sha(new.read(i)) for i in new.infolist() if not i.is_dir()}
        old_files = {i.filename: sha(old.read(i)) for i in old.infolist() if not i.is_dir()}
        changed = sorted(n for n in new_files.keys() & old_files.keys()
                         if new_files[n] != old_files[n])
        python_changes = []
        for n in changed:
            if not n.endswith('.py'):
                continue
            a, b = old.read(n).decode('utf-8-sig'), new.read(n).decode('utf-8-sig')
            kind = ('line_endings_only' if a.splitlines() == b.splitlines() else
                    'AST_equal' if ast.dump(ast.parse(a)) == ast.dump(ast.parse(b)) else
                    'AST_changed')
            python_changes.append(dict(path=n, kind=kind))
        return dict(old_sha256=file_sha(old_path), new_sha256=sha(new_bytes),
                    changed_members=changed, python_changes=python_changes,
                    added_members=sorted(new_files.keys() - old_files.keys()),
                    removed_members=sorted(old_files.keys() - new_files.keys()),
                    new_shared_libraries={n: h for n, h in new_files.items() if n.endswith('.so')})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', type=Path, required=True)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root, out = args.repo.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    tracked_status = subprocess.check_output(
        ['git', '-C', str(root), 'status', '--short', '--untracked-files=no'], text=True)
    rows, counts, wheels, syntax = [], Counter(), {}, Counter()
    syntax_exceptions = []
    with zipfile.ZipFile(args.zip) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        assert len(names) == len(set(names)), 'duplicate archive paths'
        for i in infos:
            relative = PurePosixPath(i.filename)
            assert not relative.is_absolute() and '..' not in relative.parts, 'unsafe archive path'
            if i.is_dir():
                continue
            data = archive.read(i)  # 全項目でzipfileのCRC検査も行う
            path = root / i.filename
            local_sha = file_sha(path) if path.is_file() else None
            new_sha = sha(data)
            status = 'absent' if local_sha is None else 'same' if local_sha == new_sha else 'changed'
            counts[status] += 1
            rows.append(dict(path=i.filename, bytes=i.file_size, crc32=f'{i.CRC:08x}',
                             new_sha256=new_sha, local_sha256=local_sha or '', status=status))
            if i.filename.endswith('.py'):
                ast.parse(data, filename=i.filename)
                syntax['python_AST_parsed'] += 1
            if i.filename.endswith('.json'):
                try:
                    json.loads(data)
                    syntax['JSON_parsed'] += 1
                except (ValueError, UnicodeError) as exc:
                    syntax_exceptions.append(dict(path=i.filename, bytes=len(data), error=str(exc)))
            if status == 'changed' and path.suffix in {'.py', '.cpp', '.h', '.json', '.yaml', '.dox', '.sh', '.yml'}:
                target = out / 'diffs' / (i.filename + '.diff')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(''.join(difflib.unified_diff(
                    path.read_text().splitlines(True), data.decode('utf-8').splitlines(True),
                    fromfile='current/' + i.filename, tofile='v1.1.0/' + i.filename)), encoding='utf-8')
            if i.filename.startswith('dist/linux/') and i.filename.endswith('.whl'):
                wheels[i.filename] = inspect_wheel(data, path)
        readme = archive.read('README.md').decode('utf-8')
        assert 'バージョン: 1.1.0' in readme
        patches = {}
        prefix = 'simulator/sample/scripts/R8Contest/HandyRLSample/'
        for name in ['main.py', 'handyrl/train.py', 'handyrl/batcher.py',
                     'configs/R8_contest_agent_ruler_reward_models.json']:
            n = prefix + name
            initial = subprocess.check_output(['git', '-C', str(root), 'show', '40531a8:' + n])
            patches[n] = dict(new_equals_initial_distribution=initial == archive.read(n),
                              current_differs_from_new=(root / n).read_bytes() != archive.read(n))
        metadata = dict(zip_path=str(args.zip.resolve()), zip_bytes=args.zip.stat().st_size,
                        zip_sha256=file_sha(args.zip), distribution_version='1.1.0',
                        inspected_head=head, tracked_status=tracked_status,
                        archive_entries=len(infos), files=len(rows),
                        uncompressed_bytes=sum(i.file_size for i in infos),
                        CRC_all_files_passed=True, comparison=dict(counts), syntax=dict(syntax),
                        syntax_exceptions=syntax_exceptions,
                        changed_paths=[r['path'] for r in rows if r['status'] == 'changed'],
                        wheels=wheels, local_patch_checks=patches,
                        README_sha256=sha(archive.read('README.md')),
                        linux_requirements=archive.read('dist/linux/requirements.txt').decode(),
                        note='現行の独自修正済み展開物との比較。旧配布zipとの全量比較ではない。absentは追加の証明ではない。')
    with (out / 'inventory.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / 'manifest.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: metadata[k] for k in ['zip_sha256', 'archive_entries', 'files',
                     'comparison', 'syntax', 'CRC_all_files_passed']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
