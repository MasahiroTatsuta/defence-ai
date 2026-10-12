"""stdlib/スタブだけで単一短縮案と厳密ゲートを検査。torch/nativeを実行しない。"""
import ast
import copy
import importlib.util
import tempfile
from types import SimpleNamespace
from common import *
from check_profiles import check
from static_mask import StaticMaskScope, EXPECTED_AST_SHA256, source_hash
from test_mask import cases, outcome
import sys
sys.path.insert(0, str(MIGRATION))
from check_whole import check_pair


def expect_rejected(function):
    try:
        function()
    except (AssertionError, ValueError):
        return
    raise AssertionError('異常を受理しました')


def verify_boundary():
    class Tensor:
        def __init__(self, shape):
            self.shape = shape
    def check_with(error_type, condition, message):
        if type(condition) is not bool:
            raise TypeError('cond must be a bool')
        if not condition:
            raise error_type(message())
    fake_torch = SimpleNamespace(Tensor=Tensor, _check_with=check_with)
    ns = dict(torch=fake_torch)
    reference = HERE/'mask_reference.py'
    exec(compile(reference.read_text(), str(reference), 'exec'), ns)
    original = ns['_check_key_padding_mask']
    assert source_hash(original) == EXPECTED_AST_SHA256
    functional = SimpleNamespace(_check_key_padding_mask=original)
    assert cases(functional, Tensor, Tensor)['status'] == 'mask_boundary_checks_passed'
    scope = StaticMaskScope(functional, Tensor)
    class TensorSubclass(Tensor):
        pass
    class Symbolic:
        def __eq__(self, value):
            return value == 2
        def __str__(self):
            return 'symbolic'
    for mask, src, batch in ((TensorSubclass((2, 3)), 3, 2),
                             (Tensor((Symbolic(), 3)), 3, 2),
                             (Tensor((2, Symbolic())), 2, 2)):
        expected = outcome(original, mask, src, batch)
        with scope:
            actual = outcome(functional._check_key_padding_mask, mask, src, batch)
        assert actual == expected
    assert scope.fallback_calls == 3 and scope.static_calls == 0 and scope.evidence()['restored']
    def unknown(mask, src, batch):
        return None
    functional._check_key_padding_mask = unknown
    try:
        StaticMaskScope(functional, Tensor)
    except RuntimeError:
        pass
    else:
        raise AssertionError('未知実装を受理')


