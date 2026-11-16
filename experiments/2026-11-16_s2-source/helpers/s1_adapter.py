"""S2: S1の突破役のturnコピーに加え、同じ介入時刻だけpitch（高度保持）と、条件成立時の射撃3項目を差し替える。
観測取得・自機MWS・機体基準のturn変換はS1 adapterと同一。hookは増やさず、返す行動の写しの中だけを変える。"""
import math
import sys
from .s1_reference import Aircraft, StrikerSwitch, is_escort_track
from . import s2_reference as s2
from .s1_arm import STRIKERS, ALTITUDE_HOLD, HOLD_ALTITUDE_M, FORCE_ESCORT_SHOT

SHOT_KEYS = ('target', 'shotInterval', 'shotThreshold')


def reset_agent(agent):
    agent._s1_switch = StrikerSwitch(STRIKERS)
    agent._s1_last_decision = None
    agent._s2_last_forced_t = None


def nearest_turn(table, angle, original):
    if len(table) == 0 or not math.isfinite(angle) or not all(math.isfinite(float(x)) for x in table):
        raise ValueError('invalid runtime radians turn table')
    # Relative action angles are bounded steering offsets, not headings modulo 2pi.
    errors = [abs(float(value)-angle) for value in table]
    best = min(errors)
    ties = [i for i, error in enumerate(errors) if abs(error-best) <= 1e-12]
    return original if original in ties else min(ties)


def _snapshot(agent, own_name, my_obs, my_mws):
    t = float(agent.manager.getElapsedTime())
    if not math.isfinite(t):
        raise ValueError('nonfinite elapsed time')
    parents = list(agent.parents.values())
    first = next((p for p in parents if p.isAlive()), None)
    if first is None or not first.observables.contains_p('/shared/fighter'):
        raise ValueError('own team shared/fighter missing')
    names = [p.getFullName() for p in parents]
    parent_names = set(names)
    names += [str(name) for name, obs in first.observables.at_p('/shared/fighter').items()
              if str(name) not in parent_names]
    if len(names) != len(agent.ourMotion) or len(names) != len(agent.ourObservables):
        raise ValueError('friendly cache shape mismatch')
    friends = []; escorts = []
    for name, motion, obs in zip(names, agent.ourMotion, agent.ourObservables):
        if not bool(obs.at('isAlive')()):
            continue
        for path in ('/spec/weapon/numMsls', '/weapon/remMsls'):
            if not obs.contains_p(path):
                raise ValueError('friendly public weapon specification missing')
        initial = obs.at_p('/spec/weapon/numMsls')()
        ammo = obs.at_p('/weapon/remMsls')()
        if type(initial) not in (int, float) or type(ammo) not in (int, float):
            raise ValueError('invalid ammunition type')
        if not math.isfinite(initial) or not math.isfinite(ammo) or initial < 0 or ammo < 0 or int(ammo) != ammo:
            raise ValueError('invalid ammunition value')
        item = Aircraft(name,
            tuple(float(x) for x in agent.teamOrigin.relPtoB(motion.pos())),
            tuple(float(x) for x in agent.teamOrigin.relPtoB(motion.vel())), int(ammo))
        if len(item.p) != 3 or len(item.v) != 3:
            raise ValueError('non-3D motion')
        rcs = obs.at_p('/spec/stealth/rcsScale')() if obs.contains_p('/spec/stealth/rcsScale') else None
        if initial == 0 and rcs == 16 and not obs.contains_p('/spec/sensor/radar'):
            escorts.append(item)
        elif initial > 0:
            friends.append(item)
        else:
            raise ValueError('ambiguous friendly role')
    if len(escorts) != 1:
        raise ValueError('escort not unique and alive')
    # Already collected legal 3D tracks only. No UUID or IRST order is consulted.
    enemies = [(tuple(float(x) for x in agent.teamOrigin.relPtoB(track.pos())),
                tuple(float(x) for x in agent.teamOrigin.relPtoB(track.vel())))
               for track in agent.lastTrackInfo]
    own_mws = bool(my_mws) if my_obs.contains_p('/sensor/mws/track') else None
    return t, own_name, friends, escorts[0], enemies, own_mws


def _range_function(agent):
    # The agent module's own calcRNorm (the same legal function the distributed sample uses for its shots).
    for cls in type(agent).__mro__:
        function = getattr(sys.modules.get(cls.__module__), 'calcRNorm', None)
        if function is not None:
            return function
    raise ValueError('calcRNorm unavailable')


def _hold_altitude(agent, snapshot, copied):
    """高度保持：突破役の介入時刻だけ、pitchを腕の目標高度へ向かう既存表の値にする。"""
    record = dict(applied=False, nn_pitch=int(copied['pitch']), altitude=None, index=None, hold_altitude=HOLD_ALTITUDE_M)
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return dict(record, reason='pitch action is not a pitch angle')
    own = next(f for f in snapshot[2] if f.name == snapshot[1])
    altitude = -own.p[2]
    index = s2.pitch_index([float(x) for x in agent.pitchTable], altitude, HOLD_ALTITUDE_M)
    record.update(altitude=altitude, index=index)
    if index is None:
        return dict(record, reason='no unique pitch table entry')
    copied['pitch'] = index
    return dict(record, applied=True, reason='altitude_hold')


