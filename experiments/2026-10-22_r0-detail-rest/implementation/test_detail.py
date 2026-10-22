"""stdlib/stubの回帰。実ZIPの射撃ASTを使い、元と計測付きの呼出し/状態を比較。"""
import ast
import copy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zipfile
from datetime import datetime, timezone, timedelta
from contract import HERE, read, save, verify_build, validate_card, validate_allocation, sha
from prepare import ROOT, generated_worker

sys.path.insert(0, str(HERE / 'build/runtime'))
from evidence import encoded
from native_hooks import deploy_tree
from mission_hooks import MissionHooks
import mission_hooks
from nn_tree import digest
from verify_neutrality import check_decision, verify_pair, match_shot_commands, pilot_delays


class Memory:
    def __init__(self): self.rows = []
    def write(self, row): self.rows.append(copy.deepcopy(row))


class Track:
    def __init__(self, identity='00000000-0000-0000-0000-000000000000'): self.truth = identity
    def to_json(self): return dict(truth=self.truth)


def firing_function(instrumented, hook, api):
    with zipfile.ZipFile(ROOT / 'submissions/learnerr0_e30_20261022_candidate.zip') as z:
        source = z.read('R8ContestPyAgentSample01.py').decode()
    tree = deploy_tree(source, False)[0] if instrumented else ast.parse(source)
    deploy = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'deploy')
    loop = next(n for n in deploy.body if isinstance(n, ast.For) and ast.unparse(n.target) == '(pIdx, parent)')
    start = next(i for i, n in enumerate(loop.body) if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == 'shotTarget')
    end = next(i for i, n in enumerate(loop.body) if isinstance(n, ast.Assign) and "['decision']" in ast.unparse(n.targets[0]))
    prefix = ast.parse('parent=self.parent\nmyObs=self.obs\nmyMotion=None\nmyAction=action[0]\nparentFullName=parent.getFullName()\nactionInfo=self.actionInfos[parentFullName]').body
    deploy.body = prefix + copy.deepcopy(loop.body[start:end + 1])
    module = ast.fix_missing_locations(ast.Module(body=[deploy], type_ignores=[]))
    def rnorm(*args): api.append('range'); return args[0].rnorm
    namespace = dict(_diag=hook, np=NS(inf=float('inf')), calcRNorm=rnorm, Track3D=Track)
    exec(compile(module, '<actual-zip-fire-subtree>', 'exec'), namespace)
    return namespace['deploy']


def fire_case(target=1, launchable=True, flying=0, rnorm=0.2, time=50.0, history=None):
    api = []
    asset, name = 'Red/RedF1', 'Red_0_1:Agent_0:Policy_0'
    def launch(track): api.append('launchable'); return launchable
    parent = NS(getFullName=lambda: asset, getTeam=lambda: 'Red', isAlive=lambda: True,
                isLaunchableAt=launch, rnorm=rnorm)
    missiles = [NS(at=lambda key: lambda: True) for _ in range(flying)]
    obs = NS(contains_p=lambda key: bool(missiles), at_p=lambda key: missiles)
    info = NS(lastShotTimes=dict(history or {}), launchFlag=False, target=Track())
    agent = NS(parent=parent, parents={'0': parent}, obs=obs, getFullName=lambda: name,
        manager=NS(getTime=lambda: time, getEpoch=lambda: 0.0), actionInfos={asset: info},
        maxEnemyNum=5, maxSimulShot=2, use_Rmax_fire=True, shotIntervalTable=[10.0], shotThresholdTable=[0.5],
        lastTrackInfo=[Track('enemy-track')], last_action_obs={asset: [0.0] * 9},
        action_mask=[{'target': [1] * 6}], observables={asset: {}})
    hook = MissionHooks(True, Memory(), Memory())
    hook.views[name] = dict(view=dict(time=0.0, tracks=[dict(id='enemy-track', index=0)], max_enemy=5), observation_sha256='obs')
    action = [dict(target=target)]
    with patch.object(mission_hooks, 'typed', lambda value: digest(value)):
        hook.before_deploy(agent, action, 'L50')
        firing_function(True, hook, api)(agent, action)
        hook.after_deploy(agent, action, 'L50', None)
    row = hook.decisions.rows[-1]
    expected_calls = list(api)
    other_api = []
    agent2 = copy.copy(agent)
    agent2.parent = NS(**parent.__dict__)
    agent2.parent.isLaunchableAt = lambda track: (other_api.append('launchable'), launchable)[1]
    agent2.actionInfos = {asset: NS(lastShotTimes=dict(history or {}), launchFlag=False, target=Track())}
    agent2.last_action_obs = {asset: [0.0] * 9}; agent2.observables = {asset: {}}
    firing_function(False, None, other_api)(agent2, copy.deepcopy(action))
    assert expected_calls == other_api
    assert info.lastShotTimes == agent2.actionInfos[asset].lastShotTimes
    assert info.launchFlag == agent2.actionInfos[asset].launchFlag
    assert info.target.truth == agent2.actionInfos[asset].target.truth
    assert agent.last_action_obs == agent2.last_action_obs
    assert agent.observables == agent2.observables
    assert not hook.pending and action == [dict(target=target)]
    return row


