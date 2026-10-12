"""初回8診断の制限・途中失敗・計測中立性をstdlibで照合する。"""
import json
import math
from pathlib import Path
import sys
from static_mask import EXPECTED_AST_SHA256


def check(run):
    run = Path(run)
    campaign = json.loads((run / 'campaign.json').read_text())
    job = json.loads((run / 'job.json').read_text())
    summary = json.loads((run / 'summary.json').read_text())
    assert len(summary['completed_actions']) == len(job['schedule']) == 8
    profiles, pairs, failures = [], [], []
    for saved, card in zip(summary['completed_actions'], job['schedule']):
        path = run / saved['directory']
        assert path.parent == run / 'actions'
        profile = json.loads((path / 'profile.json').read_text())
        assert json.loads((path / 'card.json').read_text()) == saved['card'] == profile['card'] == card
        assert profile['status'] == saved['status']
        assert profile['mode'] == 'capture_only' and profile['kind'] == 'cold'
        assert profile['variant'] == card['variant']
        sources = json.loads((path / 'agent_source.json').read_text())
        expected = dict(campaign['agent_files'])
        if card['variant'] == 'static_mask':
            expected['__init__.py'] = campaign['variants_sha256']['candidate_agent.py']
            expected['static_mask.py'] = campaign['variants_sha256']['static_mask.py']
        assert sources == expected
        assert profile['python_version'] == [3, 10, 12]
        assert profile['python_executable'] == '/tmp/defence_submission_venv310/bin/python'
        assert profile['distribution_version'] == '1.1.0'
        assert profile['rng_seed_sources'] == campaign['rng_seed_sources']
        assert profile['target_attempted'] and not profile['model_warmup']
        assert profile['includes_first_model_load'] and profile['performance_samples_added'] == 0
        assert profile['native_steps_after_target_action'] == 0 and len(profile['cpu_affinity']) == 4
        assert 0 < profile['peak_rss_bytes'] < 7.5 * 1024**3
        assert (path / 'profile.pkl').is_file()
        times = profile['team_action_seconds']
        own_times = times[card['color']]
        assert len(own_times) == 1 and math.isfinite(own_times[0]) and own_times[0] >= 0
        if profile['status'] == 'first_action_complete':
            assert profile['target_completed'] and not profile['target_exception'] and not profile['exception']
            assert own_times[0] < 3.0
            assert profile['model_count'] == 1 and profile['state_tensors'] == 315
            assert profile['finite_model_state'] and profile['forward_calls'] > 0
            assert set(profile['hashes']) == {'input', 'nn', 'hidden', 'model', 'action', 'rng_before', 'rng_after'}
            assert all(isinstance(v, str) and len(v) == 64 and set(v) <= set('0123456789abcdef')
                       for v in profile['hashes'].values())
        else:
            assert profile['status'] in ('first_action_timeout', 'first_action_failed')
            assert not profile['target_completed'] and profile['exception']
            if profile['status'] == 'first_action_timeout':
                assert profile['target_exception'] == 'TimeoutError'
                assert own_times[0] >= 3.0
            failures.append(dict(card=card, status=profile['status']))
        assert not profile['spans']
        if card['variant'] == 'original':
            assert not profile['mask_scope']
        else:
            if profile['status'] == 'first_action_complete':
                assert len(profile['mask_scope']) == 1
            for scope in profile['mask_scope']:
                assert scope['source_sha256'] == EXPECTED_AST_SHA256
                assert scope['entries'] == scope['exits'] and scope['restored']
                if profile['status'] == 'first_action_complete':
                    assert scope['static_calls'] > 0 and scope['fallback_calls'] == 0
        profiles.append(profile)
    for control, timed in zip(profiles[::2], profiles[1::2]):
        assert control['card'] | {'variant': 'static_mask'} == timed['card']
        complete = all(p['status'] == 'first_action_complete' for p in (control, timed))
        hashes_match = control['hashes'] == timed['hashes'] if complete else None
        faster = timed['team_action_seconds'][timed['card']['color']][0] < control['team_action_seconds'][control['card']['color']][0] if complete else None
        avoided = not timed['sympy_loaded'] and not timed['symbolic_shapes_loaded'] if complete else None
        pairs.append(dict(condition=control['card']['condition'], color=control['card']['color'],
                          both_complete=complete, hashes_match=hashes_match, candidate_faster=faster,
                          candidate_avoids_symbolic_import=avoided))
    gate = all(pair['both_complete'] and pair['hashes_match'] and pair['candidate_faster']
               and pair['candidate_avoids_symbolic_import'] for pair in pairs)
    return dict(status='static_mask_cold_gate_passed' if gate else 'diagnostic_gate_not_passed',
                attempted_actions=8, completed_actions=sum(p['status'] == 'first_action_complete' for p in profiles),
                failed_actions=len(failures), failures=failures, pairs=pairs,
                performance_samples_added=0, completed_matches=0,
                candidate_selected=False, auto_adopt=False)


if __name__ == '__main__':
    assert sys.version_info[:2] == (3, 10)
    report = check(Path(sys.argv[1]))
    (Path(sys.argv[1]) / 'profiles_check.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(report['status'], report['completed_actions'], '/8 完了、失敗', report['failed_actions'])
