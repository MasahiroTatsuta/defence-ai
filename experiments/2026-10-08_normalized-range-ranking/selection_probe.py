"""NR1 pure saved-gate probe. No Agent installation or NN execution.

Require the original NN shot to pass every original gate. Rank the same all-pass
set by raw cached RNorm, preserving the original target on an exact minimum tie.
Friendly/enemy roles, escort geometry and missile truth are never consulted.
"""
import math


def choose(measurement, observation=None):
    candidates = measurement['candidates']
    selected = [c for c in candidates if c['selected']]
    if len(selected) > 1:
        raise ValueError('ambiguous original target')
    original = selected[0] if selected else None
    trigger = (measurement['requested_index'] >= 0 and original is not None
               and original['all_pass'] is True)
    result = dict(trigger=trigger, eligible_targets=[], chosen_target=None,
                  changed=False, ranges=[], reason='original_not_fireable')
    if not trigger:
        return result
    if original['index'] != measurement['requested_index']:
        raise ValueError('original target/index mismatch')
    indices, targets = set(), set()
    for candidate in candidates:
        index, target = candidate['index'], candidate['action_target']
        if (type(index) is not int or index < 0 or type(target) is not int
                or target != index + 1 or index in indices or target in targets):
            raise ValueError('invalid or duplicate track/action index')
        indices.add(index)
        targets.add(target)
        if candidate['all_pass'] is not True:
            continue
        value = candidate['r_norm']
        if type(value) not in (float, int) or not math.isfinite(value):
            raise ValueError('missing/nonfinite raw normalized range')
        if candidate['range_source'] != 'existing_makeObs_calcRNorm_raw_double':
            raise ValueError('range must be cached original raw calcRNorm')
        result['ranges'].append(dict(index=index, action_target=target,
                                     r_norm=value, selected=candidate['selected']))
    winner = min(result['ranges'], key=lambda c: (c['r_norm'], not c['selected'], c['index']))
    changed = winner['action_target'] != original['action_target']
    if changed and not winner['r_norm'] < original['r_norm']:
        raise ValueError('replacement must strictly reduce normalized range')
    result.update(eligible_targets=[c['action_target'] for c in result['ranges']],
                  chosen_target=winner['action_target'], changed=changed,
                  reason='smaller_raw_RNorm' if changed else 'original_minimum_preserved')
    return result
