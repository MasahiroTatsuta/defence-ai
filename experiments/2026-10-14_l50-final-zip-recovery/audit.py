"""回収原本の独立監査。既存検査器をimportせず、標準ライブラリだけで再計算する。"""
import argparse
import ast
import copy
from datetime import datetime, timezone
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'experiments/2026-10-14_l50-final-zip-check-resume2'
COMMIT = '6935993'
PYTHON = '/tmp/defence_submission_venv310/bin/python'
API_FILES = {'metadata.json', 'status.json', 'output-index.json', 'notebook.ipynb', 'kernel-log.json', 'kernel-log.txt'}
L50_NAMES = {'GenericTorchModelUtil.py','PyVirtualSimulatorSample.py','R8ContestPyAgentSample01.py','R8ContestTorchNNSampleForHandyRL.py','SetTransformer.py','__init__.py','agent_config.json','args.json','checkpoint.json','config.json','model.pth','model_config.json','static_mask.py'}
EXPORTS = {'getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'}
TOLERANCE = Decimal('1e-14')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def invalid_constant(value):
    raise ValueError('非有限JSON値: ' + value)


def read(path, decimals=False):
    options = {'parse_constant': invalid_constant}
    if decimals:
        options['parse_float'] = Decimal
    return json.loads(Path(path).read_text(), **options)


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.saving')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    tmp.replace(path)


def file_at(base, name):
    assert isinstance(name, str) and name and '\\' not in name
    relative = Path(name)
    assert not relative.is_absolute() and '..' not in relative.parts
    path = base / relative
    assert path.is_file() and not path.is_symlink(), name
    assert path.resolve().is_relative_to(base.resolve()), name
    return path


def decimal(value):
    assert not isinstance(value, bool)
    result = value if isinstance(value, Decimal) else Decimal(str(value))
    assert result.is_finite()
    return result


def close(saved, expected):
    assert abs(decimal(saved) - expected) <= TOLERANCE, (str(saved), str(expected))


def notebook_cells(notebook):
    cells = [c for c in notebook['cells'] if c['cell_type'] == 'code']
    assert len(cells) == 4
    sources = [(''.join(c['source']) if isinstance(c['source'], list) else c['source']) for c in cells]
    for source in sources:
        ast.parse(source)
    return [hashlib.sha256(source.encode()).hexdigest() for source in sources]


def frozen_sources(campaign):
    manifest = read(SOURCE / 'build_manifest.json')
    local = read(SOURCE / 'verification.json')
    assert digest(SOURCE / 'campaign.json') == manifest['campaign_sha256'] == local['campaign_sha256']
    assert local['status'] == 'local_checks_passed' and local['campaign_id'] == campaign['campaign_id']
    sources = {p.name for p in SOURCE.glob('*.py')}
    assert set(local['implementation_sha256']) == sources
    for name in sources:
        assert digest(SOURCE / name) == local['implementation_sha256'][name] == manifest['sources_sha256'][name]
    paths = [SOURCE / n for n in sources] + [SOURCE / n for n in ('campaign.json', 'build_manifest.json', 'verification.json')]
    paths += [ROOT / j['notebook'] for j in campaign['jobs']]
    for path in paths:
        saved = subprocess.run(['git', 'show', COMMIT + ':' + str(path.relative_to(ROOT))],
            cwd=ROOT, check=True, capture_output=True).stdout
        assert hashlib.sha256(saved).hexdigest() == digest(path), str(path.relative_to(ROOT))
    for job in campaign['jobs']:
        path = ROOT / job['notebook']
        assert digest(path) == manifest['notebooks_sha256'][job['notebook']]
        notebook_cells(read(path))
    assert campaign['planned_matches'] == campaign['new_planned_matches'] == 4
    assert campaign['reused_matches'] == campaign['performance_samples_added'] == campaign['old_environment_matches_added'] == 0
    assert campaign['submitted'] is False and campaign['public_server_verified'] is False
    assert campaign['action_seconds'] == 3.0 and campaign['memory_gib'] == 7.5
    assert campaign['max_parallel'] == 1 and campaign['monitor_hours'] == 4
    assert [j['slug'] for j in campaign['jobs']] == ['defence-ai248', 'defence-ai249']
    assert [j['requires'] for j in campaign['jobs']] == [[], [1]]
    assert [len(j['schedule']) for j in campaign['jobs']] == [1, 3]
    fixed = [dict(condition=condition, agent='FinalL50', opponent=opponent, color=color, seed=26101401)
        for condition, opponent, color in [('L50_BenchMark', 'Agents/BenchMark', 'Red'),
            ('L50_BenchMark', 'Agents/BenchMark', 'Blue'), ('L50_H4', 'H4', 'Red'),
            ('L50_H4', 'H4', 'Blue')]]
    assert fixed == [card for job in campaign['jobs'] for card in job['schedule']]
    assert campaign['l50_files'] == campaign['l50_files_sha256']
    expected=dict(campaign['agent_files'])
    expected['__init__.py']=campaign['variants_sha256']['candidate_agent.py']
    expected['static_mask.py']=campaign['variants_sha256']['static_mask.py']
    assert campaign['l50_files']==expected
    assert campaign['torch_internal_ast_sha256']=='1c2442991bb9d6f1c57d3c4c30a2d5116562128c5975bfca9f0ea593c04bc144'
    proof = ROOT / campaign['source_proof_path']
    assert digest(proof) == campaign['source_proof_sha256']
    speed = ROOT / 'experiments/2026-10-12_v110-static-mask-recovery/verification.json'
    assert digest(speed) == campaign['shortening_proof_sha256']
    return {'commit': COMMIT, 'campaign_sha256': digest(SOURCE / 'campaign.json'),
            'source_files_checked': len(paths), 'implementation_sha256': local['implementation_sha256']}