def _force_escort_shot(agent, p_idx, my_motion, snapshot, copied):
    """相手護衛への射撃：(a)護衛判定の航跡あり (b)発射可能 (c)RNorm<=0.5 (d)前回から20秒以上 のときだけ射撃3項目を差し替える。"""
    t, enemies = snapshot[0], snapshot[4]
    record = dict(forced=False, track_index=None, gap_ok=None, launchable=None, rnorm=None,
                  nn_shot={k: int(copied[k]) for k in SHOT_KEYS})
    if agent._s1_switch.memory is None:
        return dict(record, reason='escort never tracked')
    index = s2.escort_track_index(enemies, agent._s1_switch.escort_at(t), is_escort_track)
    if index is None:
        return dict(record, reason='no escort track now')
    record['track_index'] = index
    if index >= int(agent.maxEnemyNum):
        return dict(record, reason='escort track beyond the target action range')
    record['gap_ok'] = s2.gap_allows(t, agent._s2_last_forced_t)
    if not record['gap_ok']:
        return dict(record, reason='within minimum gap')
    indices = s2.shot_indices([float(x) for x in agent.shotIntervalTable], [float(x) for x in agent.shotThresholdTable])
    if indices is None:
        return dict(record, reason='shot tables do not match the frozen contract')
    parent = list(agent.parents.values())[p_idx]
    track = agent.lastTrackInfo[index]
    record['launchable'] = bool(parent.isLaunchableAt(track))
    if not record['launchable']:
        return dict(record, reason='not launchable')
    record['rnorm'] = float(_range_function(agent)(parent, my_motion, track, False))
    if not s2.rnorm_allows(record['rnorm']):
        return dict(record, reason='out of range')
    copied['target'] = index + 1
    copied['shotInterval'], copied['shotThreshold'] = indices
    agent._s2_last_forced_t = t
    return dict(record, forced=True, reason='escort_shot')


def apply_turn(agent, p_idx, own_name, my_motion, my_obs, my_mws, action):
    if not getattr(agent, 's1_enabled', True):
        agent._s1_last_decision = dict(mode='R0_DISABLED', strikers=None, intervenes=False,
                                      nn_turn=int(action['turn']), applied_turn=int(action['turn']))
        return action
    if not hasattr(agent, '_s1_switch'):
        reset_agent(agent)
    snapshot = None
    try:
        snapshot = _snapshot(agent, own_name, my_obs, my_mws)
        decision = agent._s1_switch.step(*snapshot)
    except (KeyError, IndexError, ValueError, TypeError, OverflowError) as error:
        decision = dict(mode='R0_INVALID', strikers=None, bearing=None, intervenes=False,
                        reason=str(error))
    decision = dict(decision, nn_turn=int(action['turn']), applied_turn=int(action['turn']))
    if decision['intervenes']:
        if not agent.dstAz_relative:
            raise ValueError('S1 requires the frozen R0 body-relative action contract')
        bearing = decision['bearing']
        # Native MotionState body-horizontal yaw, rather than velocity heading.
        parent_direction = agent.teamOrigin.relBtoP([math.cos(bearing), math.sin(bearing), 0.])
        body_direction = my_motion.dirPtoH(parent_direction, [0., 0., 0.], 'FSD', False)
        if not all(math.isfinite(float(x)) for x in body_direction) or math.hypot(float(body_direction[0]), float(body_direction[1])) <= 1e-9:
            decision.update(mode='R0_INVALID', intervenes=False, reason='invalid native body direction')
        else:
            relative = math.atan2(float(body_direction[1]), float(body_direction[0]))
            selected = nearest_turn(agent.turnTable, relative, int(action['turn']))
            decision.update(body_relative_bearing=relative, applied_turn=selected,
                            reason='legal_geometry_runtime_radians_turn_only')
    agent._s1_last_decision = decision
    if not decision['intervenes']:
        return action
    copied = dict(action)
    copied['turn'] = decision['applied_turn']
    # S2: only at the striker's intervention times. Any failure leaves that S2 part as the NN action.
    if ALTITUDE_HOLD and 'pitch' in action:
        try:
            decision['s2_altitude'] = _hold_altitude(agent, snapshot, copied)
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, StopIteration) as error:
            copied['pitch'] = action['pitch']
            decision['s2_altitude'] = dict(applied=False, reason='invalid: '+str(error))
    if FORCE_ESCORT_SHOT and all(k in action for k in SHOT_KEYS):
        before = agent._s2_last_forced_t
        try:
            decision['s2_shot'] = _force_escort_shot(agent, p_idx, my_motion, snapshot, copied)
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError) as error:
            for k in SHOT_KEYS:
                copied[k] = action[k]
            agent._s2_last_forced_t = before
            decision['s2_shot'] = dict(forced=False, reason='invalid: '+str(error))
    return copied