def write_stream(path, values):
    data = b''.join(encoded(r) + b'\n' for r in values)
    with gzip.open(path, 'wb') as f: f.write(data)
    return dict(file=path.name, rows=len(values), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def fixture(root):
    plan = read(HERE / 'plan.json'); paths = []
    decision = fire_case()
    observation = ['dict', [['dummy', ['int', 1]]]]
    tree = ['list', []]
    for card in plan['cards'][:2]:
        p = root / card['card_id']; p.mkdir(); paths.append(p)
        save(p / 'card.json', card)
        policy = dict(kind='policy', policy_kind='L50', time=0.0, agent=decision['agent'], done=False,
            action_is_none=False, cold_model=True, observation_sha256=digest(observation),
            action_sha256=decision['original_action_sha256'], forward=dict(inputs=digest(tree), output=digest(tree),
                valid=True, hidden_elements=512, counts={'active': 37}, rng_before='rng', rng_after='rng'))
        common = [dict(kind='reset_rng', rng='rng'),
            dict(kind='observation', agent=decision['agent'], time=0.0, observation_sha256=digest(observation)),
            dict(kind='policy_reward', agent=decision['agent'], time=0.0, reward_sha256='reward', done=False), policy,
            dict(kind='policy_reward', agent='Blue_0_1', time=0.0, reward_sha256='reward', done=False),
            dict(kind='policy', policy_kind='H4', agent='Blue_0_1', time=0.0, done=False),
            dict(kind='control', time=0.0, agent=decision['agent'], commands={decision['asset']:
                dict(weapon=dict(launch=True, target=dict(truth='enemy-track')))}),
            dict(kind='step_return', time=3.0, action_time=0.0, rewards={'Red': 1.0}, terminated=True, truncated=False)]
        d = copy.deepcopy(decision); d['observation_sha256'] = digest(observation)
        detail = [dict(kind='observation_detail', agent=d['agent'], time=0.0, observation=observation,
                       observation_sha256=digest(observation), view=d['view']),
                  dict(kind='nn_detail', agent=d['agent'], time=0.0, inputs=tree, output=tree, rng_before='rng', rng_after='rng'), d]
        streams = [write_stream(p / 'common.jsonl.gz', common), write_stream(p / 'decisions.jsonl.gz', detail if card['measurement'] == 'detail' else [])]
        config = dict(manager=dict(Assets={team: dict(elements=[]) for team in ('Red', 'Blue')},
            AssetConfigDispatcher={'RedFighters': dict(order='fixed', elements=[dict(model='fixture')])}),
            factory=dict(PhysicalAsset={'fixture': dict(config=dict(pilot=dict(model='pilot')))},
                         Controller={'pilot': dict(class_='unused')}))
        config['manager']['Assets']['Red']['elements'] = [dict(type='group', order='fixed', names=['RedF1'], elements=[dict(alias='RedFighters', index=0)])]
        config['factory']['Controller']['pilot'] = {'class': 'HumanIntervention', 'config': {'delay': 1}}
        save(p / 'initial_config.json', config)
        initial = dict(time=0.0)
        physical = [dict(kind='reset', state=initial), dict(kind='step', index=1, action_time=0.0, state=dict(time=3.0))]
        trace = write_stream(p / 'trace.jsonl.gz', physical)
        trace = dict(completed=True, frames=2, steps=1, uncompressed_bytes=trace['bytes'], trace_sha256=trace['sha256'],
                     initial_state_sha256=hashlib.sha256(encoded(initial)).hexdigest(), config_sha256=hashlib.sha256(encoded(config)).hexdigest())
        save(p / 'trace_manifest.json', trace)
        events = [dict(kind='Shot', team='Red', shooter=d['asset'], missile='m1', time=1.0, target='enemy-track'),
                  dict(kind='Hit', team='Red', missile='m1', time=2.0, target='Blue/BlueE')]
        events_meta = write_stream(p / 'truth_events.jsonl.gz', events)
        links = write_stream(p / 'shot_links.jsonl.gz', [dict(events[0], action_time=0.0)])
        save(p / 'truth_manifest.json', dict(completed=True, events=events_meta, shot_links=links))
        save(p / 'truth_roles.json', {'Red/RedE': 'escort', 'Blue/BlueE': 'escort'})
        save(p / 'track_ids_final.json', {'enemy-track': 'Blue/BlueE', '00000000-0000-0000-0000-000000000000': 'NO_TARGET'})
        metrics = dict(card=card, seed=card['seed'], completed=True, failure=None, live_nr1=False,
            pending_deploy_records=0, performance_samples_added=0, distribution_version='1.1.0',
            python_version=[3, 10, 0], python_executable='/fixture/python', peak_rss_bytes=512*1024**2,
            cpu_affinity=[0, 1, 2, 3], cpu_identity={'model name': ['stub'], 'flags': ['stub']}, worker_session='fixture',
            torch_config='stub', torch_threads=1, torch_interop_threads=1, deterministic_algorithms=False,
            initial_rng='rng', final_rng='rng', projection_sha256={'PoolFocal': plan['selected_members'], 'PoolOpponent': read(HERE / 'binding.json')['packages']['C0']['members']},
            team_action_seconds={'Red': [0.1], 'Blue': [0.1]}, factory_seconds_by_package={'PoolFocal': [0.01], 'H4': [0.01]},
            includes_first_model_load=True, model_warmup=False, streams=streams)
        save(p / 'metrics.json', metrics)
        diagnostic = dict(schema='v1.1.0-hit-events-v1', distribution_version='1.1.0',
            score_basis='hit_events/all_fighters_remaining_missiles', spent_time=3.0, time_bonus=0.1,
            hit_counts={'Red': 1, 'Blue': 0}, launched_missiles={'Red': 1, 'Blue': 0},
            hit_rates={'Red': 1.0, 'Blue': 0.0}, winner_hit_rate=1.0)
        save(p / '0/validation_results.json', dict(status='success', own='Red', win=1, loss=0, draw=0,
            details={'0': dict(finishedTime=2.0 if card['measurement'] == 'baseline' else 4.0, endReason='ELIMINATION',
                numAlives={'Red': 5.0, 'Blue': 4.0}, step_count=1, diagnostics=diagnostic,
                error=False, red_error_message=None, blue_error_message=None, scores={'Red': 1.0, 'Blue': 0.0})}))
        (p / 'match.log').write_text('fixture only; no native execution\n')
    return paths


class Regression(unittest.TestCase):
    def test_delayed_shot_command_join_is_unique_exact_and_not_same_step(self):
        command = dict(time=246.0, asset='Red/RedF3', native_fire_flag=True, native_target_id='target')
        current = dict(command, time=249.0, native_fire_flag=False, native_target_id='none')
        decisions = {(r['time'], r['asset']): r for r in (command, current)}
        shot = dict(team='Red', shooter='Red/RedF3', target='target', time=250.0, action_time=249.0, missile='m1')
        joined, used = match_shot_commands(decisions, [shot], {'Red/RedF3': 4}, 'Red')
        self.assertEqual(joined[0]['command_time'], 246.0)
        self.assertEqual(len(used), 1)
        for bad in [dict(shot, time=249.0), dict(shot, target='other'), dict(shot, action_time=245.0)]:
            with self.assertRaises(ValueError): match_shot_commands(decisions, [bad], {'Red/RedF3': 4}, 'Red')
        with self.assertRaises(ValueError): match_shot_commands(decisions, [shot, shot], {'Red/RedF3': 4}, 'Red')
        with tempfile.TemporaryDirectory() as tmp:
            paths = fixture(Path(tmp)); config = read(paths[0] / 'initial_config.json')
            self.assertEqual(pilot_delays(config, {'Red/RedF1'}), {'Red/RedF1': 1})
            with self.assertRaises(ValueError): pilot_delays(config, {'Red/RedF2'})

    def test_fixed_plan_and_build(self):
        plan = verify_build()
        self.assertEqual(len(plan['cards']), 8)
        self.assertFalse(plan['resource_reservation_live'])
        self.assertFalse(plan['kaggle_execution_connected'])
        for c in plan['cards']: validate_card(c, plan)
        with self.assertRaises(ValueError): validate_card(dict(plan['cards'][0], variant='R1'), plan)

    def test_actual_firing_ast_preserves_state_and_native_call_count(self):
        cases = [dict(target=0), dict(target=3), dict(launchable=False), dict(flying=2),
                 dict(rnorm=0.7), dict(time=5.0), dict(), dict(history={'enemy-track': 45.0}),
                 dict(history={'enemy-track': 40.0}), dict(rnorm=0.5, time=10.0)]
        for case in cases:
            with self.subTest(case=case): check_decision(fire_case(**case))

    def test_short_circuit_is_not_false_and_tampered_history_rejected(self):
        r = fire_case(target=0)
        self.assertNotIn('launchable', r['gates'])
        r['gates']['launchable'] = False
        with self.assertRaises(ValueError): check_decision(r)
        r = fire_case(); r['last_shot_elapsed_after']['enemy-track'] = 10
        with self.assertRaises(ValueError): check_decision(r)

    def test_generated_worker_rejects_source_drift(self):
        with self.assertRaises(ValueError): generated_worker('pass')

    def test_reservation_gate(self):
        plan = read(HERE / 'plan.json')
        with self.assertRaises(ValueError): validate_allocation({}, 'remaining', plan)
        now = datetime(2026, 10, 22, tzinfo=timezone.utc)
        allocation = dict(status='reserved', stage='first_pair', plan_sha256=sha(HERE / 'plan.json'),
            build_manifest_sha256=sha(HERE / 'build_manifest.json'), retained_bytes=plan['baseline_retained_bytes'],
            stage_all_raw_lease_bytes=257*1024**2, other_active_reservations_bytes=769*1024**2,
            retry_reserved_bytes=257*1024**2, deadline_utc=(now+timedelta(hours=4)).isoformat())
        allocation['total_reserved_bytes'] = sum(allocation[k] for k in ['retained_bytes', 'stage_all_raw_lease_bytes', 'other_active_reservations_bytes', 'retry_reserved_bytes'])
        self.assertEqual(validate_allocation(allocation, 'first_pair', plan, now=now), 14400)
        for changes in [dict(other_active_reservations_bytes=0), dict(retry_reserved_bytes=0),
                        dict(total_reserved_bytes=6*1024**3), dict(plan_sha256='other'),
                        dict(deadline_utc=(now+timedelta(minutes=1)).isoformat())]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_allocation(dict(allocation, **changes), 'first_pair', plan, now=now)

    def test_local_native_entry_rejected_before_ml_import(self):
        from contract import native_only
        with self.assertRaises(RuntimeError): native_only()

    def test_full_verifier_fixture_and_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            left, right = fixture(Path(tmp))
            report = verify_pair(left, right)
            self.assertEqual(report['status'], 'passed')
            self.assertEqual(report['diagnostic']['actual_focal_shots'], 1)
            self.assertEqual(report['nn_behavior_tolerance'], 0)
            self.assertFalse(report['original_case_comparison']['original_loss_outcome_repeated'])
            metrics = read(right / 'metrics.json')
            for key, bad in [('final_rng', 'changed'), ('peak_rss_bytes', 8 * 1024**3), ('pending_deploy_records', 1)]:
                modified = dict(metrics, **{key: bad}); save(right / 'metrics.json', modified)
                with self.assertRaises((ValueError, AssertionError)): verify_pair(left, right)
            save(right / 'metrics.json', metrics)
            data = (right / 'decisions.jsonl.gz').read_bytes()
            (right / 'decisions.jsonl.gz').write_bytes(data[:-5])
            with self.assertRaises((ValueError, EOFError)): verify_pair(left, right)

    def test_recovered_first_pair_gate_rechecks_raw_and_saved_build(self):
        from run import recovery_gate, inventory
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp); raw = outer / 'raw'; raw.mkdir(); fixture(raw)
            save(raw / 'state.json', dict(status='complete_pending_api_recovery', stage='first_pair', native_completed_matches=2))
            save(raw / 'inventory.json', inventory(raw))
            audit = outer / 'audit.json'
            saved = dict(status='passed', kaggle_saved_version_metadata_verified=True,
                plan_sha256=sha(HERE / 'plan.json'), build_manifest_sha256=sha(HERE / 'build_manifest.json'),
                kernel_ref='fixture/not-a-real-kernel', version=1, cpu_only=True, internet_enabled=False,
                raw_inventory_sha256=sha(raw / 'inventory.json'))
            save(audit, saved)
            gate = dict(status='api_and_all_files_verified', role='mission_first_pair_recovery',
                run_root=str(raw), saved_version_audit_file=str(audit), saved_version_audit_sha256=sha(audit), **{
                    k: saved[k] for k in ['plan_sha256', 'build_manifest_sha256', 'kernel_ref', 'version', 'raw_inventory_sha256']})
            receipt = outer / 'receipt.json'; save(receipt, gate)
            self.assertEqual(recovery_gate(receipt)['status'], 'passed')
            save(audit, dict(saved, internet_enabled=True))
            with self.assertRaises(ValueError): recovery_gate(receipt)
            save(audit, saved)
            (next(raw.glob('mission_*_baseline')) / 'match.log').write_text('changed')
            with self.assertRaises(ValueError): recovery_gate(receipt)

    def test_shot_context_preserves_original_and_links_only_posthoc(self):
        import truth
        from mission_truth import MissionTruth
        from evidence import Budget, Stream, rows
        def init(owner, dest, budget):
            owner.dest = dest
            owner.events = Stream(dest / 'events.jsonl.gz', budget)
            owner.recorder = NS(ids={}, close=lambda completed: dict(completed=completed))
        # closeはstubへ置き換えず、戻り値Noneの実際の基底処理を通す。
        with tempfile.TemporaryDirectory() as tmp, patch.object(truth.Truth, '__init__', init):
            p = Path(tmp); instance = MissionTruth(p, Budget(p, reserve=0))
            instance.begin_step(3.0)
            shot = dict(kind='Shot', time=4.0, shooter='Blue/F1', missile='m1', target='track', team='Blue')
            instance.events.write(shot)
            instance.events.write(dict(kind='Hit', time=5.0, target='Red/E', missile='m1', team='Blue'))
            with self.assertRaises(ValueError): instance.begin_step(3.0)
            report = instance.close(True)
            self.assertEqual(list(rows(p / 'events.jsonl.gz'))[0], shot)
            self.assertEqual(list(rows(p / 'shot_links.jsonl.gz')), [dict(shot, action_time=3.0)])
            self.assertEqual(report['shot_links']['rows'], 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
