"""Actor-visible shared missile collection. No simulator or learned policy imports."""
import math
import uuid
from fallback_core import choose, observed_missiles


def valid_uuid(value):
    assert isinstance(value, str) and str(uuid.UUID(value)) == value.lower()
    assert uuid.UUID(value).int != 0, 'live shared missile target UUID missing'
    return value


def capture(agent, plain):
    """Only read the cache already built by the original makeObs."""
    now = float(agent.manager.getElapsedTime())
    tt = float(agent.manager.getTime().toTT().value)
    assert math.isfinite(now) and math.isfinite(tt)
    own = list(agent.parents.values())[0].getFullName()
    shared = agent.ourObservables[0].at_p('/shared/fighter')
    names = [own]+[name for name, _ in shared.items() if name != own]
    assert len(names) == len(agent.ourObservables) == 5
    sources, union = [], []
    for name, obs in zip(names, agent.ourObservables):
        alive = bool(plain(obs.at('isAlive')))
        live = observed_missiles(obs, plain)
        assert obs.contains_p('/weapon/missiles')
        ages = {}
        for m in obs.at_p('/weapon/missiles'):
            if not bool(plain(m.at('isAlive'))) or not bool(plain(m.at('hasLaunched'))):
                continue
            identity = plain(m.at('fullName'))
            assert identity.startswith(name+'/'), 'shared missile/source mismatch'
            assert m.contains_p('/motion/time'), 'shared missile motion timestamp missing'
            motion_time = plain(m.at_p('/motion/time'))
            assert motion_time['timeSystem'] == 'TT'
            age = tt-float(motion_time['value'])
            assert math.isfinite(age) and -1e-8 <= age <= 1.+1e-8, 'stale shared missile cache'
            ages[identity] = dict(motion_time=motion_time, age_seconds=age)
        for m in live:
            valid_uuid(m['target']['truth'])
            m.update(source=name, source_alive=alive, **ages[m['missile']])
        sources.append(dict(asset=name, alive=alive, live_launched_missiles=len(live)))
        union.extend(live)
    assert len({m['missile'] for m in union}) == len(union), 'duplicate shared missile'
    cached = []
    for m in agent.msls:
        if not bool(plain(m.at('isAlive'))) or not bool(plain(m.at('hasLaunched'))):
            continue
        cached.append((plain(m.at('fullName')), valid_uuid(plain(m.at('target'))['truth'])))
    assert sorted(cached) == sorted((m['missile'],m['target']['truth']) for m in union), 'msls/ourObservables mismatch'
    return dict(time=now, actor=agent.getFullName(), asset=own, cache_time_tt=tt,
        timestamp_source='received cached missile motion.time; not datalink send timestamp',
        maximum_age_seconds=1., sources=sources, missiles=union,
        candidates=[dict(index=i,target_truth=str(t.truth),raw_target_uuid='UUID:'+valid_uuid(str(t.truth)))
            for i,t in enumerate(agent.lastTrackInfo)])


def choose_shared(measurement, own, shared):
    own_map = {m['missile']:m['target']['truth'] for m in own}
    all_map = {m['missile']:m['target']['truth'] for m in shared}
    assert len(all_map) == len(shared)
    assert all(all_map.get(n) == t for n,t in own_map.items()), 'own missile missing from received shared cache'
    for m in shared:
        assert m['alive'] is True and m['has_launched'] is True
        valid_uuid(m['target']['truth'])
    return choose(measurement, shared)
