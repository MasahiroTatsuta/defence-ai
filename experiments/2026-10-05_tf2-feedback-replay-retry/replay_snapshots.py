"""Kaggle CPU only: one-step inference on private hash-verified snapshots."""
import copy
import json
from pathlib import Path
import sys
from snapshot_core import fingerprint, unpack_checked, restore_rng, rng_state, sha_bytes
from trace_io import native, save
from logits_check import layout, inspect, encode_array, decode_array, hidden_tree, check_hidden_tree


def infer(snapshot, modified, dest, label):
    import numpy as np
    import torch
    import SubmissionAgent
    policy = SubmissionAgent.getUserPolicy()
    observation = copy.deepcopy(snapshot['observation'])
    assert observation['parent'].shape == (1, 30)
    if modified:
        observation['parent'][0, 3:9] = np.array([1, 0, 0, 0, 0, 0], dtype=observation['parent'].dtype)
        restored = copy.deepcopy(observation)
        restored['parent'][0, 3:9] = snapshot['observation']['parent'][0, 3:9]
        assert fingerprint(restored) == snapshot['observation_sha256'], 'modified a non-shot input'
    assert snapshot['model_config'] == policy.model_config and snapshot['is_deterministic'] == policy.isDeterministic
    arguments = (snapshot['reward'], snapshot['done'], snapshot['info'], snapshot['agent'],
                 snapshot['observation_space'], snapshot['action_space'])
    # Initialize/load the frozen model, then discard all initialization RNG/hidden.
    policy.step(copy.deepcopy(snapshot['observation']), *arguments)
    policy.hidden = {snapshot['agent']: copy.deepcopy(snapshot['hidden'])}
    assert fingerprint(policy.hidden[snapshot['agent']]) == snapshot['hidden_sha256']
    outputs = {}
    def record(_module, _inputs, answer):
        from ASRCAISim1.plugins.HandyRLUtility.util import map_r
        outputs.update(map_r(answer, lambda v: v.detach().numpy().squeeze(0)))
    hook = policy.model.register_forward_hook(record)
    restore_rng(snapshot['rng_before'])
    assert fingerprint(rng_state()) == snapshot['rng_before_sha256']
    try:
        action = policy.step(observation, *arguments)
        after = rng_state()
    finally:
        hook.remove()
        if 'policy' in outputs:
            raw = encode_array(outputs['policy'])
            save(dest / (label + '_raw_logits.json'), raw)
            mapping = layout(observation, snapshot['action_space'], snapshot['model_config'], policy.model.entity_embeds)
            saved_hidden = hidden_tree(policy.hidden[snapshot['agent']])
            hidden_values, hidden_fingerprint = check_hidden_tree(saved_hidden)
            save(dest / (label + '_raw_hidden.json'), saved_hidden)
            values, logits_fingerprint = decode_array(raw)
            assert outputs['policy'].shape == (len(mapping['forbidden']),), 'unexpected policy shape'
            diagnostics = inspect(values, mapping, hidden_values)
            save(dest / (label + '_validation.json'), diagnostics)
    logits = outputs['policy']
    assert diagnostics['valid'], 'masked logits or hidden validation failed; see saved diagnostics'
    assert hidden_fingerprint == fingerprint(policy.hidden[snapshot['agent']])
    assert logits_fingerprint == fingerprint(logits), 'lossless encoding fingerprint mismatch'
    result = dict(action=native(action), observation_sha256=fingerprint(observation),
        hidden_after_sha256=fingerprint(policy.hidden[snapshot['agent']]), rng_after_sha256=fingerprint(after),
        policy_logits=raw, hidden_tree=saved_hidden, logits_validation=diagnostics, policy_logits_sha256=fingerprint(logits),
        parent_shot_input=native(observation['parent'][0, 3:9]), modified=modified,
        parent_array=encode_array(observation['parent']),
        mask_inputs=dict(enemy_observation_mask=native(observation['observation_mask']['enemy']),
                        action_mask=native(observation['action_mask'])))
    if not modified:
        assert result['action'] == snapshot['action'], 'original sampled action not reproduced'
        assert result['hidden_after_sha256'] == fingerprint(snapshot['hidden_after']), 'original LSTM transition not reproduced'
        assert result['rng_after_sha256'] == snapshot['rng_after_sha256'], 'original RNG advance not reproduced'
    return result


def main():
    assert sys.version_info[:2] == (3, 10)
    import torch
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    assert not torch.cuda.is_available()
    snapshot_path, digest, dest = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    dest.mkdir(parents=True, exist_ok=True)
    snapshot = unpack_checked(snapshot_path.read_bytes(), digest)
    assert fingerprint(snapshot['observation']) == snapshot['observation_sha256']
    assert fingerprint(snapshot['hidden']) == snapshot['hidden_sha256']
    assert fingerprint(snapshot['rng_before']) == snapshot['rng_before_sha256']
    assert not snapshot['done']
    original = infer(snapshot, False, dest, 'original')
    repeat = infer(snapshot, False, dest, 'repeat')
    assert original == repeat, 'identical-input negative control failed'
    # The unchanged trajectory is an identical-input control, not an intervention.
    intervention = infer(snapshot, True, dest, 'intervention') if snapshot['case']['first_change_s'] is not None else infer(snapshot, False, dest, 'intervention')
    result = dict(status='one_step_replay_verified', snapshot_sha256=digest, case=snapshot['case'],
        asset=snapshot['asset'], agent=snapshot['agent'], time_s=snapshot['time_s'], original=original,
        repeat=repeat, intervention=intervention, original_action_hidden_rng_reproduced=True,
        expected_original=dict(action=snapshot['action'], hidden_after_sha256=fingerprint(snapshot['hidden_after']),
            rng_after_sha256=snapshot['rng_after_sha256'], observation_sha256=snapshot['observation_sha256']),
        expected_intervention_observation_sha256=intervention['observation_sha256'],
        intervention_scope='only_parent_0_shot_slots_3_to_8' if intervention['modified'] else 'identical_input',
        identical_input_negative_control=True, non_shot_inputs_unchanged=True, performance_samples_added=0,
        sampled_action_changed=original['action'] != intervention['action'],
        policy_logits_changed=original['policy_logits_sha256'] != intervention['policy_logits_sha256'],
        hidden_changed=original['hidden_after_sha256'] != intervention['hidden_after_sha256'])
    save(dest / 'replay_result.json', result)
    print(json.dumps({k: result[k] for k in ('status', 'asset', 'time_s', 'sampled_action_changed', 'policy_logits_changed')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
