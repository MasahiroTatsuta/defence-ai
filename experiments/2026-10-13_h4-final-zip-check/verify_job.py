"""H4最終ZIPの新版offline原票・実package出所を独立検査。stdlibのみ。"""
import ast
import importlib.util
import sys
import zipfile
from common import *


def relative_file(root, name):
    """原票内のパスをroot内の普通のファイルだけに限定する。"""
    assert isinstance(name, str) and name and not Path(name).is_absolute()
    assert '..' not in Path(name).parts and '\\' not in name
    path = root / name
    assert path.is_file() and not path.is_symlink(), name
    assert path.resolve().is_relative_to(root.resolve()), name
    return path


def verify_inventory(archive):
    inventory = read(archive / 'inventory.json')
    names = [item.get('fileName') or item['fileNameNullable']
             for item in read(archive / 'output-index.json')]
    assert len(names) == len(set(names)), '出力一覧が重複しています'
    expected = {'files/' + name for name in names}
    assert set(inventory) == expected | {'api/' + name for name in API_RECORDS}
    actual = {str(p.relative_to(archive)) for p in (archive / 'files').rglob('*')
              if p.is_file() and '__pycache__' not in p.parts}
    assert actual == expected, '一覧にない回収ファイルがあります'
    for name, record in inventory.items():
        path = relative_file(archive, name[4:] if name.startswith('api/') else name)
        assert path.stat().st_size == record['bytes'] and sha(path) == record['sha256'], name
    return inventory


def verify_h4_zip(run, campaign):
    """最終ZIP原本・CRC・5ファイルの内容と、実展開先をbyte単位で照合する。"""
    name = campaign['h4_zip_name']
    assert name == Path(name).name and name.endswith('.zip')
    path = relative_file(run, 'submission/' + name)
    original = relative_file(ROOT, 'submissions/' + name)
    assert sha(path) == sha(original) == campaign['h4_zip_sha256']
    assert path.stat().st_size == original.stat().st_size == campaign['h4_zip_bytes']
    assert path.stat().st_size <= 64 * 1024**2
    expected = campaign['h4_files']
    assert set(expected) == {'__init__.py', 'agent.py', 'args.json', 'baseline_policy.py', 'config.json'}
    package = run / 'work/eval/FinalH4'
    actual = {str(p.relative_to(package)) for p in package.rglob('*')
              if p.is_file() and '__pycache__' not in p.parts}
    assert actual == set(expected), '展開H4に余分/欠損ファイルがあります'
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        assert len(members) == len(expected) and {m.filename for m in members} == set(expected)
        assert archive.testzip() is None
        for member in members:
            assert member.filename == Path(member.filename).name and not member.is_dir()
            data = archive.read(member)
            assert hashlib.sha256(data).hexdigest() == expected[member.filename]
            expanded = relative_file(package, member.filename)
            assert data == expanded.read_bytes() and sha(expanded) == expected[member.filename]
            if member.filename.endswith('.py'):
                ast.parse(data, filename=member.filename)
            elif member.filename.endswith('.json'):
                assert isinstance(json.loads(data), dict)
    return dict(name=name, sha256=sha(path), bytes=path.stat().st_size, files_sha256=expected)


def verify_h4_probe(run, campaign):
    """実Kaggle呼出し証拠を検査する。ローカルでH4/nativeをimportしない。"""
    probe = read(run / 'h4_probe.json')
    assert probe['status'] == 'passed'
    assert probe['python_version'] == [3, 10, 12] and probe['python_executable'] == VENV
    assert probe['module_file'] == 'work/eval/FinalH4/__init__.py'
    assert probe['files_sha256'] == campaign['h4_files']
    assert probe['zip_sha256'] == campaign['h4_zip_sha256']
    assert probe['zip_name'] == campaign['h4_zip_name'] and probe['zip_bytes'] == campaign['h4_zip_bytes']
    assert set(probe['called_functions']) == {
        'getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'}
    assert len(probe['called_functions']) == 4 and probe['is_single_asset'] is True
    assert probe['agent_class'] == 'FinalH4.agent.RuleBasedV1Agent'
    assert probe['model_config'] == read(run / 'work/eval/FinalH4/config.json')
    assert probe['policy_class'] == 'FinalH4.H4Policy'
    assert probe['reset_called'] is True
    assert probe['model_warmup'] is False and probe['policy_step_called'] is False
    return probe


