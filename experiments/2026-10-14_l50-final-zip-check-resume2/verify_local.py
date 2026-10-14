"""実ZIPと旧原票を使うfixture/異常系検査。実対戦・native・外部通信なし。"""
import ast
import copy
import importlib.util
import shutil
import sys
import tempfile
import types
import zipfile
from unittest.mock import patch
from common import *
import verify_job as verifier


def rejects(function):
    try:
        function()
    except (AssertionError, ValueError, RuntimeError, FileNotFoundError, KeyError,
            zipfile.BadZipFile):
        return
    raise AssertionError('異常データを受理しました')


def seal(run, state):
    output = {str(p.relative_to(run)): sha(p) for p in run.rglob('*') if p.is_file()
              and '__pycache__' not in p.parts and p.name not in ('summary.json', 'output_sha256.json')}
    save(run / 'output_sha256.json', output)
    state['output_sha256_manifest'] = sha(run / 'output_sha256.json')
    save(run / 'summary.json', state)


def fixture_probe(run, campaign):
    return dict(status='passed', python_version=[3, 10, 12], python_executable=VENV,
        module_file='work/eval/FinalL50/__init__.py', files_sha256=campaign['l50_files'],
        zip_sha256=campaign['l50_zip_sha256'], zip_name=campaign['l50_zip_name'],
        zip_bytes=campaign['l50_zip_bytes'],
        called_functions=['getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'],
        is_single_asset=True, agent_class='FinalL50.R8ContestPyAgentSample01.R8ContestPyAgentSample01', policy_class='FinalL50.CpuPolicy',
        model_config=read(run / 'work/eval/FinalL50/agent_config.json'), reset_called=True,
        static_mask_source_sha256=campaign['torch_internal_ast_sha256'],weight_sha256=campaign['l50_files']['model.pth'],
        model_warmup=False, policy_step_called=False)


def fixture_packages(card, campaign):
    result={}
    for color in ('Red','Blue'):
        if color==card['color']:
            klass,path,digest='FinalL50.CpuPolicy','work/eval/FinalL50/__init__.py',campaign['l50_files']['__init__.py']
        elif card['opponent']=='H4':
            klass,path,digest='H4.H4Policy','work/eval/H4/__init__.py',campaign['bundle_files']['payload/eval/H4/__init__.py']
        else:
            klass,path,digest='Agents.BenchMark.DummyPolicy','work/eval/Agents/BenchMark/__init__.py',campaign['bundle_files']['payload/eval/Agents/BenchMark/__init__.py']
        result[color]={color+'_fixture_1':{'class':klass,'module_file':path,'module_sha256':digest}}
    return result