def inventory(archive):
    records = read(archive / 'inventory.json')
    listing = read(archive / 'output-index.json')
    names = [r.get('fileName') or r['fileNameNullable'] for r in listing]
    assert len(names) == len(set(names))
    expected = {'files/' + name for name in names} | {'api/' + name for name in API_FILES}
    assert set(records) == expected
    files = {str(p.relative_to(archive)) for p in (archive / 'files').rglob('*')
             if p.is_file() and '__pycache__' not in p.parts}
    assert files == {'files/' + name for name in names}
    total = 0
    for name, record in records.items():
        path = file_at(archive, name[len('api/'):] if name.startswith('api/') else name)
        assert type(record['bytes']) is int and path.stat().st_size == record['bytes']
        assert digest(path) == record['sha256'], name
        total += record['bytes']
    return dict(files=len(records), bytes=total, inventory_sha256=digest(archive / 'inventory.json'))


def settings(metadata, job, campaign):
    assert metadata['language'] == 'python' and metadata['kernelType'] == 'notebook'
    assert metadata['isPrivate'] is True
    assert all(metadata[k] is False for k in ('enableInternet', 'enableGpu', 'enableTpu'))
    assert metadata['currentVersionNumber'] == job['version'] == 1
    assert metadata['dockerImage'] == campaign['docker_image']
    assert metadata['kernelDataSources'] == [campaign['kernel_input']]
    assert metadata['datasetDataSources'] == [campaign['dataset_input']]
    assert metadata['competitionDataSources'] == metadata['modelDataSources'] == []


