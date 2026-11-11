"""Package the completed CPU diagnostic and next-study designs; never a submission ZIP."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import ast
import json
import lzma
import re
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def build():
    skip = {'api_rate.json', 'terminal_cache.json', 'final_artifact.json', 'git_receipt.json'}
    paths = {p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.py', '.md', '.json'} and p.name not in skip}
    paths.update(HERE.glob('native_helpers/*.py'))
    paths.update(HERE.glob('comparison_accepted/*.json'))
    job = HERE / 'comparison_runs/diagnostic_001_01/job01'
    recovered = job / 'recovered'
    inventory = read(recovered / 'inventory.json')
    paths.update(recovered / name for name in inventory)
    paths.update([recovered / 'inventory.json', job / 'execution.json'])
    paths.add(ROOT / 'tests/test_expert_cause.py')
    paths.add(ROOT / 'docs/HANDOFF.md')
    static = read(HERE / 'static_findings.json')
    for source in static['sources']:
        path = ROOT / source['path']
        assert sha256(path.read_bytes()).hexdigest() == source['sha256']
        paths.add(path)
    # Inspect uncompressed XZ text as well as notebook/text files; never print matched values.
    patterns = [rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
                rb'(?:ghp_|github_pat_|sk-proj-)[A-Za-z0-9_]{16,}',
                rb'eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}',
                rb'[?&](?:X-Goog-Signature|X-Amz-Signature|access_token)=']
    members = {}
    sources = {}
    for path in sorted(paths):
        assert path.is_file() and path.suffix not in {'.pth', '.zip'}
        data = path.read_bytes()
        inspect = lzma.decompress(data) if path.suffix == '.xz' else data
        assert not any(re.search(pattern, inspect, re.IGNORECASE) for pattern in patterns), 'secret-shaped content; do not export'
        if path.suffix == '.py':
            ast.parse(data, filename=str(path), feature_version=(3, 10))
        name = str(path.relative_to(ROOT))
        members[name] = dict(bytes=len(data), sha256=sha256(data).hexdigest())
        sources[name] = data
    manifest = dict(status='review_only_not_submission', raw_inventory_sha256=sha256((recovered / 'inventory.json').read_bytes()).hexdigest(),
        original_raw_files=len(inventory), original_raw_bytes=sum(v['bytes'] for v in inventory.values()), members=members,
        weights_included=False, new_training=False, next_study_launch_ready=False,
        rebuild='Extract at a repository root; python3 experiments/2026-11-12_expert-cause/analyze.py')
    sources['REVIEW_MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    dest = HERE / 'artifacts/expert_cause_next_budget_20261112.zip'
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(sources.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 12, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with zipfile.ZipFile(dest) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(sources)
        for name, data in sources.items():
            assert archive.read(name) == data
    budget = read(HERE / 'diagnostic_budget.json')
    assert dest.stat().st_size <= budget['review_archive_bytes']
    # Reserve 64 KiB for this receipt and final Git receipt; include all local operational files and pyc.
    actual_upper = sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file()) + 65536
    assert actual_upper <= budget['total_new_reserved_bytes']
    recovered_bytes = sum(p.stat().st_size for p in recovered.rglob('*') if p.is_file())
    other_bytes = actual_upper - recovered_bytes - dest.stat().st_size
    assert recovered_bytes <= budget['all_raw_bytes_each']
    assert other_bytes <= budget['implementation_metadata_bytes']
    report = dict(status='complete_diagnostic_and_budget_review_archive_verified', at=datetime.now(timezone.utc).isoformat(),
        path=str(dest), bytes=dest.stat().st_size, sha256=sha256(dest.read_bytes()).hexdigest(), members=len(sources),
        raw_files=len(inventory), raw_bytes=sum(v['bytes'] for v in inventory.values()),
        actual_new_retention_upper_bytes=actual_upper, reserved_new_retention_bytes=budget['total_new_reserved_bytes'],
        final_receipts_headroom_bytes=65536, includes_original_raw=True, includes_model_weights=False,
        submission_ZIP=False, new_training=False, next_study_launch_ready=False,
        secret_pattern_scan_passed=True, all_member_hashes_and_CRC_passed=True)
    (HERE / 'final_artifact.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    build()