def make_fixture(run, job, campaign):
    """元新版原票をコピーしてカードを置換。fake証拠を実検証数へ加算しない。"""
    run.mkdir(parents=True)
    for name in campaign['bundle_files']:
        if name.startswith('payload/'):
            dest = run / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(FROZEN / name, dest)
    shutil.copytree(FROZEN.parent / 'payload/eval/SubmissionAgent', run / 'payload/eval/SubmissionAgent')
    shutil.copytree(run / 'payload/eval', run / 'work/eval')
    (run / 'helpers').mkdir()
    for name in campaign['helpers_sha256']:
        source = HERE / name if (HERE / name).exists() else FROZEN / 'helpers' / name
        shutil.copy2(source, run / 'helpers' / name)
    shutil.copy2(FROZEN / 'bundle_manifest.json', run / 'input_bundle_manifest.json')
    save(run / 'campaign.json', campaign)
    save(run / 'job.json', job)
    save(run / 'distribution_manifest.json', campaign['distribution'])
    save(run / 'environment.json', campaign['bundle_environment'])
    (run / 'submission').mkdir()
    shutil.copy2(ROOT / 'submissions' / campaign['l50_zip_name'], run / 'submission' / campaign['l50_zip_name'])
    with zipfile.ZipFile(run / 'submission' / campaign['l50_zip_name']) as archive:
        archive.extractall(run / 'work/eval/FinalL50')
    save(run / 'l50_probe.json', fixture_probe(run, campaign))
    spec = importlib.util.spec_from_file_location('l50_fixture_checker', MIGRATION / 'check_result.py')
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    base = FROZEN.parent / 'matches/00_BenchMark_BenchMark_Red'
    state = dict(status='job_complete_pending_recovery', campaign_id=campaign['campaign_id'], job=job['job'],
        error_matches=0, active_match=None, auto_adopt=False, candidate_selected=False, old_environment_matches_added=0,
        runtime_sha256=campaign['runtime_sha256'], environment=campaign['bundle_environment'], completed_matches=[])
    for index, card in enumerate(job['schedule']):
        path = run / 'matches' / f'{index:02d}'
        (path / '0').mkdir(parents=True)
        raw = read(base / '0/validation_results.json')
        metrics = read(base / 'metrics.json')
        raw.update(own=card['color'], win=int(card['color'] == 'Blue'), loss=int(card['color'] == 'Red'))
        detail, = raw['details'].values()
        detail['config']['seed'] = card['seed']
        from static_mask import EXPECTED_AST_SHA256
        scopes = {'fixture_policy': dict(restored=True, entries=4, exits=4, static_calls=8,
            fallback_calls=0, source_sha256=EXPECTED_AST_SHA256)}
        metrics.update(seed=card['seed'], rng_seed_sources=campaign['rng_seed_sources'],
            static_mask_scope=scopes, policy_packages=fixture_packages(card, campaign))
        save(path / '0/validation_results.json', raw)
        save(path / 'metrics.json', metrics)
        save(path / 'card.json', card)
        shutil.copy2(base / 'match.log', path / 'match.log')
        checked = checker.check_result(path, card)
        checked.update(verification_python=[3, 10, 12], verification_executable=VENV)
        save(path / 'check.json', checked)
        state['completed_matches'].append(dict(checked, directory=str(path.relative_to(run))))
    seal(run, state)
    return state


def mutate_json(path, mutate, run, state, job, campaign):
    """manifestを再封印しても意味の不一致が拒否されることを確認する。"""
    original = path.read_bytes()
    data = read(path)
    mutate(data)
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=True) + '\n')
    seal(run, state)
    rejects(lambda: verifier.verify_run(run, job, campaign))
    path.write_bytes(original)
    seal(run, state)


def seal_archive(archive):
    names = ['files/' + item['fileName'] for item in read(archive / 'output-index.json')]
    inventory = {name: dict(bytes=(archive / name).stat().st_size, sha256=sha(archive / name)) for name in names}
    inventory.update({'api/' + name: dict(bytes=(archive / name).stat().st_size, sha256=sha(archive / name))
                      for name in API_RECORDS})
    save(archive / 'inventory.json', inventory)


def make_archive(tmp, run, job, campaign):
    dest = tmp / job['name']
    archive = dest / 'recovered'
    actual = archive / 'files' / (job['run_prefix'] + 'fixture')
    shutil.copytree(run, actual)
    metadata = dict(id=123, language='python', kernelType='notebook', isPrivate=True,
        enableGpu=False, enableTpu=False, enableInternet=False,
        kernelDataSources=[campaign['kernel_input']], datasetDataSources=[campaign['dataset_input']],
        competitionDataSources=[], modelDataSources=[], currentVersionNumber=1, dockerImage=campaign['docker_image'])
    save(archive / 'metadata.json', metadata)
    save(archive / 'status.json', dict(status='complete'))
    save(archive / 'notebook.ipynb', read(ROOT / job['notebook']))
    save(archive / 'kernel-log.json', [])
    (archive / 'kernel-log.txt').write_text('fixture only\n')
    files = sorted(str(p.relative_to(archive / 'files')) for p in actual.rglob('*') if p.is_file())
    save(archive / 'output-index.json', [dict(fileName=name) for name in files])
    request = dict(metadata)
    request.pop('currentVersionNumber')
    request.update(slug=OWNER + '/' + job['slug'], sessionTimeoutSeconds=job['timeout_seconds'],
        text=json.dumps(read(ROOT / job['notebook']), ensure_ascii=False), dockerImagePinningType='original')
    save(dest / 'launch/request.json', request)
    save(dest / 'launch/accepted.json', dict(kernel_id=123, version=1))
    save(dest / 'launch/post.json', dict(request_sha256=hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()))
    seal_archive(archive)
    return dest, archive


