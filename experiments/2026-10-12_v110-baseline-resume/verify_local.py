"""Notebook・統計・回収の異常系を軽量検査。対戦やnativeの代用とはしない。"""
import ast
import copy
import importlib.util
import shutil
import sys
import tempfile
from unittest.mock import patch
from common import *
from aggregate import aggregate, statistics
import remote
import controller
from verify_job import verify_run, verify_inventory


def rejects(function):
    try:
        function()
    except (AssertionError, ValueError, RuntimeError, FileNotFoundError):
        return
    raise AssertionError('異常データを受理しました')


def fake_reports(campaign, direct=.65, benchmark=.7, h4=.6):
    result = []
    scores = dict(L50_H4=direct, L50_BenchMark=benchmark, H4_BenchMark=h4)
    for job in campaign['jobs']:
        matches = [dict(card=card, status='passed', own_score=scores[card['condition']],
            outcome=dict(win=1, loss=0, draw=0), error=False,
            max_action_seconds=dict(Red=.1, Blue=.2), peak_rss_bytes=1024**3) for card in job['schedule']]
        result.append(dict(job=job['job'], status='job_complete_raw_verified', campaign_id=campaign['campaign_id'], matches=matches,
                           reused_original_formal_matches=bool(job.get('reused_from'))))
    return result


def seal(run, state):
    output = {str(p.relative_to(run)): sha(p) for p in run.rglob('*') if p.is_file()
              and p.name not in ('summary.json', 'output_sha256.json')}
    save(run / 'output_sha256.json', output)
    state['output_sha256_manifest'] = sha(run / 'output_sha256.json')
    save(run / 'summary.json', state)