def verify_policy_packages(metrics, card, campaign):
    packages = metrics['policy_packages']
    assert set(packages) == {'Red', 'Blue'}
    for color, values in packages.items():
        assert values and isinstance(values, dict)
        for full_name, package in values.items():
            assert isinstance(full_name, str) and full_name
            if color == card['color']:
                assert package['class'] == 'FinalH4.H4Policy'
                assert package['module_file'] == 'work/eval/FinalH4/__init__.py'
                assert package['module_sha256'] == campaign['h4_files']['__init__.py']
            elif card['opponent'] == 'SubmissionAgent':
                assert package['class'] == 'SubmissionAgent.CpuPolicy'
                assert package['module_file'] == 'work/eval/SubmissionAgent/__init__.py'
                assert package['module_sha256'] == campaign['variants_sha256']['candidate_agent.py']
            else:
                expected_name = 'payload/eval/Agents/BenchMark/__init__.py'
                assert package['module_file'] == 'work/eval/Agents/BenchMark/__init__.py'
                assert package['module_sha256'] == campaign['bundle_files'][expected_name]
                assert package['class'].startswith('Agents.BenchMark.')
    scopes = metrics['static_mask_scope']
    assert not set(packages['Red']) & set(packages['Blue']), '両陣営のFullNameが重複しています'
    if card['opponent'] == 'SubmissionAgent':
        assert scopes, 'L50のScope呼出しが未記録です'
        from static_mask import EXPECTED_AST_SHA256
        for scope in scopes.values():
            assert scope['restored'] is True
            assert type(scope['entries']) is int and scope['entries'] > 0
            assert scope['entries'] == scope['exits'] and scope['static_calls'] > 0
            assert scope['fallback_calls'] == 0 and scope['source_sha256'] == EXPECTED_AST_SHA256
    else:
        assert not scopes


def verify_run(run, job, campaign):
    assert sys.version_info[:2] == (3, 10)
    summary = read(run / 'summary.json')
    assert read(run / 'campaign.json') == campaign and read(run / 'job.json') == job
    assert summary['status'] == 'job_complete_pending_recovery'
    assert summary['campaign_id'] == campaign['campaign_id'] and summary['job'] == job['job']
    assert summary['error_matches'] == 0 and not summary['active_match']
    assert summary['auto_adopt'] is False and summary['candidate_selected'] is False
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
        assert sha(relative_file(run, name)) == digest, name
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
    work_agent = run / 'work/eval/SubmissionAgent'
    actual_agent = {str(p.relative_to(work_agent)) for p in work_agent.rglob('*')
                    if p.is_file() and '__pycache__' not in p.parts}
    assert actual_agent == set(expected)
    for name, digest in expected.items():
        assert sha(work_agent / name) == digest, name
    for name, digest in campaign['bundle_files'].items():
        if name.startswith('payload/eval/'):
            assert sha(run / 'work/eval' / name[len('payload/eval/'):]) == digest, name
    verify_h4_zip(run, campaign)
    verify_h4_probe(run, campaign)
    assert sha(MIGRATION / 'check_result.py') == campaign['helpers_sha256']['check_result.py']
    spec = importlib.util.spec_from_file_location('h4_zip_raw_checker', MIGRATION / 'check_result.py')
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    assert len(summary['completed_matches']) == len(job['schedule']) > 0
    assert job in campaign['jobs'] and campaign['planned_matches'] == 4
    rows, directories, scenarios = [], set(), {}
    for card, saved in zip(job['schedule'], summary['completed_matches']):
        relative = Path(saved['directory'])
        assert relative.parent == Path('matches') and '..' not in relative.parts
        path = run / relative
        assert path.name not in directories
        directories.add(path.name)
        assert card == read(path / 'card.json') == saved['card']
        assert card['agent'] == 'FinalH4' and card['seed'] == 26101301
        checked = checker.check_result(path, card)
        recorded = read(path / 'check.json')
        assert recorded['verification_python'] == [3, 10, 12] and recorded['verification_executable'] == VENV
        for key, value in checked.items():
            if key not in ('verification_python', 'verification_executable'):
                assert value == saved[key] == recorded[key], key
        metrics = read(path / 'metrics.json')
        assert metrics['python_version'] == [3, 10, 12] and metrics['python_executable'] == VENV
        assert metrics['rng_seed_sources'] == campaign['rng_seed_sources']
        assert len(metrics['cpu_affinity']) == len(set(metrics['cpu_affinity'])) == 4
        verify_policy_packages(metrics, card, campaign)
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


