"""初回8診断の制限・途中失敗・計測中立性をstdlibで照合する。"""
import json
import math
from pathlib import Path
import sys


def check(run):
    run = Path(run)
    campaign = json.loads((run / 'campaign.json').read_text())
    job = json.loads((run / 'job.json').read_text())
    summary = json.loads((run / 'summary.json').read_text())
    assert len(summary['completed_matches']) == len(job['schedule']) == 8
    profiles, pairs, failures = [], [], []
    for saved, card in zip(summary['completed_matches'], job['schedule']):
        path = run / saved['directory']
        assert path.parent == run / 'actions'
        profile = json.loads((path / 'profile.json').read_text())
        assert json.loads((path / 'card.json').read_text()) == saved['card'] == profile['card'] == card
        assert profile['status'] == saved['status']
        assert profile['mode'] == card['mode']
        assert profile['forward_detail']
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
            assert all(profile['hashes'].values())
        else:
            assert profile['status'] in ('first_action_timeout', 'first_action_failed')
            assert not profile['target_completed'] and profile['exception']
            if profile['status'] == 'first_action_timeout':
                assert profile['target_exception'] == 'TimeoutError'
                assert own_times[0] >= 3.0
            failures.append(dict(card=card, status=profile['status']))
        if card['mode'] == 'capture_only':
            assert not profile['spans']
            assert profile['cprofile_scope'] is None and not profile['cprofile']
        else:
            assert profile['spans']
            assert profile['cprofile_scope'] == 'first_root_forward_only'
            if profile['target_completed']:
                assert profile['cprofile']
                assert any(span['label'].startswith('module:') for span in profile['spans'])
            for row in profile['cprofile']:
                assert row['total_calls'] >= row['primitive_calls'] >= 0
                assert math.isfinite(row['self_seconds']) and row['self_seconds'] >= 0
                assert math.isfinite(row['cumulative_seconds']) and row['cumulative_seconds'] >= row['self_seconds']
                assert isinstance(row['filename'], str) and isinstance(row['function'], str)
                assert isinstance(row['line'], int) and isinstance(row['callers'], list)
                for caller in row['callers']:
                    assert len(caller['counts']) == 4
                    assert all(math.isfinite(value) and value >= 0 for value in caller['counts'])
            for index, span in enumerate(profile['spans']):
                assert span['id'] == index and (span['parent'] is None or 0 <= span['parent'] < index)
                assert math.isfinite(span['seconds']) and span['seconds'] >= 0
                assert span['status'] in ('complete', 'interrupted')
        profiles.append(profile)
    for control, timed in zip(profiles[::2], profiles[1::2]):
        assert control['card'] | {'mode': 'phase_timing'} == timed['card']
        complete = all(p['status'] == 'first_action_complete' for p in (control, timed))
        hashes_match = control['hashes'] == timed['hashes'] if complete else None
        pairs.append(dict(condition=control['card']['condition'], color=control['card']['color'],
                          both_complete=complete, hashes_match=hashes_match))
    gate = all(pair['both_complete'] and pair['hashes_match'] for pair in pairs)
    return dict(status='all_first_action_pairs_identical' if gate else 'diagnostic_gate_not_passed',
                attempted_actions=8, completed_actions=sum(p['status'] == 'first_action_complete' for p in profiles),
                failed_actions=len(failures), failures=failures, pairs=pairs,
                performance_samples_added=0, completed_matches=0,
                candidate_selected=False, auto_adopt=False)


if __name__ == '__main__':
    assert sys.version_info[:2] == (3, 10)
    report = check(Path(sys.argv[1]))
    (Path(sys.argv[1]) / 'profiles_check.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(report['status'], report['completed_actions'], '/8 完了、失敗', report['failed_actions'])
