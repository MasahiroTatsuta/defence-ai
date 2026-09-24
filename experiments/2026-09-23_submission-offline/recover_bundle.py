"""defence-ai4保存版2の準備成功原本を照合。Linux環境はローカルで実行しない。"""
import ast
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import sys
import tarfile

from artifacts import check_zip, read, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def codes(nb):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type'] == 'code']


def inspect_tar(path, system):
    names, binary_hashes, cfg = set(), {}, None
    size = 0
    # 展開せず全gzipデータを読み、CRCとtar内パス・リンクを検査する。
    with gzip.open(path, 'rb') as stream:
        with tarfile.open(fileobj=stream, mode='r|') as archive:
            for member in archive:
                name = PurePosixPath(member.name)
                assert member.name not in names
                names.add(member.name)
                assert not name.is_absolute() and '..' not in name.parts
                assert name.parts[0] == 'defence_submission_venv310'
                assert member.isfile() or member.isdir() or member.issym() or member.islnk()
                size += member.size
                if member.issym() or member.islnk():
                    assert not PurePosixPath(member.linkname).is_absolute()
                    target = posixpath.normpath(posixpath.join(str(name.parent), member.linkname)
                        if member.issym() else member.linkname)
                    assert PurePosixPath(target).parts[0] == 'defence_submission_venv310'
                if str(name) in ('defence_submission_venv310/bin/python',
                                 'defence_submission_venv310/bin/python3',
                                 'defence_submission_venv310/bin/python3.10'):
                    assert member.isfile()
                    h = hashlib.sha256()
                    with archive.extractfile(member) as f:
                        for chunk in iter(lambda: f.read(1024*1024), b''):
                            h.update(chunk)
                    binary_hashes[str(name)] = h.hexdigest()
                if str(name) == 'defence_submission_venv310/pyvenv.cfg':
                    cfg = archive.extractfile(member).read().decode()
            while stream.read(1024*1024):
                pass
    assert len(binary_hashes) == 3 and set(binary_hashes.values()) == {system['python310_sha256']}
    assert cfg and 'version_info = 3.10.' in cfg
    return dict(members=len(names), uncompressed_file_bytes=size, python_sha256=binary_hashes,
                pyvenv_cfg=cfg, gzip_crc_checked=True, extracted=False, executed=False)


def main(source, listing, runtime):
    raw, = (source/'files').glob('submission_bundle_*')
    meta, summary = read(source/'kernel-metadata.json'), read(raw/'summary.json')
    bundle = raw/'submission_runtime_bundle'
    manifest, spec = read(bundle/'bundle_manifest.json'), read(HERE/'manifest.json')
    assert meta['ref'] == 'masahirotatsuta/defence-ai4' and meta['currentVersionNumber'] == 2
    assert meta['enableGpu'] is False and meta['enableInternet'] is True
    assert meta['kernelDataSources'] == ['masahirotatsuta/defence-ai3']
    assert meta['datasetDataSources'] == ['masahirotatsuta/asrc-simulator-dist']
    assert summary['status'] == 'bundle_ready' and summary['matches'] == []
    assert summary['planned_matches'] == summary['error_matches'] == 0 and summary['active_match'] is None
    assert manifest['status'] == 'ready_for_offline_check'
    assert summary['source_run'] == manifest['source_run'] == spec['source_run']
    assert codes(read(source/'defence-ai4.ipynb')) == codes(read(ROOT/'kaggle_nb/notebooks/submission_runtime_prepare.ipynb'))
    assert manifest['files'] == spec['bundle_files']
    for name, expected in manifest['files'].items():
        assert sha(bundle/name) == expected, name
    for name, expected in spec['base_files'].items():
        assert sha(raw/'payload'/name) == expected, name
    for name, expected in spec['agent_files'].items():
        assert sha(raw/'payload/eval/SubmissionAgent'/name) == expected, name
    first = next(c for c in read(source/'defence-ai4.ipynb')['cells'] if c['cell_type'] == 'code')
    for node in ast.parse(''.join(first['source'])).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'HELPER_FILES' for t in node.targets):
            helpers = ast.literal_eval(node.value)
    for name, content in helpers.items():
        assert (raw/'helpers'/name).read_bytes() == content.encode(), name
    zip_paths = [raw/spec['zip_name'], bundle/spec['zip_name']]
    for path in zip_paths + [ROOT/'submissions'/spec['zip_name']]:
        check_zip(path, spec['agent_files'], spec['zip_sha256'])
    assert summary['zip_sha256'] == manifest['zip_sha256'] == spec['zip_sha256']
    environment = read(raw/'environment.json')
    assert environment == summary['environment'] == manifest['environment']
    assert environment['status'] == 'passed_with_known_metadata_conflicts'
    assert environment['matplotlib_backend'] == 'Agg' and environment['cuda_visible'] is False
    assert len(environment['known_dependency_conflicts']) == 2
    scan = read(raw/'distribution_scan.json')
    assert scan['selected'].endswith('/dist/linux') and scan['identical_valid_copies'] == 1
    assert not scan['scan_errors'] and any(c['path'] == scan['selected'] and c['valid'] for c in scan['candidates'])
    assert runtime.stat().st_size == summary['runtime_bytes']
    assert sha(runtime) == summary['runtime_sha256'] == manifest['runtime_sha256']
    print('Small outputs, Notebook AST, ZIP and runtime SHA256 matched; inspecting archive.', flush=True)
    tar_check = inspect_tar(runtime, manifest['system'])
    originals = [p for p in raw.rglob('*') if p.is_file()]
    available = {f['fileName'] for f in read(listing)['files'] if '/__pycache__/' not in f['fileName']}
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals} | {raw.name+'/submission_runtime_bundle/runtime.tar.gz'} == available
    extras = ['defence-ai4.ipynb', 'kernel-metadata.json', 'kernel-log.json', 'kernel-log.txt']
    for p in originals+[source/n for n in extras]:
        assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}', p.read_bytes()), p.name
    out = HERE/'recovered'/raw.name
    out.mkdir(parents=True)
    for p in originals:
        if p in zip_paths:
            continue
        dest = out/p.relative_to(raw)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    for n in extras:
        shutil.copy2(source/n, out/n)
    record = dict(retrieved_on='2026-09-24', kernel=meta['ref'], kaggle_version=2, run=raw.name,
        status='bundle_ready', elapsed_seconds=summary['elapsed_seconds'], matches=0,
        original_output_files=len(available), archived_output_files=len(originals)-len(zip_paths), extra_files=len(extras),
        zip_reference='submissions/'+spec['zip_name'], zip_sha256=spec['zip_sha256'],
        runtime_reference=str(runtime.resolve().relative_to(ROOT)), runtime_bytes=summary['runtime_bytes'],
        runtime_sha256=summary['runtime_sha256'], archive_check=tar_check,
        checks=['saved metadata CPU/Internet On and Inputs matched',
                'executed Notebook AST matched local Agg fix; all helpers/base/agent/bundle hashes matched',
                'all API-listed non-bytecode outputs recovered; signed URL list kept only in /tmp',
                'both Kaggle ZIP copies and local candidate contents/hash matched',
                'environment imports, tensor operations and four policy interfaces passed; known two metadata conflicts remain',
                'runtime SHA256/size, full gzip CRC, tar paths/links and Python binary hashes matched'],
        remaining=['Internet Off restoration and eight matches', 'saved offline metadata verification', 'official submission'],
        sha256={str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    (out/'recovery.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k != 'sha256'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main(*(Path(arg) for arg in sys.argv[1:]))