def api_evidence(job, campaign, archive):
    launch = SOURCE / job['name'] / 'launch'
    metadata, latest = read(archive / 'metadata.json'), read(launch / 'latest-metadata.json')
    for entry in (metadata, latest):
        settings(entry, job, campaign)
    assert {k: v for k, v in metadata.items() if k != 'lastRunTime'} == {
        k: v for k, v in latest.items() if k != 'lastRunTime'}
    assert read(archive / 'status.json')['status'] == read(launch / 'latest-status.json')['status'] == 'complete'
    accepted = read(launch / 'accepted.json')
    assert accepted['version'] == 1 and accepted['kernel_id'] == metadata['id'] == latest['id']
    response = read(launch / 'response.json')
    assert response['kernelId'] == accepted['kernel_id'] and response['versionNumber'] == 1
    assert not response.get('error') and not any(response.get(k) for k in (
        'invalidDatasetSources', 'invalidKernelSources', 'invalidCompetitionSources', 'invalidModelSources'))
    assert (launch / 'post_once.lock').is_file()
    request = read(launch / 'request.json')
    assert hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest() == read(launch / 'post.json')['request_sha256']
    settings(dict(request, currentVersionNumber=1), job, campaign)
    assert request['slug'] == 'masahirotatsuta/' + job['slug'] and request['sessionTimeoutSeconds'] == 14400
    assert request['dockerImagePinningType'] == 'original'
    cells = notebook_cells(read(ROOT / job['notebook']))
    assert notebook_cells(read(archive / 'notebook.ipynb')) == notebook_cells(json.loads(request['text'])) == cells
    mounted = read(launch / 'input-metadata.json')
    assert mounted['id'] == 138205902 and mounted['currentVersionNumber'] == campaign['kernel_input_version'] == 1
    assert mounted['isPrivate'] is True and mounted['dockerImage'] == campaign['docker_image']
    assert all(mounted[k] is False for k in ('enableInternet', 'enableGpu', 'enableTpu'))
    assert read(launch / 'input-status.json')['status'] == 'complete'
    dataset = read(launch / 'dataset-metadata.json')
    assert dataset['ref'] == campaign['dataset_input'] and dataset['isPrivate'] is True
    assert dataset['currentVersionNumber'] == campaign['dataset_input_version'] == 1
    ready = read(launch / 'dataset-status.json')
    assert (ready if isinstance(ready, str) else ready['status']) == 'ready'
    return dict(kernel='masahirotatsuta/' + job['slug'], kernel_id=metadata['id'], version=1,
        notebook_cells_sha256=cells, latest_get_observed_at=read(launch / 'latest-status.json')['observed_at'],
        metadata_sha256=digest(archive / 'metadata.json'), input_version=1, dataset_version=1,
        live_evidence='monitor GET saved latest metadata/status and archived API originals')


def zip_contents(path, campaign):
    assert digest(path) == campaign['l50_zip_sha256'] == 'e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994'
    assert path.stat().st_size == campaign['l50_zip_bytes'] == 4539323 and path.stat().st_size < 64 * 1024**2
    assert set(campaign['l50_files']) == L50_NAMES
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        assert len(members) == 13 and {m.filename for m in members} == L50_NAMES
        assert all(not m.is_dir() and '/' not in m.filename and '\\' not in m.filename for m in members)
        assert archive.testzip() is None
        contents = {m.filename: archive.read(m) for m in members}
    for name, data in contents.items():
        assert hashlib.sha256(data).hexdigest() == campaign['l50_files'][name]
        if name.endswith('.py'):
            ast.parse(data, filename=name)
        elif name.endswith('.json'):
            assert isinstance(json.loads(data, parse_constant=invalid_constant), dict)
    assert json.loads(contents['checkpoint.json'])['sha256']==hashlib.sha256(contents['model.pth']).hexdigest()
    assert contents['config.json']==contents['agent_config.json']
    tree = ast.parse(contents['__init__.py'])
    symbols = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    symbols |= {alias.asname or alias.name for n in tree.body if isinstance(n, ast.ImportFrom) for alias in n.names}
    assert EXPORTS <= symbols
    assert any(isinstance(n, ast.FunctionDef) and n.name == 'getUserPolicy' for n in tree.body)
    return contents