def verify():
    verify_boundary()
    spec = importlib.util.spec_from_file_location('static_profile_stdlib', HERE/'profile_action.py')
    profiler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profiler)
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
    profiler.observe_policy(policy, profiler.Trace(False), captures)
    model = policy.model_class()
    assert model.load_state_dict('weights', strict=True) == ('weights', True)
    assert model.forward('obs', 'hidden') == dict(policy='obs', hidden='hidden')
    assert model.get_action_dist('params').sample(False) == ('sample', False)
    assert len(captures) == 1
    campaign = plan()
    job, = campaign['jobs']
    assert len(job['schedule']) == 8 and campaign['planned_matches'] == 8
    assert job['slug'] == 'defence-ai239' and campaign['action_seconds'] == 3.0
    notebook = read(ROOT/job['notebook'])
    assert len(notebook['cells']) == 4
    for cell in notebook['cells']:
        ast.parse(cell['source'])
    third = notebook['cells'][2]['source']
    assert "'--time-out', '3.0', '--memory-limit', '7.5'" in third
    assert third.index("check['status'] == 'static_mask_cold_gate_passed'") < third.index("attempt(index, JOB['schedule'][index], 'whole')")
    assert third.index("check_whole.py") < third.index("state['whole_pairs'].append")
    assert sha(HERE/'original_agent.py') == campaign['agent_files']['__init__.py']
    candidate = (HERE/'candidate_agent.py').read_text()
    assert 'with torch.no_grad(), self._static_mask_scope:' in candidate
    assert 'torch.load' not in candidate and 'sympy' not in candidate.lower()
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        save(run/'campaign.json', campaign)
        save(run/'job.json', job)
        rows = []
        for index, card in enumerate(job['schedule']):
            path = run/'actions'/str(index)
            save(path/'card.json', card)
            fast = card['variant'] == 'static_mask'
            scope = dict(source_sha256=EXPECTED_AST_SHA256, entries=4, exits=4, restored=True, static_calls=16, fallback_calls=0)
            profile = dict(status='first_action_complete', card=card, mode='capture_only', kind='cold', variant=card['variant'],
                python_version=[3,10,12], python_executable=VENV, distribution_version='1.1.0',
                rng_seed_sources=campaign['rng_seed_sources'], target_attempted=True, target_completed=True,
                target_exception=None, exception=None, model_warmup=False, includes_first_model_load=True,
                performance_samples_added=0, native_steps_after_target_action=0, cpu_affinity=[0,1,2,3],
                peak_rss_bytes=900000000, team_action_seconds={c: [0.4 if fast else 2.4] for c in ('Red','Blue')},
                model_count=1, state_tensors=315, finite_model_state=True, forward_calls=4,
                hashes={key: 'a'*64 for key in ('input','rng_before','rng_after','nn','hidden','model','action')},
                spans=[], mask_scope=[scope] if fast else [], sympy_loaded=not fast, symbolic_shapes_loaded=not fast,
                first_state_hash='a'*64, final_state_hash='a'*64,
                trajectory=[{key:'a'*64 for key in ('input','nn','hidden','action','rng_before','rng_after')}])
            save(path/'profile.json', profile)
            (path/'profile.pkl').write_bytes(b'fixture-no-unpickle')
            identities = dict(campaign['agent_files'])
            if fast:
                identities.update({'__init__.py': campaign['variants_sha256']['candidate_agent.py'],
                                   'static_mask.py':campaign['variants_sha256']['static_mask.py']})
            save(path/'agent_source.json', identities)
            rows.append(dict(card=card, directory=str(path.relative_to(run)), status=profile['status']))
        save(run/'summary.json', dict(completed_actions=rows, completed_matches=[]))
        assert check(run)['status'] == 'static_mask_cold_gate_passed'
        path = run/'actions/1/profile.json'
        original = read(path)
        for key in original['hashes']:
            bad = copy.deepcopy(original); bad['hashes'][key] = 'b'*64; save(path, bad)
            assert check(run)['status'] == 'diagnostic_gate_not_passed', key
        save(path, original)
        for field, value in (('model_warmup', True), ('python_version',[3,12,0]), ('state_tensors',314),
                             ('finite_model_state',False), ('peak_rss_bytes',8*1024**3)):
            bad = copy.deepcopy(original); bad[field]=value; save(path,bad)
            expect_rejected(lambda: check(run))
        save(path, original)
        for field in ('entries','static_calls','restored','source_sha256'):
            bad = copy.deepcopy(original); bad['mask_scope'][0][field] = 0; save(path,bad)
            expect_rejected(lambda: check(run))
        save(path, original)
        for field, value in (('sympy_loaded',True), ('symbolic_shapes_loaded',True),
                             ('team_action_seconds',{'Red':[2.6],'Blue':[2.6]})):
            bad=copy.deepcopy(original); bad[field]=value; save(path,bad)
            assert check(run)['status'] == 'diagnostic_gate_not_passed'
        bad=copy.deepcopy(original); bad.update(status='first_action_timeout',target_completed=False,
            target_exception='TimeoutError', exception={'type':'FirstActionInterrupted'},
            team_action_seconds={'Red':[.01],'Blue':[3.0004]})
        save(path,bad); rows[1]['status']=bad['status']; save(run/'summary.json',dict(completed_actions=rows,completed_matches=[]))
        assert check(run)['failed_actions']==1 and check(run)['completed_actions']==7
        save(path,original)
        # 完走ゲートのfixture。実測とは数えない。
        detail=dict(scores={'Red':.5,'Blue':.5}, endReason='TIMEUP',diagnostics=dict(
            schema='v1.1.0-hit-events-v1',distribution_version='1.1.0',
            score_basis='hit_events/all_fighters_remaining_missiles',spent_time=900,time_bonus=.1,
            hit_counts={'Red':0,'Blue':0},launched_missiles={'Red':0,'Blue':0},
            hit_rates={'Red':0.,'Blue':0.},winner_hit_rate=0.))
        result=dict(status='success',own='Blue',win=0,loss=0,draw=1,details={'0':detail})
        for index in (0,1):
            dest=run/'actions'/str(index)
            full=read(dest/'profile.json'); full.update(kind='whole',status='whole_game_complete',seed=26101242)
            save(dest/'profile.json',full);save(dest/'metrics.json',full);save(dest/'0/validation_results.json',result)
            (dest/'match.log').write_text('successful fixture')
        a,b=run/'actions/0',run/'actions/1'
        assert check_pair(a,b)['status']=='whole_game_pair_identical'
        full=read(b/'profile.json')
        for field in ('input','nn','hidden','action','rng_before','rng_after'):
            bad=copy.deepcopy(full);bad['trajectory'][0][field]='b'*64;save(b/'profile.json',bad)
            expect_rejected(lambda: check_pair(a,b))
        bad=copy.deepcopy(full);bad['trajectory'].append(bad['trajectory'][0]);save(b/'profile.json',bad)
        expect_rejected(lambda: check_pair(a,b));save(b/'profile.json',full)
        bad=copy.deepcopy(full);bad['final_state_hash']='b'*64;save(b/'profile.json',bad)
        expect_rejected(lambda: check_pair(a,b));save(b/'profile.json',full)
    for path in HERE.glob('*.py'):
        ast.parse(path.read_text())
    assert not any(name in sys.modules for name in ('torch','numpy','ray','ASRCAISim1'))
    verified=dict(status='local_checks_passed',campaign_id=campaign['campaign_id'],
        checked_groups=['28_mask_boundaries','symbolic_and_tensor_subclass_fallback','unknown_source_rejected',
                        'exceptions_nested_restore_competing_patch','unchanged_forward_sampling_stub',
                        'eight_cards_four_cells_whole_gate','strict_seven_hashes','five_invalid_profiles',
                        'scope_evidence_four_mutations','import_speed_gates','timeout_kept_as_failure',
                        'whole_trajectory_six_fields_order_count_and_model'],local_native_execution=False,
        implementation_sha256={p.name:sha(p) for p in HERE.glob('*.py')})
    save(HERE/'verification.json',verified)
    print('stdlib/スタブ12群合格。実CPUの短縮・完全一致・完走は未確認。')


if __name__=='__main__':
    verify()
