"""保存版の全原本・環境・30戦を独立検査。標準ライブラリのみ。"""
import importlib.util
import sys
from common import *


def verify_inventory(archive):
    inventory = read(archive / 'inventory.json')
    expected = {'files/' + item['fileName'] for item in read(archive / 'output-index.json')}
    assert set(inventory) == expected | {'api/' + name for name in API_RECORDS}
    for name, record in inventory.items():
        path = archive / (name[4:] if name.startswith('api/') else name)
        assert path.stat().st_size == record['bytes'] and sha(path) == record['sha256'], name
    return inventory


def verify_run(run, job, campaign):
    assert sys.version_info[:2] == (3, 10)
    summary = read(run / 'summary.json')
    assert read(run / 'campaign.json') == campaign and read(run / 'job.json') == job
    assert summary['status'] == 'job_complete_pending_recovery'
    assert summary['campaign_id'] == campaign['campaign_id'] and summary['job'] == job['job']
    assert summary['error_matches'] == 0 and not summary['active_match']
    assert not summary['auto_adopt'] and not summary['candidate_selected']
    assert summary['old_environment_matches_added'] == 0
    assert summary['runtime_sha256'] == campaign['runtime_sha256']
    assert sha(run / 'input_bundle_manifest.json') == campaign['bundle_manifest_sha256']
    assert read(run / 'distribution_manifest.json') == campaign['distribution']
    assert read(run / 'environment.json') == summary['environment'] == campaign['bundle_environment']
    assert sha(run / 'output_sha256.json') == summary['output_sha256_manifest']
    output_hashes = read(run / 'output_sha256.json')
    actual = {str(p.relative_to(run)) for p in run.rglob('*') if p.is_file()
              and '__pycache__' not in p.parts and p.name not in ('summary.json', 'output_sha256.json')}
    assert actual == set(output_hashes)
    for name, digest in output_hashes.items():
        assert sha(run / name) == digest, name
    for name, digest in campaign['helpers_sha256'].items():
        assert sha(run / 'helpers' / name) == digest, name
    for name, digest in campaign['bundle_files'].items():
        if name.startswith('payload/'):
            assert sha(run / name) == digest, name
    for name, digest in campaign['agent_files'].items():
        assert sha(run / 'payload/eval/SubmissionAgent' / name) == digest, name
    expected = dict(campaign['agent_files'])
    expected['__init__.py'] = campaign['variants_sha256']['candidate_agent.py']
    expected['static_mask.py'] = campaign['variants_sha256']['static_mask.py']
    for name, digest in expected.items():
        assert sha(run / 'work/eval/SubmissionAgent' / name) == digest, name
    for name, digest in campaign['bundle_files'].items():
        if name.startswith('payload/eval/'):
            assert sha(run / 'work/eval' / name[len('payload/eval/'):]) == digest, name
    assert sha(MIGRATION / 'check_result.py') == campaign['helpers_sha256']['check_result.py']
    spec = importlib.util.spec_from_file_location('baseline_v110_raw_checker', MIGRATION / 'check_result.py')
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    assert len(summary['completed_matches']) == len(job['schedule']) == 30
    rows, directories, scenarios = [], set(), {}
    for card, saved in zip(job['schedule'], summary['completed_matches']):
        path = run / saved['directory']
        assert path.parent == run / 'matches' and path.name not in directories
        directories.add(path.name)
        assert card == read(path / 'card.json') == saved['card']
        checked = checker.check_result(path, card)
        recorded = read(path / 'check.json')
        assert recorded['verification_python'] == [3, 10, 12] and recorded['verification_executable'] == VENV
        for key, value in checked.items():
            if key not in ('verification_python', 'verification_executable'):
                assert value == saved[key] == recorded[key], key
        metrics = read(path / 'metrics.json')
        scopes = metrics['static_mask_scope']
        if card['agent'] == 'SubmissionAgent':
            scope, = scopes.values()
            assert scope['restored'] and scope['entries'] == scope['exits'] and scope['static_calls'] > 0
            assert scope['fallback_calls'] == 0
            from static_mask import EXPECTED_AST_SHA256
            assert scope['source_sha256'] == EXPECTED_AST_SHA256
        else:
            assert not scopes
        assert metrics['python_version'] == [3, 10, 12] and metrics['python_executable'] == VENV
        assert metrics['rng_seed_sources'] == campaign['rng_seed_sources']
        raw = read(path / '0/validation_results.json')
        detail, = raw['details'].values()
        assert detail['config']['seed'] == card['seed']
        asset_config = detail['config']['AssetConfigDispatcher']
        initial = {color: asset_config[color + 'InitialState'] for color in ('Red', 'Blue')}
        fingerprint = hashlib.sha256(json.dumps(initial, sort_keys=True, allow_nan=False).encode()).hexdigest()
        block = (card['seed'], card['color'])
        if block in scenarios:
            assert scenarios[block] == fingerprint, '同seedの初期条件が一致しません'
        scenarios[block] = fingerprint
        checked.update(own_score=detail['scores'][card['color']],
            outcome={name: raw[name] for name in ('win', 'loss', 'draw')}, error=detail['error'],
            initial_conditions_sha256=fingerprint, first_action_seconds=metrics['team_action_seconds'][card['color']][0])
        rows.append(checked)
    assert {p.name for p in (run / 'matches').iterdir() if p.is_dir()} == directories
    return rows


def verify_job(job):
    if job.get('reused_from'):
        from reuse import verify_reused
        return verify_reused(job)
    campaign = plan()
    dest = directory(job)
    archive = dest / 'recovered'
    inventory = verify_inventory(archive)
    metadata = read(archive / 'metadata.json')
    assert read(archive / 'status.json')['status'] == 'complete'
    assert metadata['isPrivate'] and not any(metadata[k] for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert metadata['kernelDataSources'] == [campaign['kernel_input']]
    assert metadata['datasetDataSources'] == [campaign['dataset_input']]
    assert metadata['currentVersionNumber'] == 1 and metadata['dockerImage'] == campaign['docker_image']
    accepted = read(dest / 'launch/accepted.json')
    assert metadata['id'] == accepted['kernel_id'] and accepted['version'] == 1
    assert code_hashes(read(archive / 'notebook.ipynb')) == code_hashes(read(ROOT / job['notebook']))
    request = read(dest / 'launch/request.json')
    assert hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest() == read(dest / 'launch/post.json')['request_sha256']
    assert request['dockerImagePinningType'] == 'original' and request['dockerImage'] == campaign['docker_image']
    roots = list((archive / 'files').glob(job['run_prefix'] + '*'))
    assert len(roots) == 1
    matches = verify_run(roots[0], job, campaign)
    return dict(status='job_complete_raw_verified', campaign_id=campaign['campaign_id'], job=job['job'],
        version=1, kernel=OWNER + '/' + job['slug'], distribution_version='1.1.0',
        completed_matches_verified=30, error_matches=0, matches=matches,
        inventory_sha256=sha(archive / 'inventory.json'), archived_files=len(inventory),
        archived_bytes=sum(item['bytes'] for item in inventory.values()),
        runtime_sha256=campaign['runtime_sha256'], input_manifest_sha256=campaign['bundle_manifest_sha256'],
        auto_adopt=False, candidate_selected=False, local_native_execution=False)


if __name__ == '__main__':
    job = plan()['jobs'][int(sys.argv[1]) - 1]
    report = verify_job(job)
    save(directory(job) / 'recovery_report.json', report)
    print('全原票検査合格:', job['name'], report['completed_matches_verified'], '戦')