def verify():
    assert sys.version_info[:2] == (3, 10)
    campaign = plan()
    manifest = read(HERE / 'build_manifest.json')
    assert len(campaign['jobs']) == 10 and len(campaign['seeds']) == 50
    cards = [card for job in campaign['jobs'] for card in job['schedule']]
    assert len(cards) == len({(c['condition'], c['color'], c['seed']) for c in cards}) == 300
    original = read(ROOT/'experiments/2026-10-12_v110-baseline/campaign.json')
    assert campaign['seeds'] == original['seeds']
    assert all(j['schedule'] == o['schedule'] for j,o in zip(campaign['jobs'],original['jobs']))
    assert all(campaign[k] == original[k] for k in ('primary','secondary','docker_image','runtime_sha256',
        'kernel_input','dataset_input','bundle_environment','agent_files','zip_sha256'))
    assert not set(campaign['seeds']) & {26101201, 26101202, 26101203, 26101204}
    for job in campaign['jobs']:
        assert sha(ROOT / job['notebook']) == manifest['notebooks_sha256'][job['notebook']]
        notebook = read(ROOT / job['notebook'])
        assert len(code_hashes(notebook)) == 4
        for cell in notebook['cells']:
            ast.parse(cell['source'])
        assert "--time-out', '3.0'" in notebook['cells'][2]['source']
        assert "--memory-limit', '7.5'" in notebook['cells'][2]['source']
        assert "[PY, str(HELPERS/'check_result.py')" in notebook['cells'][2]['source']
    source = (HERE / 'validate_seeded.py').read_text()
    assert all(text in source for text in ('random.seed(seed)', 'np.random.seed(seed)', 'torch.manual_seed(seed)'))
    assert 'getUserPolicy(' not in source and 'torch.load(' not in source
    assert [j['job'] for j in ready_jobs(campaign, set(range(1,7)), [], set(range(1,7)), False)] == [7]
    assert [j['job'] for j in ready_jobs(campaign, set(range(1,8)), [], set(range(1,8)), False)] == [8,9]
    assert [j['job'] for j in ready_jobs(campaign, set(range(1,8)), [campaign['jobs'][7]], set(range(1,9)), False)] == [9]
    assert not ready_jobs(campaign, set(range(1,8)), [], set(range(1,8)), True)
    assert all(j.get('reused_from') for j in campaign['jobs'][:6])
    assert all(not j.get('reused_from') for j in campaign['jobs'][6:])
    assert [j['slug'] for j in campaign['jobs'][6:]] == ['defence-ai240','defence-ai241','defence-ai242','defence-ai243']
    proof=read(HERE/'reuse_proof.json')
    assert proof['verified_matches']==180 and len(proof['jobs'])==6
    assert campaign['variants_sha256']=={n:sha(HERE/n) for n in ('candidate_agent.py','static_mask.py')}
    stats = statistics(['.2', '.4', '.6'])
    assert stats['mean'] == '0.4' and abs(float(stats['se']) - (0.04 / 3)**.5) < 1e-15
    reports = fake_reports(campaign)
    assert aggregate(reports[:1], campaign)['decision'] == 'not_evaluable'
    all_result = aggregate(reports, campaign)
    assert all_result['verified_matches'] == 300 and all_result['decision'] == 'independent_confirmation_candidate'
    assert not all_result['auto_adopt'] and not all_result['candidate_selected']
    assert all_result['conditions']['L50_H4']['n_seeds'] == 50
    assert all_result['reused_verified_matches']==180 and all_result['new_verified_matches']==120
    assert all_result['historical_known_match_failures']==1 and all_result['excluded_partial_completed_matches']==15
    assert aggregate(fake_reports(campaign, benchmark=.2), campaign)['decision'] == 'no_confirmed_superiority'
    assert aggregate(fake_reports(campaign, direct=.49), campaign)['decision'] == 'no_confirmed_superiority'
    rejects(lambda: aggregate(reports + reports[:1], campaign))
    bad = copy.deepcopy(reports); bad[0]['matches'][0]['error'] = True
    rejects(lambda: aggregate(bad, campaign))
    bad = copy.deepcopy(reports); bad[0]['matches'][0]['own_score'] = 'NaN'
    rejects(lambda: aggregate(bad, campaign))
    metadata = dict(language='python', kernelType='notebook', isPrivate=True, enableGpu=False, enableTpu=False,
        enableInternet=False, kernelDataSources=[campaign['kernel_input']], datasetDataSources=[campaign['dataset_input']],
        competitionDataSources=[], modelDataSources=[], currentVersionNumber=1, dockerImage=campaign['docker_image'])
    remote.settings(metadata, campaign['jobs'][0])
    for key, value in [('isPrivate', False), ('enableGpu', True), ('enableInternet', True), ('currentVersionNumber', 2),
                       ('kernelDataSources', ['masahirotatsuta/defence-ai4']), ('dockerImage', 'latest')]:
        rejects(lambda key=key, value=value: remote.settings(dict(metadata, **{key: value}), campaign['jobs'][0]))
    with tempfile.TemporaryDirectory(prefix='v110_baseline_checks_') as temporary:
        tmp = Path(temporary)
        job = campaign['jobs'][6]
        nb = tmp / job['notebook']; save(nb, read(ROOT / job['notebook']))
        save(tmp / 'build_manifest.json', dict(notebooks_sha256={job['notebook']: sha(nb)}))
        calls = []
        def lost_acceptance(request, **kwargs):
            calls.append(request)
            raise TimeoutError('fixture: response lost')
        with patch.object(remote, 'HERE', tmp), patch.object(remote, 'ROOT', tmp), \
             patch.object(remote, 'directory', lambda j: tmp / 'transport'), \
             patch.object(remote, 'require_saved', lambda: None), patch.object(remote, 'preflight', lambda j, t: None), \
             patch.object(remote.urllib.request, 'urlopen', lost_acceptance):
            try:
                remote.push(job, 'placeholder')
            except TimeoutError:
                pass
            rejects(lambda: remote.push(job, 'placeholder'))
        assert len(calls) == 1 and (tmp / 'transport/launch/post_once.lock').exists()
        with patch.object(remote, 'directory', lambda j: tmp / 'empty'), \
             patch.object(remote, 'current', lambda j, t: (dict(status='error'), dict(metadata=dict(metadata, lastRunTime='first'), blob=dict(source='{}')))), \
             patch.object(remote, 'fetch_files', lambda *args: ([], '[]')):
            assert remote.archive(job, 'placeholder') is None
            inventory = verify_inventory(tmp / 'empty/recovered')
            assert len(inventory) == 6
        archive_metadata = tmp / 'empty/recovered/metadata.json'
        old_digest = sha(archive_metadata)
        remote.immutable_text(archive_metadata, json.dumps(dict(metadata, lastRunTime='second')), metadata=True)
        assert sha(archive_metadata) == old_digest
        # 実回収原票をコピーし、30戦fixtureと異常系を作る。実対戦結果へは追加しない。
        run = tmp / 'raw'
        run.mkdir()
        for name in campaign['bundle_files']:
            if name.startswith('payload/'):
                dest = run / name; dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(FROZEN / name, dest)
        source_agent = FROZEN.parent / 'payload/eval/SubmissionAgent'
        shutil.copytree(source_agent, run / 'payload/eval/SubmissionAgent')
        shutil.copytree(run/'payload/eval',run/'work/eval')
        shutil.copy2(HERE/'candidate_agent.py',run/'work/eval/SubmissionAgent/__init__.py')
        shutil.copy2(HERE/'static_mask.py',run/'work/eval/SubmissionAgent/static_mask.py')
        (run / 'helpers').mkdir()
        for name in campaign['helpers_sha256']:
            shutil.copy2(HERE/name if name in ('validate_seeded.py','candidate_agent.py','static_mask.py') else FROZEN/'helpers'/name, run / 'helpers' / name)
        shutil.copy2(FROZEN / 'bundle_manifest.json', run / 'input_bundle_manifest.json')
        save(run / 'campaign.json', campaign); save(run / 'job.json', job)
        save(run / 'distribution_manifest.json', campaign['distribution']); save(run / 'environment.json', campaign['bundle_environment'])
        module = importlib.util.spec_from_file_location('fixture_checker', MIGRATION / 'check_result.py')
        checker = importlib.util.module_from_spec(module); module.loader.exec_module(checker)
        base = FROZEN.parent / 'matches/00_BenchMark_BenchMark_Red'
        state = dict(status='job_complete_pending_recovery', campaign_id=campaign['campaign_id'], job=job['job'],
            error_matches=0, active_match=None, auto_adopt=False, candidate_selected=False, old_environment_matches_added=0,
            runtime_sha256=campaign['runtime_sha256'], environment=campaign['bundle_environment'], completed_matches=[])
        for index, card in enumerate(job['schedule']):
            path = run / 'matches' / f'{index:02d}'; (path / '0').mkdir(parents=True)
            raw = read(base / '0/validation_results.json'); metrics = read(base / 'metrics.json')
            raw.update(own=card['color'], win=int(card['color'] == 'Blue'), loss=int(card['color'] == 'Red'))
            detail, = raw['details'].values(); detail['config']['seed'] = card['seed']
            metrics.update(seed=card['seed'], rng_seed_sources=campaign['rng_seed_sources'],
                static_mask_scope={'policy':dict(restored=True,entries=4,exits=4,static_calls=8,fallback_calls=0,
                    source_sha256=__import__('static_mask').EXPECTED_AST_SHA256)} if card['agent']=='SubmissionAgent' else {})
            save(path / '0/validation_results.json', raw); save(path / 'metrics.json', metrics); save(path / 'card.json', card)
            shutil.copy2(base / 'match.log', path / 'match.log')
            checked = checker.check_result(path, card)
            checked.update(verification_python=[3, 10, 12], verification_executable=VENV)
            save(path / 'check.json', checked)
            state['completed_matches'].append(dict(checked, directory=str(path.relative_to(run))))
        seal(run, state)
        assert len(verify_run(run, job, campaign)) == 30
        # 一方が失敗しても、他方の完了原本を回収してから監視を終了する。
        lane = tmp / 'controller'
        for j in campaign['jobs'][:7]:
            save(lane/j['name']/'recovery_report.json',reports[j['job']-1])
        for j in campaign['jobs'][7:9]:
            save(lane / j['name'] / 'launch/accepted.json', dict(kernel_id=j['job'], version=1))
        phase = {8: 'error', 9: 'running'}
        posts = []
        with patch.object(controller, 'HERE', lane), patch.object(controller, 'plan', lambda: campaign), \
             patch.object(controller, 'directory', lambda j: lane / j['name']), patch.object(controller, 'token', lambda: 'placeholder'), \
             patch.object(controller, 'safe_error', lambda exc: str(exc)), \
             patch.object(controller, 'current', lambda j, t: (dict(status=phase[j['job']]), {})), \
             patch.object(controller, 'archive', lambda j, t: None if phase[j['job']] == 'error' else tmp), \
             patch.object(controller, 'verify_job', lambda j: reports[j['job'] - 1]), \
             patch.object(controller, 'push', lambda j, t: posts.append(j['job'])):
            result = controller.step()
            assert result['status'] == 'failed_waiting_for_active_recovery' and result['active_jobs'] == [9]
            phase[9] = 'complete'
            result = controller.step()
            assert result['status'] == 'failed_stopped_new_starts' and not result['active_jobs']
            assert (lane / 'job09/recovery_report.json').exists() and not posts
        first = run / 'matches/00'
        negative_cases = [
            ('metrics.json', lambda d: d.update(peak_rss_bytes=int(7.5 * 1024**3))),
            ('metrics.json', lambda d: d['team_action_seconds']['Red'].__setitem__(0, 3.0)),
            ('metrics.json', lambda d: d.update(rng_seed_sources=['numpy'])),
            ('metrics.json', lambda d: d.update(seed=1)),
            ('metrics.json', lambda d: d.update(static_mask_scope={'unexpected':{}})),
            ('0/validation_results.json', lambda d: next(iter(d['details'].values()))['scores'].update(Red=1.1)),
            ('0/validation_results.json', lambda d: next(iter(d['details'].values())).update(error=True)),
            ('0/validation_results.json', lambda d: next(iter(d['details'].values()))['diagnostics'].update(schema='old')),
            ('0/validation_results.json', lambda d: next(iter(d['details'].values()))['config']['AssetConfigDispatcher']['RedInitialState']['elements'][0]['value']['instanceConfig']['pos'].__setitem__(0, 0)),
        ]
        for relative, mutate in negative_cases:
            path = first / relative; original = path.read_text(); value = read(path)
            mutate(value); save(path, value); seal(run, state)
            rejects(lambda: verify_run(run, job, campaign))
            path.write_text(original); seal(run, state)
        assert len(verify_run(run, job, campaign)) == 30
        l50_index=next(i for i,c in enumerate(job['schedule']) if c['agent']=='SubmissionAgent')
        path=run/'matches'/f'{l50_index:02d}'/'metrics.json'; original=path.read_text()
        for field,value in (('restored',False),('exits',3),('static_calls',0),('fallback_calls',1),('source_sha256','wrong')):
            data=read(path);data['static_mask_scope']['policy'][field]=value;save(path,data);seal(run,state)
            rejects(lambda:verify_run(run,job,campaign));path.write_text(original);seal(run,state)
        assert len(verify_run(run,job,campaign))==30
    result = dict(status='local_checks_passed', campaign_id=campaign['campaign_id'],
        groups=['300 cards and 10 Notebook AST/SHA', 'all RNG seeds without warmup', 'pilot/parallel/stop gates',
            'seed-cluster SE and complete-only decisions', 'saved metadata refusal cases',
            'lost POST acceptance and immutable empty error archive', '30 raw fixtures and 8 negative cases',
            'failed lane stops new jobs and drains the other lane',
            '180 provenance and 120 scheduled same-seed cards','unchanged candidate hashes and scoped restoration five negatives'],
        native_torch_ray_imports=0, real_matches_executed=0, external_requests=0,
        implementation_sha256={p.name: sha(p) for p in HERE.glob('*.py')}, campaign_sha256=sha(HERE / 'campaign.json'))
    save(HERE / 'verification.json', result)
    print('軽量10群合格。実対戦・native・外部POSTなし。')


if __name__ == '__main__':
    verify()
