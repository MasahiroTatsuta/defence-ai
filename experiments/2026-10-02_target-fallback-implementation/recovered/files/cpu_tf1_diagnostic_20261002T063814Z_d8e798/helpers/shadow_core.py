"""Pure diagnostic arithmetic. Never write to actions, shot histories or tracks."""
import math
import time

GATES = ('track_available', 'mask_ok', 'launchable', 'simultaneous_ok', 'range_ok', 'interval_ok')


def conjunction(values):
    values = list(values)
    if any(v is False for v in values):
        return False
    if any(v is None for v in values):
        return None
    assert all(v is True for v in values)
    return True


def history_view(history, now):
    # getEpoch() defaults are handled by the caller. Do not insert missing keys.
    return sorted((str(k), float(now - v)) for k, v in history.items())


def measure(agent, action, cached_r_norm, plain, rng_digest):
    started = time.perf_counter()
    parents = list(agent.parents.values())
    assert len(parents) == 1 and agent.use_Rmax_fire and agent.use_action_mask
    assert agent.use_our_missile_range and agent.maxEnemyNum == 5
    parent = parents[0]
    own = parent.getFullName()
    assert parent.isAlive()
    now = agent.manager.getTime()
    epoch = agent.manager.getEpoch()
    history = agent.actionInfos[own].lastShotTimes
    before = history_view(history, now)
    rng_before = rng_digest()
    requested = int(action['target']) - 1
    threshold = float(agent.shotThresholdTable[int(action['shotThreshold'])])
    interval = float(agent.shotIntervalTable[int(action['shotInterval'])])
    obs = agent.ourObservables[0]
    flying = 0
    if obs.contains_p('/weapon/missiles'):
        for missile in obs.at_p('/weapon/missiles'):
            if missile.at('isAlive')() and missile.at('hasLaunched')():
                flying += 1
    mask = agent.action_mask[0]['target']
    candidates = []
    tracks = list(agent.lastTrackInfo)
    assert len(tracks) <= agent.maxEnemyNum
    for index, track in enumerate(tracks):
        identity = str(track.truth)
        assert identity in cached_r_norm, 'own-observation raw r_norm missing'
        r_norm = float(cached_r_norm[identity])
        assert math.isfinite(r_norm)
        # Audited getter; one call per currently observed target, no deploy/control call.
        launchable = bool(parent.isLaunchableAt(track))
        registered = track.truth in history
        elapsed = float(now - (history[track.truth] if registered else epoch))
        gates = dict(track_available=True, mask_ok=bool(mask[index+1] > 0),
            launchable=launchable, simultaneous_ok=bool(flying < agent.maxSimulShot),
            range_ok=bool(r_norm <= threshold), interval_ok=bool(elapsed >= interval))
        candidates.append(dict(index=index, action_target=index+1, target_truth=identity,
            selected=index == requested, gates=gates, all_pass=conjunction(gates.values()),
            r_norm=r_norm, shot_threshold=threshold, shot_interval=interval,
            elapsed_since_shot=elapsed, history_registered=registered,
            history_default='existing_entry' if registered else 'manager_epoch',
            flying_missiles=flying, max_simultaneous=int(agent.maxSimulShot),
            range_source='existing_makeObs_calcRNorm_raw_double'))
    assert history_view(history, now) == before, 'shadow changed lastShotTimes'
    assert rng_digest() == rng_before, 'shadow consumed RNG'
    elapsed_seconds = time.perf_counter() - started
    assert elapsed_seconds <= .25, 'shadow per-agent diagnostic time cap exceeded'
    return dict(candidates=candidates, requested_index=requested, history_unchanged=True,
        rng_unchanged=True, extra_launchable_calls=len(tracks), extra_range_calls=0,
        measurement_seconds=elapsed_seconds)


def summarize_record(record, normal):
    record['normal_gates'] = normal['gates']
    record['normal_not_evaluated_gates'] = normal['not_evaluated_gates']
    record['normal_fire_accepted'] = bool(normal['gates']['fire_accepted'])
    candidates = record['candidates']
    selected = next((c for c in candidates if c['selected']), None)
    g = normal['gates']
    eligible = (selected is not None and g.get('target_requested') is True
        and g.get('track_available') is True and g.get('launchable') is True
        and g.get('simultaneous_ok') is True and g.get('range_ok') is False)
    for c in candidates:
        c['h1_alternative'] = bool(eligible and not c['selected'] and c['all_pass'] is True)
    record['h1_trigger_eligible'] = bool(eligible)
    record['h1_has_alternative'] = any(c['h1_alternative'] for c in candidates)
    if selected is not None:
        for gate in ('launchable','simultaneous_ok','range_ok','interval_ok'):
            if gate in g:
                assert selected['gates'][gate] == g[gate], ('selected gate differs', gate)
        for field in ('r_norm', 'elapsed_since_shot'):
            if field in g:
                assert math.isclose(selected[field], g[field], rel_tol=1e-12, abs_tol=1e-12), field
    return record