def probe_and_zip(run, campaign, contents):
    assert zip_contents(run / 'submission' / campaign['l50_zip_name'], campaign) == contents
    package = run / 'work/eval/FinalL50'
    actual = {str(p.relative_to(package)) for p in package.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    assert actual == L50_NAMES
    for name, data in contents.items():
        assert file_at(package, name).read_bytes() == data
    probe = read(run / 'l50_probe.json')
    assert probe['status'] == 'passed' and probe['python_version'] == [3, 10, 12] and probe['python_executable'] == PYTHON
    assert probe['module_file'] == 'work/eval/FinalL50/__init__.py'
    assert probe['files_sha256'] == campaign['l50_files']
    assert probe['zip_sha256'] == campaign['l50_zip_sha256'] and probe['zip_name'] == campaign['l50_zip_name']
    assert probe['zip_bytes'] == 4539323 and len(probe['called_functions']) == 4 and set(probe['called_functions']) == EXPORTS
    assert probe['agent_class'] == 'FinalL50.R8ContestPyAgentSample01.R8ContestPyAgentSample01' and probe['policy_class'] == 'FinalL50.CpuPolicy'
    assert probe['model_config'] == json.loads(contents['config.json']) and probe['is_single_asset'] is True
    assert probe['reset_called'] is True and probe['model_warmup'] is False and probe['policy_step_called'] is False
    assert probe['static_mask_source_sha256']==campaign['torch_internal_ast_sha256']
    assert probe['weight_sha256']==campaign['l50_files']['model.pth']


def run_files(run, campaign, job):
    assert read(run / 'campaign.json') == campaign and read(run / 'job.json') == job
    summary = read(run / 'summary.json')
    assert summary['status'] == 'job_complete_pending_recovery' and summary['error_matches'] == 0 and summary['active_match'] is None
    assert summary['campaign_id'] == campaign['campaign_id'] and summary['job'] == job['job']
    assert summary['auto_adopt'] is False and summary['candidate_selected'] is False and summary['old_environment_matches_added'] == 0
    assert summary['runtime_sha256'] == campaign['runtime_sha256']
    assert digest(run / 'input_bundle_manifest.json') == campaign['bundle_manifest_sha256']
    assert read(run / 'distribution_manifest.json') == campaign['distribution']
    assert read(run / 'environment.json') == summary['environment'] == campaign['bundle_environment']
    table = read(run / 'output_sha256.json')
    assert digest(run / 'output_sha256.json') == summary['output_sha256_manifest']
    actual = {str(p.relative_to(run)) for p in run.rglob('*') if p.is_file() and '__pycache__' not in p.parts
              and p.name not in ('summary.json', 'output_sha256.json')}
    assert set(table) == actual
    for name, expected in table.items():
        assert digest(file_at(run, name)) == expected, name
    for name, expected in campaign['helpers_sha256'].items():
        assert digest(file_at(run, 'helpers/' + name)) == expected
    for name, expected in campaign['bundle_files'].items():
        if name.startswith('payload/'):
            assert digest(file_at(run, name)) == expected
        if name.startswith('payload/eval/'):
            assert digest(file_at(run, 'work/eval/' + name[len('payload/eval/'):])) == expected
    for name, expected in campaign['agent_files'].items():
        assert digest(file_at(run, 'payload/eval/SubmissionAgent/' + name)) == expected
    agent=run/'work/eval/SubmissionAgent'
    assert {str(p.relative_to(agent)) for p in agent.rglob('*') if p.is_file() and '__pycache__' not in p.parts}==set(campaign['agent_files'])
    for name,expected in campaign['agent_files'].items():
        assert digest(file_at(agent,name))==expected
    return summary


def score_check(raw, card):
    assert raw['status'] == 'success' and raw['own'] == card['color'] and len(raw['details']) == 1
    outcome = {key: raw[key] for key in ('win', 'loss', 'draw')}
    assert all(type(v) is int and v in (0, 1) for v in outcome.values()) and sum(outcome.values()) == 1
    detail, = raw['details'].values()
    assert not any(detail.get(k) for k in ('error', 'red_error_message', 'blue_error_message'))
    assert detail['config']['seed'] == card['seed']
    diag = detail['diagnostics']
    assert diag['schema'] == 'v1.1.0-hit-events-v1' and diag['distribution_version'] == '1.1.0'
    assert diag['score_basis'] == 'hit_events/all_fighters_remaining_missiles'
    spent = decimal(diag['spent_time'])
    assert spent >= 0
    bonus = Decimal('0.1') * min(Decimal(1), max(Decimal(0), Decimal(2) - spent / Decimal(900)))
    close(diag['time_bonus'], bonus)
    rates = {}
    assert set(detail['scores']) == {'Red', 'Blue'}
    for color in ('Red', 'Blue'):
        hits, launched = diag['hit_counts'][color], diag['launched_missiles'][color]
        assert type(hits) is int and type(launched) is int and 0 <= hits <= launched
        rates[color] = Decimal(hits) / Decimal(launched) if launched else Decimal(0)
        close(diag['hit_rates'][color], rates[color])
        assert 0 <= decimal(detail['scores'][color]) <= 1
    close(sum(decimal(v) for v in detail['scores'].values()), Decimal(1))
    if outcome['draw']:
        assert all(decimal(v) == Decimal('.5') for v in detail['scores'].values())
        assert decimal(diag['winner_hit_rate']) == 0
    else:
        assert detail['endReason'] in ('PENALTY', 'ELIMINATION')
        winner = card['color'] if outcome['win'] else ('Blue' if card['color'] == 'Red' else 'Red')
        close(diag['winner_hit_rate'], rates[winner])
        score = Decimal('.6') + Decimal('.3') * rates[winner] + bonus
        close(detail['scores'][winner], score)
    return detail, outcome, bonus


def resources(metrics, card):
    assert metrics['distribution_version'] == '1.1.0' and metrics['seed'] == card['seed']
    assert metrics['python_version'] == [3, 10, 12] and metrics['python_executable'] == PYTHON
    assert metrics['includes_first_model_load'] is True and metrics['model_warmup'] is False
    affinity = metrics['cpu_affinity']
    assert len(affinity) == len(set(affinity)) == 4 and all(type(v) is int and v >= 0 for v in affinity)
    rss = metrics['peak_rss_bytes']
    assert type(rss) is int and 0 < rss < Decimal('7.5') * 1024**3
    assert set(metrics['team_action_seconds']) == {'Red', 'Blue'}
    maximum, first = {}, {}
    for color, times in metrics['team_action_seconds'].items():
        assert times and all(0 <= decimal(t) < 3 for t in times)
        first[color], maximum[color] = float(times[0]), float(max(times))
    return maximum, first


def policies(metrics, card, campaign):
    maps = metrics['policy_packages']
    assert set(maps) == {'Red', 'Blue'} and not set(maps['Red']) & set(maps['Blue'])
    counts = {}
    for color, entries in maps.items():
        assert entries and isinstance(entries, dict)
        counts[color] = len(entries)
        for full_name, proof in entries.items():
            assert isinstance(full_name, str) and full_name.split('_', 1)[0] == color
            if color == card['color']:
                expected = ('FinalL50.CpuPolicy', 'work/eval/FinalL50/__init__.py', campaign['l50_files']['__init__.py'])
            elif card['opponent'] == 'H4':
                expected = ('H4.H4Policy', 'work/eval/H4/__init__.py', campaign['bundle_files']['payload/eval/H4/__init__.py'])
            else:
                expected = ('Agents.BenchMark.DummyPolicy', 'work/eval/Agents/BenchMark/__init__.py', campaign['bundle_files']['payload/eval/Agents/BenchMark/__init__.py'])
            assert (proof['class'], proof['module_file'], proof['module_sha256']) == expected
    proof,=metrics['static_mask_scope'].values()
    assert proof['restored'] is True and proof['source_sha256']==campaign['torch_internal_ast_sha256']
    assert all(type(proof[k]) is int for k in ('entries','exits','static_calls','fallback_calls'))
    assert proof['entries']==proof['exits']>0 and proof['static_calls']>0 and proof['fallback_calls']==0
    return counts


def inspect_job(job, campaign, contents):
    dest = SOURCE / job['name']
    archive = dest / 'recovered'
    inv, api = inventory(archive), api_evidence(job, campaign, archive)
    roots = [p for p in (archive / 'files').iterdir() if p.is_dir()]
    assert len(roots) == 1 and roots[0].name.startswith(job['run_prefix'])
    run = roots[0]
    state = run_files(run, campaign, job)
    probe_and_zip(run, campaign, contents)
    assert len(state['completed_matches']) == len(job['schedule'])
    rows, directories = [], set()
    for card, stored in zip(job['schedule'], state['completed_matches']):
        relative = Path(stored['directory'])
        assert relative.parent == Path('matches') and relative.name not in directories
        directories.add(relative.name)
        path = run / relative
        assert read(path / 'card.json') == stored['card'] == card
        log = (path / 'match.log').read_text()
        assert not any(s in log for s in ('TimeOut', 'Traceback (most recent call last)', 'MemoryLimitExceed'))
        raw, metrics = read(path / '0/validation_results.json', decimals=True), read(path / 'metrics.json', decimals=True)
        detail, outcome, bonus = score_check(raw, card)
        maximum, first = resources(metrics, card)
        assert metrics['rng_seed_sources'] == campaign['rng_seed_sources']
        count = policies(metrics, card, campaign)
        checked = read(path / 'check.json')
        assert checked['verification_python'] == [3, 10, 12] and checked['verification_executable'] == PYTHON
        for saved in (stored, checked):
            assert saved['card'] == card and saved['status'] == 'passed'
            assert saved['diagnostic_schema'] == 'v1.1.0-hit-events-v1'
            assert saved['end_reason'] == detail['endReason'] and saved['peak_rss_bytes'] == metrics['peak_rss_bytes']
            for color in ('Red', 'Blue'):
                assert decimal(saved['scores'][color]) == detail['scores'][color]
                assert decimal(saved['max_action_seconds'][color]) == decimal(maximum[color])
        config = read(path / '0/validation_results.json')['details']
        config, = config.values()
        initial = {color: config['config']['AssetConfigDispatcher'][color + 'InitialState'] for color in ('Red', 'Blue')}
        fingerprint = hashlib.sha256(json.dumps(initial, sort_keys=True, allow_nan=False).encode()).hexdigest()
        rows.append(dict(card=card, own_score=float(detail['scores'][card['color']]), outcome=outcome,
            end_reason=detail['endReason'], error=False, first_action_seconds=first,
            max_action_seconds=maximum, peak_rss_bytes=metrics['peak_rss_bytes'], cpu_affinity=metrics['cpu_affinity'],
            policy_full_names_verified=count, initial_conditions_sha256=fingerprint,
            independent_time_bonus_decimal=str(bonus), raw_result_sha256=digest(path / '0/validation_results.json'),
            metrics_sha256=digest(path / 'metrics.json')))
    assert {p.name for p in (run / 'matches').iterdir() if p.is_dir()} == directories
    return dict(job=job['job'], api=api, inventory=inv, run_directory=str(run.relative_to(ROOT)), matches=rows)


def audit():
    assert sys.version_info[:2] == (3, 10)
    campaign = read(SOURCE / 'campaign.json')
    missing = [j['name'] for j in campaign['jobs'] if not (SOURCE / j['name'] / 'recovery_report.json').is_file()]
    if missing:
        return dict(status='awaiting_original_outputs', pending_jobs=missing, submission_zip_offline_verified=False,
            performance_samples_added=0, submitted=False)
    source = frozen_sources(campaign)
    original = ROOT / campaign['l50_zip_path']
    desktop = Path(campaign['desktop_zip_path'])
    contents = zip_contents(original, campaign)
    assert zip_contents(desktop, campaign) == contents and desktop.read_bytes() == original.read_bytes()
    with localcontext() as context:
        context.prec = 60
        jobs = [inspect_job(job, campaign, contents) for job in campaign['jobs']]
    rows = [row for job in jobs for row in job['matches']]
    assert len(rows) == len({(r['card']['condition'], r['card']['color'], r['card']['seed']) for r in rows}) == 4
    for color in ('Red', 'Blue'):
        assert len({r['initial_conditions_sha256'] for r in rows if r['card']['color'] == color}) == 1
    aggregate = read(SOURCE / 'aggregate.json')
    assert aggregate['status'] == 'complete' and aggregate['verified_matches'] == 4 and aggregate['error_matches'] == 0
    assert aggregate['submission_zip_offline_verified'] is True and aggregate['performance_samples_added'] == 0
    assert aggregate['submitted'] is False and aggregate['l50_zip_sha256'] == campaign['l50_zip_sha256']
    assert [r['card'] for r in rows] == [r['card'] for r in aggregate['matches']]
    for independent, saved in zip(rows, aggregate['matches']):
        for key in ('own_score', 'outcome', 'end_reason', 'error', 'max_action_seconds', 'peak_rss_bytes', 'initial_conditions_sha256'):
            assert independent[key] == saved[key], key
        assert independent['first_action_seconds'][independent['card']['color']] == saved['first_action_seconds']
    return dict(status='independent_l50_final_zip_raw_verified', observed_at=datetime.now(timezone.utc).isoformat(),
        campaign_id=campaign['campaign_id'], source_campaign=str(SOURCE.relative_to(ROOT)), source=source,
        completed_matches_verified=4, error_matches=0, inventory_files=sum(j['inventory']['files'] for j in jobs),
        inventory_bytes=sum(j['inventory']['bytes'] for j in jobs), jobs=jobs, matches=rows,
        l50_zip_sha256=digest(original), l50_zip_bytes=original.stat().st_size, l50_files_sha256=campaign['l50_files'],
        desktop_sha256=digest(desktop), desktop_sha_equal=True, actual_policy_packages_verified=True,
        four_function_native_probe_evidence_verified=True, submission_zip_offline_verified=True,
        max_action_seconds=max(max(r['max_action_seconds'].values()) for r in rows),
        first_action_seconds_max=max(max(r['first_action_seconds'].values()) for r in rows),
        peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows), distribution_version='1.1.0',
        performance_samples_added=0, performance_matches_added=0, old_environment_matches_added=0,
        submitted=False, public_server_verified=False, auto_adopt=False, candidate_selected=False,
        local_native_execution=False, native_torch_ray_imports=0, external_requests=0,
        known_dependency_conflicts=campaign['bundle_environment']['known_dependency_conflicts'],
        audit_source_sha256=digest(Path(__file__)), limitations=[
            '固定新版Kaggle CPU4/offlineでの梱包・実行確認。4戦を性能再評価に加算しない。',
            '監視器が保存した最新GET証拠を検査した。独立監査自身の外部GET/POSTは0。',
            '投稿サーバーの実wheel、受理、ランキング、最終Agent選択は未確認。'])