def check_package_capture(run):
    """本体のnested計測関数だけをstub実行し、両側Policy共有dictからの色選択を検査。"""
    tree = ast.parse((HERE / 'validate_seeded.py').read_text())
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
    measured = next(node for node in main.body if isinstance(node, ast.FunctionDef) and node.name == 'measured')
    code = compile(ast.Module(body=[copy.deepcopy(measured)], type_ignores=[]), 'validate_seeded_nested_fixture', 'exec')
    packages, times, scopes, called = {'Red': {}, 'Blue': {}}, {'Red': [], 'Blue': []}, {}, []
    red_module, blue_module = types.ModuleType('FinalL50'), types.ModuleType('Agents.BenchMark')
    red_module.__file__ = str(run / 'work/eval/FinalL50/__init__.py')
    blue_module.__file__ = str(run / 'work/eval/Agents/BenchMark/__init__.py')
    red_policy = type('CpuPolicy', (), {'__module__': 'FinalL50'})()
    blue_policy = type('DummyPolicy', (), {'__module__': 'Agents.BenchMark'})()
    policies = {'Policy_0': red_policy, 'Policy_1': blue_policy}
    red_name, blue_name = 'Red_0_1:Agent_0:Policy_0', 'Blue_1_1:Agent_1:Policy_1'
    observations = {red_name: {}, blue_name: {}}
    mapped = {red_name: 'Policy_0', blue_name: 'Policy_1'}
    def original(args, time_out):
        assert args[0] is policies and args[8] is observations and time_out == 3.0
        called.append(args[-1])
        return {'fixture': args[-1]}
    elapsed = iter([0., .1, .2, .3])
    namespace = dict(original=original, time=types.SimpleNamespace(perf_counter=lambda: next(elapsed)),
        times=times, scopes=scopes, policy_packages=packages, run_root=run, sys=sys, Path=Path)
    exec(code, namespace)
    with patch.dict(sys.modules, {'FinalL50': red_module, 'Agents.BenchMark': blue_module}):
        for color in ('Red', 'Blue'):
            args = (policies, {}, {}, {}, {}, {}, {}, mapped.__getitem__, observations, color)
            assert namespace['measured'](args, 3.0) == {'fixture': color}
    assert called == ['Red', 'Blue'] and len(times['Red']) == len(times['Blue']) == 1 and not scopes
    assert set(packages['Red']) == {red_name} and set(packages['Blue']) == {blue_name}
    assert not set(packages['Red']) & set(packages['Blue'])
    assert packages['Red'][red_name] == {'class': 'FinalL50.CpuPolicy',
        'module_file': 'work/eval/FinalL50/__init__.py', 'module_sha256': sha(Path(red_module.__file__))}
    assert packages['Blue'][blue_name] == {'class': 'Agents.BenchMark.DummyPolicy',
        'module_file': 'work/eval/Agents/BenchMark/__init__.py', 'module_sha256': sha(Path(blue_module.__file__))}


def check_exact_reconstruction(campaign):
    """Notebookの実ZIP再現コードをstdlibだけで実行し、全bytesを比較。"""
    spec=importlib.util.spec_from_file_location('l50_reconstruction_artifacts',FROZEN/'helpers/artifacts.py')
    artifacts=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(artifacts)
    source=read(HERE/'notebook_templates.json')['cells']['first']
    snippet=source[source.index('import zipfile'):source.index('state.update(submission_zip_sha256')]
    with tempfile.TemporaryDirectory(prefix='l50_exact_zip_') as temporary:
        out=Path(temporary)
        namespace=dict(OUT=out,SPEC=campaign,BUNDLE=FROZEN,HELPERS=HERE,REPO=out/'work/eval',
            hashlib=hashlib,sha=sha,extract_zip=artifacts.extract_zip)
        exec(compile(snippet,'l50_notebook_exact_reconstruction','exec'),namespace)
        recreated=out/'submission'/campaign['l50_zip_name']
        assert recreated.read_bytes()==(ROOT/campaign['l50_zip_path']).read_bytes()
        assert {p.name:sha(p) for p in (out/'work/eval/FinalL50').iterdir()}==campaign['l50_files']


