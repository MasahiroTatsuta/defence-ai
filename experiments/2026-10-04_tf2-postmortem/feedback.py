"""Locate NN feedback divergence on recorded trajectories, without NN inference."""
import json
import sys
import analyze as a


def main():
    matches, _ = a.load()
    paths = {(r['seed'], r['color'], r['opponent'], r['variant']): (r, p) for r, p in matches}
    analysis = a.read(a.HERE / 'analysis.json')
    a.pin(a.HERE / 'analysis.json')
    # Pin the exact evaluated source/config to recovered output inventories.
    source_hashes = {}
    for number in range(7, 27):
        job = a.SOURCE / f'job{number:02d}'
        report = a.read(job / 'recovery_report.json')
        inv = a.read(job / 'recovered/inventory.json')
        for name in ('agent_config.json', 'R8ContestPyAgentSample01.py', '__init__.py', 'model_config.json'):
            relative = report['run_id'] + '/payload/eval/SubmissionAgent/' + name
            path = job / 'recovered/files' / relative
            digest = a.pin(path, inv[relative]['sha256'])
            assert name not in source_hashes or source_hashes[name] == digest
            source_hashes[name] = digest
            if name == 'agent_config.json':
                config = a.read(path)
                assert config['use_parent_last_action'] is True and config['maxEnemyNum'] == 5
    result = []
    for pair in analysis['pairs']:
        key = (pair['seed'], pair['color'], pair['opponent'])
        streams = []
        for variant in ('A', 'TF2'):
            row, path = paths[(*key, variant)]
            a.pin(path / 'decisions.jsonl.gz', row['files_sha256']['decisions.jsonl.gz'])
            streams.append(a.rows(path / 'decisions.jsonl.gz'))
        first = pair['first_change_s']
        changed_assets = {e['asset'] for e in analysis['events'] if e['pair_id'] == pair['pair_id'] and e['time_s'] == first}
        out = dict(pair_id=pair['pair_id'], seed=pair['seed'], color=pair['color'], opponent=pair['opponent'],
                   score_delta=pair['score_delta'], first_change_s=first,
                   prefix_nn_rows_equal=0, common_frames=0, last_common_s=None,
                   first_team_steering_divergence_s=None, first_changed_actor_steering_divergence_s=None,
                   first_team_target_divergence_s=None, first_changed_actor_shot_feedback_divergence_s=None,
                   changed_actor_observed_at_next_frame=False, changed_actor_shot_feedback_diff_at_next_frame=None)
        for ar, br in zip(*streams):
            assert ar['time'] == br['time']
            t = ar['time']
            out['common_frames'] += 1
            out['last_common_s'] = t
            if first is None or t <= first:
                assert set(ar['agents']) == set(br['agents'])
            for agent in ar['agents'].keys() & br['agents'].keys():
                da, db = ar['agents'][agent], br['agents'][agent]
                aa, ba = da['original_action'][0], db['original_action'][0]
                if first is None or t <= first:
                    assert aa == ba
                    assert da['observation']['parent_features'] == db['observation']['parent_features']
                    out['prefix_nn_rows_equal'] += 1
                    continue
                parent = db['observation']['parent']
                if parent in changed_assets and t == first + 3:
                    out['changed_actor_observed_at_next_frame'] = True
                    if out['changed_actor_shot_feedback_diff_at_next_frame'] is None:
                        out['changed_actor_shot_feedback_diff_at_next_frame'] = False
                steering = any(aa[k] != ba[k] for k in ('turn', 'pitch'))
                if steering and out['first_team_steering_divergence_s'] is None:
                    out['first_team_steering_divergence_s'] = t
                if steering and parent in changed_assets and out['first_changed_actor_steering_divergence_s'] is None:
                    out['first_changed_actor_steering_divergence_s'] = t
                if aa['target'] != ba['target'] and out['first_team_target_divergence_s'] is None:
                    out['first_team_target_divergence_s'] = t
                # First three values encode motion commands; next six encode shot/no-shot.
                shot_diff = da['observation']['parent_features'][0][3:9] != db['observation']['parent_features'][0][3:9]
                if shot_diff and parent in changed_assets:
                    if out['first_changed_actor_shot_feedback_divergence_s'] is None:
                        out['first_changed_actor_shot_feedback_divergence_s'] = t
                    if t == first + 3:
                        out['changed_actor_shot_feedback_diff_at_next_frame'] = True
        result.append(out)
        if len(result) % 8 == 0:
            print('NNログ比較:', len(result), '/80', flush=True)
    changed = [r for r in result if r['first_change_s'] is not None]
    counts = dict(changed_pairs=len(changed), changed_actor_observed_next_frame=sum(r['changed_actor_observed_at_next_frame'] for r in changed),
        next_frame_shot_feedback_diff=sum(r['changed_actor_shot_feedback_diff_at_next_frame'] is True for r in changed),
        team_steering_diverged=sum(r['first_team_steering_divergence_s'] is not None for r in changed),
        team_steering_diverged_at_next_frame=sum(r['first_team_steering_divergence_s'] == r['first_change_s'] + 3 for r in changed),
        first_actor_steering_diverged=sum(r['first_changed_actor_steering_divergence_s'] is not None for r in changed))
    a.csv_save('feedback_pairs.csv', result)
    a.save('feedback.json', dict(status='recorded_trajectory_divergence_only', pair_count=80, new_matches=0,
        performance_samples_added=0, exact_evaluated_source_sha256=source_hashes, counts=counts, pairs=result,
        limitations=['Changing a shot alters last-action feedback, lastShotTimes, missiles and subsequent physics.',
            'Divergence timing does not identify which input caused a different NN action.',
            'Comparison ends at the last common recorded frame; no missing future is inferred.',
            'No NN is executed; no counterfactual score or new performance evidence is produced.']))
    a.save('feedback_source_verification.json', dict(status='all_consumed_sources_sha_verified', files=a.SOURCES,
        implementation_sha256=a.sha(a.HERE / 'feedback.py'), local_ray_torch_simulator_started=False))
    assert not any(n == 'torch' or n == 'ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    print(json.dumps(counts, indent=2), flush=True)


if __name__ == '__main__':
    main()
