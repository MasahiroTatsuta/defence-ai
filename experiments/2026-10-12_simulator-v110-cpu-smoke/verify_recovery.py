"""保存版原票を独立再検査。Macではnative/torch/Rayをロードしない。"""
import importlib.util
import tarfile
import zipfile
from remote import *


def verify():
    assert sys.version_info[:2] == (3, 10)
    dest = HERE/'recovered'; inventory = read(dest/'inventory.json')
    for name, value in inventory.items():
        p = dest/name[4:] if name.startswith('api/') else dest/name
        assert p.stat().st_size == value['bytes'] and sha(p) == value['sha256'], name
    metadata = read(dest/'metadata.json'); settings(metadata)
    assert metadata['id'] == read(HERE/'launch/accepted.json')['kernel_id']
    assert read(dest/'status.json')['status'] == 'complete', 'failed Notebook is never a successful smoke'
    assert codes(read(dest/'notebook.ipynb')) == codes(read(NOTEBOOK))
    request = read(HERE/'launch/request.json')
    assert hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest() == read(HERE/'launch/post.json')['request_sha256']
    assert request['dockerImage'] == spec()['docker_image'] and request['dockerImagePinningType'] == 'original'
    dataset = read(HERE/'dataset/roundtrip.json')
    assert dataset['status'] == 'all_11_files_sha_verified' and dataset['version'] == 1 and dataset['isPrivate']
    roots = list((dest/'files').glob('v110_cpu_smoke_*')); assert len(roots) == 1
    run, = roots
    assert read(run/'plan.json') == read(MIGRATION/'plan.json')
    assert read(run/'distribution_manifest.json') == spec()['distribution']
    summary = read(run/'summary.json')
    assert summary['status'] == 'v1.1.0_smoke_complete_pending_recovery'
    assert summary['error_matches'] == 0 and not summary['active_match']
    assert summary['performance_samples_added'] == 0 and not summary['auto_adopt'] and not summary['candidate_selected']
    cards = spec()['schedule']; assert len(summary['diagnostic_matches']) == len(cards) == 7
    module_spec = importlib.util.spec_from_file_location('independent_v110_raw', MIGRATION/'check_result.py')
    checker = importlib.util.module_from_spec(module_spec); module_spec.loader.exec_module(checker)
    checked_matches = []
    for card, saved in zip(cards, summary['diagnostic_matches']):
        assert saved['card'] == card
        path = run/saved['directory']; assert path.parent == run/'matches'
        assert read(path/'card.json') == card
        metrics = read(path/'metrics.json'); assert metrics['python_executable'] == VENV and metrics['python_version'][:2] == [3, 10]
        checked = checker.check_result(path, card)
        report = read(path/'check.json')
        assert report['verification_python'][:2] == [3, 10] and report['verification_executable'] == VENV
        for key in checked:
            if key not in ('verification_python', 'verification_executable'): assert checked[key] == report[key] == saved[key], key
        checked_matches.append(report)
    for name, digest in spec()['helper_sha256'].items(): assert sha(run/'helpers'/name) == digest, name
    for name, digest in spec()['overlay_sha256'].items(): assert sha(run/'payload/eval'/name) == digest, name
    for name, digest in spec()['old_base_files'].items():
        relative = name.removeprefix('payload/')
        if relative.removeprefix('eval/') not in spec()['overlay_sha256']: assert sha(run/'payload'/relative) == digest, name
    assert sha(run/spec()['zip_name']) == spec()['zip_sha256']
    bundle = run/'v110_runtime_bundle'; manifest = read(bundle/'bundle_manifest.json')
    assert manifest['distribution_version'] == '1.1.0' and manifest['diagnostic_matches'] == 7 and manifest['performance_samples_added'] == 0
    for name, digest in manifest['files'].items(): assert sha(bundle/name) == digest, name
    assert {str(p.relative_to(bundle)) for p in bundle.rglob('*') if p.is_file() and p.name not in ('bundle_manifest.json','runtime.tar.gz')} == set(manifest['files'])
    assert sha(bundle/'runtime.tar.gz') == manifest['runtime_sha256'] == summary['runtime_sha256']
    environment = read(run/'environment.json')
    assert environment == summary['environment'] == manifest['environment']
    assert environment['distribution_version'] == '1.1.0' and environment['FREE_VECTOR'] and environment['finite_weight_tensors'] > 0
    assert len(environment['known_dependency_conflicts']) == 2
    assert set(environment['installed_wheels']) == set(spec()['distribution']['wheels'])
    # 圧縮runtimeを実行・展開せず、new wheel内の全Python/native/configを再SHA照合。
    expected = {}
    for name, digest in spec()['distribution']['wheels'].items():
        assert sha(ROOT/'dist/linux'/name) == digest
        assert environment['installed_wheels'][name]['sha256'] == digest
        count = 0
        with zipfile.ZipFile(ROOT/'dist/linux'/name) as wheel:
            for entry in wheel.infolist():
                if entry.is_dir() or entry.filename.endswith('.dist-info/RECORD'): continue
                key = 'defence_submission_venv310/lib/python3.10/site-packages/'+entry.filename
                value = hashlib.sha256(wheel.read(entry)).hexdigest()
                assert key not in expected or expected[key] == value
                expected[key] = value; count += 1
        assert environment['installed_wheels'][name]['installed_files_checked'] == count
    found = set()
    with tarfile.open(bundle/'runtime.tar.gz', 'r|gz') as archive:
        for member in archive:
            if member.name in expected:
                assert member.isfile() and member.name not in found
                content = archive.extractfile(member); digest = hashlib.sha256()
                for block in iter(lambda: content.read(1024*1024), b''): digest.update(block)
                assert digest.hexdigest() == expected[member.name], member.name
                found.add(member.name)
    assert found == set(expected), 'runtime wheel bytes missing'
    result = dict(status='v1.1.0_seven_cpu_smoke_matches_independently_verified', kernel=OWNER+'/'+KERNEL, version=1,
        observed_at=stamp(), diagnostic_matches_verified=7, error_matches=0, performance_samples_added=0,
        candidate_selected=False, auto_adopt=False, distribution_version='1.1.0', dataset=dataset['ref'], dataset_version=1,
        actual_docker_image=metadata['dockerImage'], native_and_python_files_rechecked=len(found),
        max_action_seconds=max(max(r['max_action_seconds'].values()) for r in checked_matches),
        peak_rss_bytes=max(r['peak_rss_bytes'] for r in checked_matches), matches=checked_matches,
        runtime_sha256=manifest['runtime_sha256'], inventory_sha256=sha(dest/'inventory.json'),
        note='7戦は疎通診断。強さ・最終提出互換性の全確認ではない。')
    save(HERE/'recovery_report.json', result)
    return result


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