def verify_metadata(metadata, job, campaign):
    assert metadata['language'] == 'python' and metadata['kernelType'] == 'notebook'
    assert metadata['isPrivate'] is True
    assert all(metadata[k] is False for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert metadata['kernelDataSources'] == [campaign['kernel_input']]
    assert metadata['datasetDataSources'] == [campaign['dataset_input']]
    assert not metadata['competitionDataSources'] and not metadata['modelDataSources']
    assert metadata['currentVersionNumber'] == job['version'] == 1
    assert metadata['dockerImage'] == campaign['docker_image']


def verify_job(job):
    campaign = plan()
    assert not job.get('reused_from'), '最終ZIP検査には旧対戦を再利用しません'
    dest = directory(job)
    archive = dest / 'recovered'
    inventory = verify_inventory(archive)
    metadata = read(archive / 'metadata.json')
    assert read(archive / 'status.json')['status'] == 'complete'
    verify_metadata(metadata, job, campaign)
    accepted = read(dest / 'launch/accepted.json')
    assert metadata['id'] == accepted['kernel_id'] and accepted['version'] == 1
    expected_code = code_hashes(read(ROOT / job['notebook']))
    assert len(expected_code) == 4 and code_hashes(read(archive / 'notebook.ipynb')) == expected_code
    request = read(dest / 'launch/request.json')
    assert hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest() == read(dest / 'launch/post.json')['request_sha256']
    assert request['dockerImagePinningType'] == 'original'
    verify_metadata(dict(request, currentVersionNumber=1), job, campaign)
    assert request['slug'] == OWNER + '/' + job['slug'] and request['sessionTimeoutSeconds'] == job['timeout_seconds']
    assert code_hashes(json.loads(request['text'])) == expected_code
    roots = [p for p in (archive / 'files').glob(job['run_prefix'] + '*') if p.is_dir()]
    assert len(roots) == 1
    matches = verify_run(roots[0], job, campaign)
    return dict(status='job_complete_raw_verified', campaign_id=campaign['campaign_id'], job=job['job'],
        version=1, kernel=OWNER + '/' + job['slug'], distribution_version='1.1.0',
        completed_matches_verified=len(matches), error_matches=0, matches=matches,
        inventory_sha256=sha(archive / 'inventory.json'), archived_files=len(inventory),
        archived_bytes=sum(item['bytes'] for item in inventory.values()),
        runtime_sha256=campaign['runtime_sha256'], input_manifest_sha256=campaign['bundle_manifest_sha256'],
        h4_zip_sha256=campaign['h4_zip_sha256'], h4_files_sha256=campaign['h4_files'],
        h4_zip_verified=True, h4_probe_verified=True, policy_packages_verified=True,
        performance_matches_added=0, submitted=False, auto_adopt=False,
        candidate_selected=False, local_native_execution=False)


if __name__ == '__main__':
    job = plan()['jobs'][int(sys.argv[1]) - 1]
    report = verify_job(job)
    save(directory(job) / 'recovery_report.json', report)
    print('全原票・実ZIP検査合格:', job['name'], report['completed_matches_verified'], '戦')
