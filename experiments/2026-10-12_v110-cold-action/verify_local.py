"""CPU診断helperの例外/中立性/生成物をスタブと原票fixtureで確認。nativeは不使用。"""
import ast
import importlib.util
import tempfile
from common import *
from check_profiles import check


def verify():
    spec = importlib.util.spec_from_file_location('cold_profile_stdlib', HERE / 'profile_action.py')
    profiler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profiler)
    trace = profiler.Trace(True)
    assert trace.call('outer', lambda: trace.call('inner', lambda: 42)) == 42
    assert trace.spans[1]['parent'] == 0 and not trace.stack
    try:
        trace.call('interrupted', lambda: (_ for _ in ()).throw(profiler.FirstActionInterrupted()))
    except profiler.FirstActionInterrupted:
        pass
    assert trace.spans[-1]['status'] == 'interrupted' and not trace.stack
    disabled = profiler.Trace(False)
    assert disabled.call('disabled', lambda: 42) == 42 and not disabled.spans
    class Distribution:
        def sample(self, deterministic):
            return ('sample', deterministic)
    class Model:
        def load_state_dict(self, state, strict):
            return (state, strict)
        def forward(self, obs, hidden):
            return dict(policy=obs, hidden=hidden)
        def get_action_dist(self, params):
            return Distribution()
    class Policy:
        model_class = Model
    policy, captures = Policy(), []
    profiler.observe_policy(policy, profiler.Trace(True), captures)
    model = policy.model_class()
    assert model.load_state_dict('weights', strict=True) == ('weights', True)
    assert model.forward('obs', 'hidden') == dict(policy='obs', hidden='hidden')
    assert model.get_action_dist('params').sample(False) == ('sample', False)
    assert len(captures) == 1
    campaign = plan()
    job, = campaign['jobs']
    assert len(job['schedule']) == 8 and campaign['planned_matches'] == 0
    assert job['slug'] == 'defence-ai237' and campaign['action_seconds'] == 3.0
    notebook = read(ROOT / job['notebook'])
    assert len(notebook['cells']) == 4
    for cell in notebook['cells']:
        ast.parse(cell['source'])
    assert "'--time-out', '3.0', '--memory-limit', '7.5'" in notebook['cells'][2]['source']
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        save(run / 'campaign.json', campaign)
        save(run / 'job.json', job)
        rows = []
        for index, card in enumerate(job['schedule']):
            path = run / 'actions' / str(index)
            save(path / 'card.json', card)
            profile = dict(status='first_action_complete', card=card, mode=card['mode'],
                python_version=[3, 10, 12], python_executable=VENV, distribution_version='1.1.0',
                rng_seed_sources=campaign['rng_seed_sources'], target_attempted=True, target_completed=True,
                target_exception=None, exception=None, model_warmup=False, includes_first_model_load=True,
                performance_samples_added=0, native_steps_after_target_action=0, cpu_affinity=[0, 1, 2, 3],
                peak_rss_bytes=900000000, team_action_seconds={c: [2.0] for c in ('Red', 'Blue')},
                model_count=1, state_tensors=315, finite_model_state=True, forward_calls=1,
                hashes={key: 'a'*64 for key in ('input', 'rng_before', 'rng_after', 'nn', 'hidden', 'model', 'action')},
                spans=[] if card['mode'] == 'capture_only' else [dict(id=0, parent=None, label='forward',
                                                                    status='complete', seconds=0.1)])
            save(path / 'profile.json', profile)
            (path / 'profile.pkl').write_bytes(b'fixture-no-unpickle')
            rows.append(dict(card=card, directory=str(path.relative_to(run)), status=profile['status']))
        save(run / 'summary.json', dict(completed_matches=rows))
        assert check(run)['status'] == 'all_first_action_pairs_identical'
        path = run / 'actions/1/profile.json'
        original = read(path)
        for key in original['hashes']:
            bad = read(path); bad['hashes'][key] = 'b'*64; save(path, bad)
            assert check(run)['status'] == 'diagnostic_gate_not_passed', key
            save(path, original)
        for field, value in (('model_warmup', True), ('python_version', [3, 12, 0]),
                             ('state_tensors', 314), ('finite_model_state', False),
                             ('peak_rss_bytes', 8*1024**3)):
            bad = dict(original, **{field: value}); save(path, bad)
            try:
                check(run)
            except AssertionError:
                pass
            else:
                raise AssertionError('異常を受理: ' + field)
            save(path, original)
        bad = dict(original, status='first_action_timeout', target_completed=False,
                   target_exception='TimeoutError', exception={'type': 'FirstActionInterrupted'})
        bad['team_action_seconds'] = {'Red': [0.001], 'Blue': [3.0004]}
        save(path, bad)
        rows[1]['status'] = bad['status']; save(run / 'summary.json', dict(completed_matches=rows))
        checked = check(run)
        assert checked['status'] == 'diagnostic_gate_not_passed' and checked['failed_actions'] == 1
        assert checked['completed_actions'] == 7 and checked['completed_matches'] == 0
    for path in HERE.glob('*.py'):
        ast.parse(path.read_text())
    verified = dict(status='local_checks_passed', campaign_id=campaign['campaign_id'],
        checked_groups=['nested_spans', 'interrupted_span', 'disabled_timing', 'forward_sampling_stub',
                        'eight_cards_four_cells', 'strict_hashes_seven_fields', 'five_invalid_reports',
                        'timeout_kept_as_failure'], local_native_execution=False,
        implementation_sha256={p.name: sha(p) for p in HERE.glob('*.py')})
    save(HERE / 'verification.json', verified)
    print('stdlib/スタブ8群合格。実CPUの初回行動・計測中立性は未確認。')


if __name__ == '__main__':
    verify()
