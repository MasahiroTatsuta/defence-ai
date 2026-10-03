"""TF1 selection from current actor-visible measurements; no simulator imports."""
import copy

ZERO_UUID = '00000000-0000-0000-0000-000000000000'


def observed_missiles(observation, plain):
    assert observation.contains_p('/weapon/missiles'), 'own missile observation missing'
    result = []
    for missile in observation.at_p('/weapon/missiles'):
        alive = bool(missile.at('isAlive')())
        # Killed assets retain only fullName/isAlive. Do not require deleted fields.
        if not alive or not bool(missile.at('hasLaunched')()):
            continue
        target = plain(missile.at('target'))
        assert isinstance(target, dict) and isinstance(target.get('truth'), str)
        assert target['truth'] and target['truth'] != ZERO_UUID, 'live launched missile target missing'
        name = plain(missile.at('fullName'))
        assert isinstance(name, str) and name, 'own observed missile identity missing'
        result.append(dict(missile=name, alive=True, has_launched=True, target=target))
    assert len({m['missile'] for m in result}) == len(result)
    return result


def choose(measurement, missiles):
    candidates = measurement['candidates']
    selected = next((c for c in candidates if c['selected']), None)
    trigger = (measurement['requested_index'] >= 0 and selected is not None
        and selected['gates']['launchable'] and selected['gates']['simultaneous_ok']
        and not selected['gates']['range_ok'])
    engaged = {m['target']['truth'] for m in missiles}
    eligible = [c for c in candidates if trigger and not c['selected']
        and c['all_pass'] is True and c['target_truth'] not in engaged]
    winner = min(eligible, key=lambda c: (c['r_norm'], c['index'])) if eligible else None
    return dict(trigger=bool(trigger), eligible_targets=[c['action_target'] for c in eligible],
        excluded_engaged_targets=[c['action_target'] for c in candidates
            if trigger and not c['selected'] and c['all_pass'] is True and c['target_truth'] in engaged],
        chosen_target=winner['action_target'] if winner else None)


def apply(action, decision, enabled):
    result = copy.deepcopy(action)
    if enabled and decision['chosen_target'] is not None:
        result[0]['target'] = decision['chosen_target']
    expected = copy.deepcopy(action)
    expected[0]['target'] = result[0]['target']
    assert expected == result, 'TF1 changed a field other than target'
    return result
