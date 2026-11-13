"""予算設計のレビューZIPを生成。実験実行/提出ZIP生成ではない。"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    assert not (HERE / 'completion.json').exists(), '完了済み成果物を上書きしない'
    assert read(HERE / 'independent_check.json')['status'] == 'passed'
    assert read(HERE / 'test_result.json')['passed'] == 10
    document_check = []
    for name in ('README.md', 'design.md'):
        for target in re.findall(r'\]\(([^)]+)\)', (HERE / name).read_text()):
            if not target.startswith(('http:', 'https:', '#')):
                assert (HERE / target).exists(), (name, target)
                document_check.append([name, target])
    save('document_check.json', dict(status='passed', local_links=document_check))
    names = [str(p.relative_to(ROOT)) for p in HERE.iterdir()
             if p.is_file() and p.suffix in ('.py', '.md', '.json')]
    names += ['AGENTS.md', 'docs/HANDOFF.md', 'docs/AGENT_TRANSFER.md', 'docs/STRATEGY_BACKLOG.md',
              'tools/handoff_status.py',
              'experiments/2026-11-13_g1-native-resource/all_originals_sha256.json',
              'experiments/2026-11-13_g1-native-resource/completion.json',
              'experiments/2026-11-13_g1-native-resource/support_gate.json']
    # 既に監査したraw本体を二重格納せず、原本への全SHA一覧を添える。
    members = {name: (ROOT / name).read_bytes() for name in names}
    patterns = [rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
                rb'gh[pousr]_[A-Za-z0-9]{30,}', rb'AKIA[A-Z0-9]{16}',
                rb'eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}',
                rb'[?&](?:X-Amz-Signature|X-Goog-Signature|sig)=[A-Za-z0-9%]{24,}']
    for name, data in members.items():
        for pattern in patterns:
            assert re.search(pattern, data) is None, '秘匿形式の候補: ' + name
    save('secret_scan.json', dict(status='passed', files=len(members),
                                  scope='packaged text/JSON/code; structural token/private-key/signed-URL patterns',
                                  secret_values_printed=False))
    scan_name = str((HERE / 'secret_scan.json').relative_to(ROOT))
    members[scan_name] = (HERE / 'secret_scan.json').read_bytes()
    path = HERE / 'artifacts/G1_deadline_performance_design_20261113.zip'
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(members.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 13, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with zipfile.ZipFile(path) as archive:
        assert set(archive.namelist()) == set(members)
        assert all(archive.read(name) == data for name, data in members.items())
    pin = sha(path.read_bytes())
    save('artifact_manifest.json', dict(path=str(path.relative_to(ROOT)), bytes=path.stat().st_size,
                                      sha256=pin, members={n: sha(d) for n, d in sorted(members.items())},
                                      contains_prior_raw_bodies=False, competition_submission_ZIP=False))
    budget = read(HERE / 'full_pipeline_budget.json')
    receipts = ['independent_check.json', 'test_result.json', 'document_check.json', 'secret_scan.json',
                'artifact_manifest.json', 'analysis_budget.json', 'full_pipeline_budget.json',
                'resource_projection.json', 'seed_carry.json', 'cards.json', 'jobs.json',
                'acceptance_original.json', 'evidence_pins.json']
    save('completion.json', dict(
        status='deadline_performance_design_verified_exported_no_execution',
        at=datetime.now(timezone.utc).isoformat(),
        original_deadline_utc=budget['original_deadline_utc'],
        latest_workflow_start_utc=budget['latest_workflow_start_utc'],
        designed_new_matches=160, executed_new_matches=0, POST=0, GPU=0, learning=0,
        designed_total_wall_seconds=61200,
        current_reserved_bytes=read(HERE / 'analysis_budget.json')['global_reserved_bytes'],
        future_performance_allocation_active=False, adoption_released=False,
        selection='unchanged_R0', artifact_path=str(path.relative_to(ROOT)), artifact_SHA256=pin,
        verification_receipt_pins={name: sha((HERE / name).read_bytes()) for name in receipts}))
    assert sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file()) < 8 * 1024 ** 2
    print(json.dumps(dict(path=str(path.relative_to(ROOT)), bytes=path.stat().st_size,
                          members=len(members), sha256=pin, new_POST=0)))


if __name__ == '__main__':
    main()