def result_markdown(result):
    lines = ['# L50最終ZIPの新版オフライン4戦・独立監査', '',
        '全4戦の回収原票を別stdlib実装で再検査し、梱包・実行確認に合格。対戦エラー0。',
        '性能への標本追加0、実投稿なし。勝敗は動作検査の合格条件に使っていない。', '',
        f"確認日時: {result['observed_at']}。保存source commit `{COMMIT}`。", '',
        f"全{result['inventory_files']}原本・{result['inventory_bytes']:,} bytesのinventoryと全SHAを照合。",
        '248/249各保存版1・実4セル・固定image・CPU/Private/Internet Off・Input226版1/新版Dataset版1を照合。',
        '最新GET証拠は監視器が保存したlaunch/latest-*とAPI原本を使用し、本監査は外部通信しない。', '',
        f"最終ZIP {result['l50_zip_bytes']:,} bytes、SHA256 `{result['l50_zip_sha256']}`。",
        'CRC/flat/内部13SHA、Desktopコピー、実FinalL50展開先、4関数実呼出し/resetの証拠と',
        '各試合のactualPolicyのclass/module_file/SHAを照合。元L50/重みと短縮候補2ファイルのSHAも固定条件と一致。', '',
        '| 相手 | L50陣営 | 得点 | 勝敗 | 初回行動 秒 | 両軍行動最大 秒 | RSS GiB |',
        '|---|---|---:|---|---:|---:|---:|']
    for row in result['matches']:
        card = row['card']
        outcome = next(k for k, v in row['outcome'].items() if v)
        outcome = {'win': '勝', 'loss': '敗', 'draw': '分'}[outcome]
        lines.append(f"| {card['condition']} | {card['color']} | {row['own_score']:.9f} | {outcome} | "
            f"{row['first_action_seconds'][card['color']]:.9f} | {max(row['max_action_seconds'].values()):.9f} | {row['peak_rss_bytes']/1024**3:.6f} |")
    lines += ['', f"初回込み両軍行動最大 {result['max_action_seconds']:.9f}秒、最大RSS {result['peak_rss_bytes']/1024**3:.6f} GiB。",
        '各試合は別cold process、warmupなし。全呼出し3秒未満・RSS7.5GiB未満・CPU4、',
        'L50自身のScope実呼出し/復元/entries=exits/fixed ASTを確認。',
        '原Hit/発射数・spent_timeから60桁Decimalで得点とtime bonusを独立再計算し、保存集計と一致。', '',
        'この結果は固定新版Kaggleでの提出物確認。投稿サーバーの実wheel/受理/ランキング/選択は未確認。',
        '既知TensorFlow dependency metadata競合2件は環境原票のまま保持している。',
        '監査では既存検査器をimportせず、Torch/ASRC/Ray/モデル/pickleの実行・新規対戦・外部GET/POSTは0。', '',
        '[独立検証JSON](verification.json) / [監査ソース](audit.py)', '']
    return '\n'.join(lines)


