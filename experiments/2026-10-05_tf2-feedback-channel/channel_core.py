"""The only candidate operation: baseline-gated NN feedback after TF2 fallback."""
import copy


def selected_history(row):
    if not row['changed']: return dict(changed=False, time=row['time'], baseline_shot=None)
    selected = next(c for c in row['candidates'] if c['selected'])
    assert row['decision']['trigger'] and selected['gates']['range_ok'] is False
    assert selected['gates']['launchable'] and selected['gates']['simultaneous_ok']
    assert row['decision']['chosen_target'] == row['effective_deploy_action'][0]['target']
    assert row['raw_nn_action'][0]['target'] != row['effective_deploy_action'][0]['target']
    return dict(changed=True, time=row['time'], baseline_shot=[1,0,0,0,0,0],
                raw_target=row['raw_nn_action'][0]['target'], effective_target=row['effective_deploy_action'][0]['target'])


def feedback(parent_features, history, enabled):
    assert len(parent_features) == 30
    answer = copy.deepcopy(parent_features)
    changed = bool(enabled and history and history['changed'])
    if changed:
        expected = [int(i == history['effective_target']) for i in range(6)]
        assert list(parent_features[3:9]) == expected, 'actual accepted-shot feedback differs from TF2 deploy'
        assert history['baseline_shot'] == [1,0,0,0,0,0]
        answer[3:9] = history['baseline_shot']
    assert list(answer[:3]) == list(parent_features[:3]) and list(answer[9:]) == list(parent_features[9:])
    return answer, changed