def check_helper_references(notebook):
    """子process等から呼ぶ実helper名が埋込み一覧に存在することを確認。"""
    first=ast.parse(notebook['cells'][0]['source'])
    assignment=next(n for n in first.body if isinstance(n,ast.Assign) and
        any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))
    helper_files=ast.literal_eval(assignment.value)
    referenced=set()
    for cell in notebook['cells']:
        for node in ast.walk(ast.parse(cell['source'])):
            if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Div) and isinstance(node.left,ast.Name) and node.left.id=='HELPERS':
                if isinstance(node.right,ast.Name):
                    assert node.right.id=='name'  # 埋込み一覧を展開する既存のfor name,contentだけ。
                    continue
                assert isinstance(node.right,ast.Constant) and isinstance(node.right.value,str)
                name=node.right.value
                assert name in helper_files and name==Path(name).name, name
                referenced.add(name)
    assert {'probe_l50.py','restore_runtime.py','check_runtime.py','validate_seeded.py','check_result.py'} <= referenced
    return referenced


def check_actual_probe(run,campaign):
    """実Probeをnative部分だけstubにして実行し、不要な依存と保存処理を検査。"""
    import builtins
    source=(HERE/'probe_l50.py').read_text()
    tree=ast.parse(source)
    dependencies={n.module.split('.')[0] for n in tree.body if isinstance(n,ast.ImportFrom)}
    dependencies|={a.name.split('.')[0] for n in tree.body if isinstance(n,ast.Import) for a in n.names}
    assert dependencies <= {'importlib','json','pathlib','sys','artifacts'}
    artifacts_spec=importlib.util.spec_from_file_location('l50_probe_artifacts',FROZEN/'helpers/artifacts.py')
    artifacts=importlib.util.module_from_spec(artifacts_spec)
    artifacts_spec.loader.exec_module(artifacts)
    package=run/'work/eval/FinalL50'
    module=types.ModuleType('FinalL50')
    module.__file__=str(package/'__init__.py')
    args=read(package/'args.json')
    calls=[]
    klass=type('R8ContestPyAgentSample01',(),{'__module__':'FinalL50.R8ContestPyAgentSample01'})
    scope=types.SimpleNamespace(source_sha256=campaign['torch_internal_ast_sha256'],entries=0,exits=0,static_calls=0)
    policy_type=type('CpuPolicy',(),{'__module__':'FinalL50','reset':lambda self:calls.append('reset')})
    policy=policy_type();policy._static_mask_scope=scope
    def record(name,value):
        def invoke(given):
            assert given==args
            calls.append(name)
            return value
        return invoke
    module.getUserAgentClass=record('getUserAgentClass',klass)
    module.getUserAgentModelConfig=record('getUserAgentModelConfig',read(package/'agent_config.json'))
    module.isUserAgentSingleAsset=record('isUserAgentSingleAsset',True)
    module.getUserPolicy=record('getUserPolicy',policy)
    original_import=builtins.__import__
    def guarded_import(name,*args,**kwargs):
        if name.split('.')[0] in {'runtime','psutil','torch','ray','ASRCAISim1','numpy'}:
            raise ImportError('模擬CPU環境で追加依存を拒否: '+name)
        return original_import(name,*args,**kwargs)
    output=run/'actual_probe_fixture.json'
    namespace={'__name__':'l50_probe_fixture'}
    with patch.dict(sys.modules,{'FinalL50':module,'artifacts':artifacts}), \
         patch.object(sys,'argv',['probe_l50.py',str(run),str(output)]), \
         patch.object(sys,'version_info',(3,10,12,'final',0)), \
         patch.object(sys,'executable',VENV), \
         patch.object(builtins,'__import__',guarded_import):
        exec(compile(source,'actual_probe_l50_fixture','exec'),namespace)
        namespace['main']()
    assert calls==['getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy','reset']
    output.replace(run/'l50_probe.json')
    verifier.verify_l50_probe(run,campaign)