def selftest():
    def refuse(function):
        try:
            function()
        except (AssertionError, ValueError, KeyError, zipfile.BadZipFile):
            return
        raise AssertionError('異常fixtureを受理しました')
    campaign = read(SOURCE / 'campaign.json')
    assert frozen_sources(campaign)['commit'] == COMMIT
    zip_contents(ROOT / campaign['l50_zip_path'], campaign)
    base = ROOT / 'experiments/2026-10-12_simulator-v110-cpu-smoke/recovered/files/v110_cpu_smoke_20261011T174313Z_c28c9d/matches/00_BenchMark_BenchMark_Red'
    raw, metrics = read(base / '0/validation_results.json', True), read(base / 'metrics.json', True)
    card = dict(color=raw['own'], seed=metrics['seed'])
    with localcontext() as context:
        context.prec = 60
        score_check(raw, card)
        resources(metrics, card)
        for kind in ('score', 'error', 'outcome'):
            bad = copy.deepcopy(raw)
            if kind == 'score':
                next(iter(bad['details'].values()))['scores']['Red'] = Decimal('.123')
            elif kind == 'error':
                next(iter(bad['details'].values()))['error'] = True
            else:
                bad['win'] = True
            refuse(lambda: score_check(bad, card))
    for key, value in [('peak_rss_bytes', 0), ('peak_rss_bytes', int(7.5 * 1024**3)), ('cpu_affinity', [0, 1]), ('model_warmup', True)]:
        bad = copy.deepcopy(metrics)
        bad[key] = value
        refuse(lambda: resources(bad, card))
    for times in ([], [Decimal(3)], [Decimal('NaN')]):
        bad = copy.deepcopy(metrics)
        bad['team_action_seconds']['Red'] = times
        refuse(lambda: resources(bad, card))
    metadata = read(SOURCE / 'job01/launch/latest-metadata.json')
    settings(metadata, campaign['jobs'][0], campaign)
    for key, value in [('isPrivate', False), ('enableInternet', True), ('enableGpu', True), ('currentVersionNumber', 2), ('dockerImage', 'latest')]:
        refuse(lambda k=key, v=value: settings(dict(metadata, **{k: v}), campaign['jobs'][0], campaign))
    with tempfile.TemporaryDirectory(prefix='l50_independent_audit_') as temporary:
        tmp = Path(temporary)
        z = tmp / 'test.zip'
        z.write_bytes((ROOT / campaign['l50_zip_path']).read_bytes() + b'fixture-tamper')
        refuse(lambda: zip_contents(z, campaign))
        for name in API_FILES:
            (tmp / name).write_text('{}')
        write(tmp / 'output-index.json', [dict(fileName='run/test.json')])
        write(tmp / 'files/run/test.json', dict(fixture=True))
        records = {'files/run/test.json': dict(bytes=(tmp / 'files/run/test.json').stat().st_size, sha256=digest(tmp / 'files/run/test.json'))}
        records.update({'api/' + name: dict(bytes=(tmp / name).stat().st_size, sha256=digest(tmp / name)) for name in API_FILES})
        write(tmp / 'inventory.json', records)
        assert inventory(tmp)['files'] == 7
        (tmp / 'files/run/test.json').write_text('{}')
        refuse(lambda: inventory(tmp))
        (tmp / 'nan.json').write_text('{"bad":NaN}')
        refuse(lambda: read(tmp / 'nan.json'))
    assert not any(name in sys.modules for name in ('torch', 'ray', 'ASRCAISim1'))
    result = dict(status='independent_audit_selftests_passed', groups=6, native_execution=False,
        external_requests=0, real_matches_executed=0, audit_source_sha256=digest(Path(__file__)))
    write(HERE / 'selftest.json', result)
    print('独立監査stdlib軽量6群合格。native・外部通信・実対戦0。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        selftest()
    else:
        result = audit()
        if result['status'] != 'independent_l50_final_zip_raw_verified':
            print(json.dumps(result, ensure_ascii=False))
            sys.exit(2)
        write(HERE / 'verification.json', result)
        (HERE / 'result.md').write_text(result_markdown(result))
        print('独立監査合格:', result['completed_matches_verified'], '戦', result['inventory_files'], '原本', result['inventory_bytes'], 'bytes')