def verify():
    assert sys.version_info[:2] == (3, 10)
    campaign = plan()
    manifest = read(HERE / 'build_manifest.json')
    original = read(ROOT / 'experiments/2026-10-12_v110-baseline-resume/campaign.json')
    assert campaign['planned_matches'] == 4 and len(campaign['jobs']) == 2
    assert [len(job['schedule']) for job in campaign['jobs']] == [1, 3]
    assert [job['requires'] for job in campaign['jobs']] == [[], [1]]
    cards = [card for job in campaign['jobs'] for card in job['schedule']]
    assert [(c['condition'], c['color']) for c in cards] == [
        ('L50_BenchMark', 'Red'), ('L50_BenchMark', 'Blue'), ('L50_H4', 'Red'), ('L50_H4', 'Blue')]
    assert all(c['agent'] == 'FinalL50' and c['seed'] == 26101401 for c in cards)
    assert [c['opponent'] for c in cards] == ['Agents/BenchMark'] * 2 + ['H4'] * 2
    assert all(campaign[key] == original[key] for key in ('docker_image', 'runtime_sha256',
        'kernel_input', 'dataset_input', 'kernel_input_version', 'dataset_input_version',
        'bundle_manifest_sha256', 'bundle_files', 'bundle_environment', 'distribution',
        'agent_files', 'zip_name', 'zip_sha256', 'variants_sha256', 'rng_seed_sources',
        'action_seconds', 'memory_gib', 'shortening_proof_sha256', 'frozen_inputs_proof_sha256'))
    proof=read(HERE/'package_verification.json')
    assert campaign['l50_zip_sha256']==proof['zip_sha256']
    assert campaign['l50_zip_bytes']==proof['zip_bytes'] < 64*1024**2
    assert campaign['l50_files_sha256']==campaign['l50_files']
    expected=dict(campaign['agent_files'])
    expected['__init__.py']=sha(HERE/'candidate_agent.py')
    expected['static_mask.py']=sha(HERE/'static_mask.py')
    assert campaign['l50_files']==expected
    assert sha(HERE / 'campaign.json') == manifest['campaign_sha256']
    for job in campaign['jobs']:
        assert sha(ROOT / job['notebook']) == manifest['notebooks_sha256'][job['notebook']]
        notebook = read(ROOT / job['notebook'])
        assert len(code_hashes(notebook)) == 4
        check_helper_references(notebook)
        wrong=copy.deepcopy(notebook)
        wrong['cells'][1]['source']=wrong['cells'][1]['source'].replace("HELPERS/'probe_l50.py'","HELPERS/'probe_h4.py'")
        rejects(lambda: check_helper_references(wrong))
        for cell in notebook['cells']:
            if cell['cell_type'] == 'code':
                ast.parse(''.join(cell['source']) if isinstance(cell['source'], list) else cell['source'])
        joined = '\n'.join(''.join(c['source']) if isinstance(c['source'], list) else c['source'] for c in notebook['cells'])
        assert "--time-out', '3.0'" in joined and "--memory-limit', '7.5'" in joined
        assert "check_result.py" in joined and 'FinalL50' in joined
    assert campaign['variants_sha256'] == {name: sha(HERE / name) for name in ('candidate_agent.py', 'static_mask.py')}
    source = (HERE / 'validate_seeded.py').read_text()
    assert all(text in source for text in ('random.seed(seed)', 'np.random.seed(seed)', 'torch.manual_seed(seed)', 'policy_packages'))
    assert 'getUserPolicy(' not in source and 'torch.load(' not in source
    assert [j['job'] for j in ready_jobs(campaign, set(), [], set(), False)] == [1]
    assert [j['job'] for j in ready_jobs(campaign, {1}, [], {1}, False)] == [2]
    assert not ready_jobs(campaign, {1}, [], {1}, True)
    check_exact_reconstruction(campaign)
    with tempfile.TemporaryDirectory(prefix='l50_final_zip_checks_') as temporary:
        tmp = Path(temporary)
        fixtures = []
        for job in campaign['jobs']:
            run = tmp / ('raw_' + job['name'])
            state = make_fixture(run, job, campaign)
            check_actual_probe(run,campaign)
            seal(run,state)
            assert len(verifier.verify_run(run, job, campaign)) == len(job['schedule'])
            fixtures.append((run, state, job))
        check_package_capture(fixtures[0][0])
        run, state, job = fixtures[1]
        first = run / state['completed_matches'][0]['directory']
        raw_path, metrics_path = first / '0/validation_results.json', first / 'metrics.json'
        mutate_json(raw_path, lambda data: next(iter(data['details'].values())).__setitem__('error', True), run, state, job, campaign)
        mutate_json(raw_path, lambda data: next(iter(data['details'].values()))['scores'].__setitem__('Red', float('nan')), run, state, job, campaign)
        for field, value in [('model_warmup', True), ('includes_first_model_load', False),
            ('peak_rss_bytes', 0), ('peak_rss_bytes', int(7.5 * 1024**3)), ('seed', 0), ('cpu_affinity', [0, 1])]:
            mutate_json(metrics_path, lambda data, f=field, v=value: data.__setitem__(f, v), run, state, job, campaign)
        for values in ([3.0], [], [float('nan')]):
            mutate_json(metrics_path, lambda data, v=values: data['team_action_seconds'].__setitem__(job['schedule'][0]['color'], v), run, state, job, campaign)
        for field, value in [('class', 'H4.H4Policy'), ('module_file', 'work/eval/H4/__init__.py'), ('module_sha256', 'wrong')]:
            mutate_json(metrics_path, lambda data, f=field, v=value:
                next(iter(data['policy_packages']['Blue'].values())).__setitem__(f, v), run, state, job, campaign)
        mutate_json(metrics_path, lambda data: data['policy_packages'].__setitem__('Blue', {}), run, state, job, campaign)
        mutate_json(run / 'l50_probe.json', lambda data: data.__setitem__('reset_called', False), run, state, job, campaign)
        mutate_json(run / 'l50_probe.json', lambda data: data.__setitem__('called_functions', ['getUserPolicy']), run, state, job, campaign)
        mutate_json(run / 'l50_probe.json', lambda data: data.__setitem__('model_config', {}), run, state, job, campaign)
        l50_index = next(i for i, card in enumerate(job['schedule']) if card['opponent'] == 'H4')
        l50_metrics = run / state['completed_matches'][l50_index]['directory'] / 'metrics.json'
        for field, value in [('restored', False), ('exits', 3), ('entries', 0), ('static_calls', 0),
            ('fallback_calls', 1), ('source_sha256', 'wrong')]:
            mutate_json(l50_metrics, lambda data, f=field, v=value:
                next(iter(data['static_mask_scope'].values())).__setitem__(f, v), run, state, job, campaign)
        mutate_json(l50_metrics, lambda data: data.__setitem__('static_mask_scope', {}), run, state, job, campaign)
        mutate_json(first / 'check.json', lambda data: data.__setitem__('scores', {'Red': .5, 'Blue': .5}), run, state, job, campaign)
        original_state = copy.deepcopy(state)
        state['completed_matches'] = []
        seal(run, state)
        rejects(lambda: verifier.verify_run(run, job, campaign))
        state = original_state
        seal(run, state)
        for relative in ('submission/' + campaign['l50_zip_name'], 'work/eval/FinalL50/__init__.py', 'work/eval/SubmissionAgent/__init__.py'):
            path = run / relative
            original_bytes = path.read_bytes()
            path.write_bytes(original_bytes + b'\n# fixture tamper\n')
            seal(run, state)
            rejects(lambda: verifier.verify_run(run, job, campaign))
            path.write_bytes(original_bytes)
            seal(run, state)
        fake_root = tmp / 'fake_root'
        (fake_root / 'submissions').mkdir(parents=True)
        (fake_root / 'submissions' / campaign['l50_zip_name']).write_bytes(b'wrong local original')
        with patch.object(verifier, 'ROOT', fake_root):
            rejects(lambda: verifier.verify_l50_zip(run, campaign))
        (run / 'work/eval/FinalL50/extra.py').write_text('# unexpected fixture\n')
        seal(run, state)
        rejects(lambda: verifier.verify_run(run, job, campaign))
        (run / 'work/eval/FinalL50/extra.py').unlink()
        seal(run, state)
        assert len(verifier.verify_run(run, job, campaign)) == 3
        dest, archive = make_archive(tmp, run, job, campaign)
        with patch.object(verifier, 'directory', lambda unused: dest):
            report = verifier.verify_job(job)
            assert report['completed_matches_verified'] == 3 and report['l50_zip_verified']
            assert report['l50_probe_verified'] and report['policy_packages_verified']
            assert report['performance_matches_added'] == 0 and report['submitted'] is False
            metadata_path = archive / 'metadata.json'
            original_metadata = metadata_path.read_bytes()
            for field, value in [('isPrivate', False), ('enableInternet', True), ('enableGpu', True), ('enableTpu', True),
                ('currentVersionNumber', 2), ('kernelDataSources', []), ('datasetDataSources', []), ('dockerImage', 'latest')]:
                data = read(metadata_path)
                data[field] = value
                save(metadata_path, data)
                seal_archive(archive)
                rejects(lambda: verifier.verify_job(job))
                metadata_path.write_bytes(original_metadata)
                seal_archive(archive)
            original_status = (archive / 'status.json').read_bytes()
            save(archive / 'status.json', dict(status='error'))
            seal_archive(archive)
            rejects(lambda: verifier.verify_job(job))
            (archive / 'status.json').write_bytes(original_status)
            seal_archive(archive)
            assert verifier.verify_job(job)['completed_matches_verified'] == 3
        original_output = read(archive / 'output-index.json')
        save(archive / 'output-index.json', original_output + original_output[:1])
        rejects(lambda: verifier.verify_inventory(archive))
        save(archive / 'output-index.json', original_output)
        (archive / 'files/unindexed.txt').write_text('fixture only\n')
        rejects(lambda: verifier.verify_inventory(archive))
        (archive / 'files/unindexed.txt').unlink()
        verifier.verify_inventory(archive)
        # 空Outputのerrorも原本として保持するが、成功集計へは変換しない。
        empty = tmp / 'empty/recovered'
        empty.mkdir(parents=True)
        for name in API_RECORDS:
            shutil.copy2(archive / name, empty / name)
        save(empty / 'output-index.json', [])
        save(empty / 'status.json', dict(status='error'))
        seal_archive(empty)
        assert len(verifier.verify_inventory(empty)) == len(API_RECORDS)
        with patch.object(verifier, 'directory', lambda unused: empty.parent):
            rejects(lambda: verifier.verify_job(job))
        from aggregate import aggregate
        import remote
        import controller
        reports = [dict(status='job_complete_raw_verified', campaign_id=campaign['campaign_id'], job=j['job'],
            completed_matches_verified=len(j['schedule']), error_matches=0,
            matches=verifier.verify_run(r, j, campaign), l50_zip_verified=True, l50_probe_verified=True,
            policy_packages_verified=True, l50_zip_sha256=campaign['l50_zip_sha256'],
            l50_files_sha256=campaign['l50_files'], performance_matches_added=0, submitted=False)
            for r, unused, j in fixtures]
        assert aggregate([], campaign)['submission_zip_offline_verified'] is False
        assert aggregate(reports[:1], campaign)['submission_zip_offline_verified'] is False
        final = aggregate(reports, campaign)
        assert final['verified_matches'] == 4 and final['submission_zip_offline_verified'] is True
        assert final['performance_samples_added'] == 0 and final['submitted'] is False
        rejects(lambda: aggregate(reports + reports[:1], campaign))
        for field, value in [('l50_zip_verified', False), ('l50_probe_verified', False),
            ('policy_packages_verified', False), ('l50_zip_sha256', 'wrong'),
            ('l50_files_sha256', {}), ('performance_matches_added', 1), ('submitted', True)]:
            bad = copy.deepcopy(reports)
            bad[0][field] = value
            rejects(lambda: aggregate(bad, campaign))
        for field, value in [('own_score', 'NaN'), ('error', True), ('max_action_seconds', {'Red': 3.1, 'Blue': .1})]:
            bad = copy.deepcopy(reports)
            bad[0]['matches'][0][field] = value
            rejects(lambda: aggregate(bad, campaign))
        bad = copy.deepcopy(reports)
        bad[0]['matches'][0]['card']['seed'] += 1
        rejects(lambda: aggregate(bad, campaign))
        # 受理応答消失後の再POSTを拒否し、errorの空原本はGET回収できる。
        transport = tmp / 'transport'
        first_job = campaign['jobs'][0]
        notebook_path = transport / first_job['notebook']
        save(notebook_path, read(ROOT / first_job['notebook']))
        save(transport / 'build_manifest.json', dict(notebooks_sha256={first_job['notebook']: sha(notebook_path)}))
        calls = []
        def lost_acceptance(request, **kwargs):
            calls.append(request)
            raise TimeoutError('fixture response lost')
        with patch.object(remote, 'HERE', transport), patch.object(remote, 'ROOT', transport), \
             patch.object(remote, 'directory', lambda unused: transport / 'job01'), \
             patch.object(remote, 'require_saved', lambda: None), patch.object(remote, 'preflight', lambda *unused: None), \
             patch.object(remote.urllib.request, 'urlopen', lost_acceptance):
            try:
                remote.push(first_job, 'fixture-placeholder')
            except TimeoutError:
                pass
            rejects(lambda: remote.push(first_job, 'fixture-placeholder'))
        assert len(calls) == 1 and (transport / 'job01/launch/post_once.lock').exists()
        assert not (transport / 'job01/launch/accepted.json').exists()
        with patch.object(remote, 'directory', lambda unused: transport / 'empty'), \
             patch.object(remote, 'current', lambda *unused: (dict(status='error'),
                dict(metadata=read(archive / 'metadata.json'), blob=dict(source='{}')))), \
             patch.object(remote, 'fetch_files', lambda *unused: ([], '[]')):
            assert remote.archive(first_job, 'fixture-placeholder') is None
            assert len(verifier.verify_inventory(transport / 'empty/recovered')) == len(API_RECORDS)
        # POST受理不明で新規停止した後も、すでに開始済みの他jobをGET回収する。
        control = tmp / 'control'
        save(control / 'job01/launch/post_once.lock', dict(fixture=True))
        save(control / 'job02/launch/accepted.json', dict(kernel_id=123, version=1))
        archived = []
        def recover_started(j, tok):
            archived.append(j['job'])
            return fixtures[1][0]
        def refuse_post(*args, **kwargs):
            raise AssertionError('失敗後に新規POSTしました')
        with patch.object(controller, 'HERE', control), \
             patch.object(controller, 'directory', lambda j: control / j['name']), \
             patch.object(controller, 'token', lambda: 'fixture-placeholder'), \
             patch.object(remote, 'token', lambda: 'fixture-placeholder'), \
             patch.object(controller, 'require_saved', lambda: None), patch.object(controller, 'push', refuse_post), \
             patch.object(controller, 'current', lambda *unused: (dict(status='complete'), {})), \
             patch.object(controller, 'archive', recover_started), \
             patch.object(controller, 'verify_job', lambda unused: reports[1]):
            controlled = controller.step()
        assert archived == [2] and controlled['failed_jobs'] == [1] and controlled['completed_jobs'] == [2]
        assert controlled['verified_matches'] == 3 and controlled['started_this_cycle'] == []
        assert controlled['status'] == 'failed_stopped_new_starts'
        assert controlled['submission_zip_offline_verified'] is False
        assert (control / 'job01/failure_report.json').exists() and (control / 'job02/recovery_report.json').exists()
        assert read(control / 'aggregate.json')['performance_samples_added'] == 0
        assert not any(name in sys.modules for name in ('torch', 'ray', 'ASRCAISim1'))
    result = dict(status='local_checks_passed', campaign_id=campaign['campaign_id'],
        groups=['4 fixed cards / 2 Notebook AST and SHA', 'frozen environment and unchanged L50 variant hashes',
            'pilot-before-three and failure-stop gates', '1+3 copied raw fixtures with SHA resealing',
            'raw errors / NaN / empty actions / 3-second / RSS / CPU limits refuse',
            'actual-policy class / package / SHA and 4-function probe refuse',
            'L50 own scope restoration / entries / calls / fixed AST refuse',
            'final ZIP / expansion / local-original tamper refuse',
            'full archive and saved private / offline / image / Input metadata refuse',
            'duplicate / unindexed / empty error archives refuse',
            'complete-four ZIP/probe aggregation and tamper refusal',
            'lost POST acceptance keeps lock and GET-only empty archive',
            'unknown acceptance stops new starts and drains started job',
            'real nested package capture AST with shared two-color policy dict',
            'actual Notebook reconstruction produces identical final ZIP bytes without model embedding',
            'all actual child helper references exist and old missing probe name refuses',
            'actual probe executes and saves with native stubs while runtime/psutil imports are blocked'],
        fixture_matches_checked=4, real_matches_executed=0, performance_matches_added=0,
        native_torch_ray_imports=0, external_requests=0, submitted=False,
        implementation_sha256={p.name: sha(p) for p in HERE.glob('*.py')}, campaign_sha256=sha(HERE / 'campaign.json'))
    save(HERE / 'verification.json', result)
    print('軽量17群合格。4戦fixtureと実Probe stub/ZIP再現/参照検査のみ、実対戦・native・外部通信なし。')
    return result


if __name__ == '__main__':
    verify()
