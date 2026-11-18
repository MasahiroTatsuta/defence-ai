"""F1: S1aの突破役のturnコピー（S1 adapterと同じ観測取得・turn変換）に加え、4機すべてで、
味方の誘導弾がすでに向かっている相手戦闘機の航跡を選んだときだけ、行動の写しの target を0（撃たない）にする。
hookは増やさず、返す行動の写しの中だけを変える。FIRE_DISCIPLINE=false ならS1aのadapterと同じ行動・判断を返す。"""
import math
from .s1_reference import Aircraft, StrikerSwitch
from . import f1_reference as f1
from .s1_arm import STRIKERS, FIRE_DISCIPLINE


def reset_agent(agent):
    agent._s1_switch = StrikerSwitch(STRIKERS)
    agent._s1_last_decision = None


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


def _inflight(agent, track):
    """自軍全機（撃墜された味方は生き残りが代理更新した記録）の飛行中の誘導弾ごとに [機体の番号, 弾の番号, 同じ対象か]。
    同じ対象かは公式の Track3D.isSame（配布サンプルが射撃間隔の辞書 lastShotTimes のキーに使うのと同じ、航跡の同一性）。"""
    make = type(track)
    out = []
    for i, obs in enumerate(agent.ourObservables):
        if not obs.contains_p('/weapon/missiles'):
            continue
        for j, missile in enumerate(obs.at_p('/weapon/missiles')):
            if bool(missile.at('isAlive')()) and bool(missile.at('hasLaunched')()):
                out.append([i, j, bool(make(missile['target']).isSame(track))])
    return out


def _fire_discipline(agent, snapshot, action):
    """F1：NNが選んだ航跡が相手護衛かもしれない位置でなく、そこへ味方の弾が飛んでいるときだけ target を0にする。"""
    record = dict(applied=False, nn_target=int(action['target']), track_index=None, exempt=None, inflight=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    enemies = snapshot[4]
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    k = record['nn_target'] - 1
    if 0 <= k < len(enemies):
        record['track_index'] = k
        record['exempt'] = f1.possible_escort(enemies[k][0])
        if not record['exempt']:
            record['inflight'] = _inflight(agent, agent.lastTrackInfo[k])
    veto, index, reason = f1.decide(record['nn_target'], enemies, [x[2] for x in (record['inflight'] or [])])
    if index != record['track_index']:
        raise ValueError('reference index mismatch')
    record.update(applied=veto, reason=reason)
    if not veto:
        return action, record
    copied = dict(action)
    copied['target'] = 0
    return copied, record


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
    result = action
    if decision['intervenes']:
        result = dict(action)
        result['turn'] = decision['applied_turn']
    if FIRE_DISCIPLINE and 'target' in action:
        # F1: after S1, for every fighter. Any failure leaves the S1a action unchanged.
        before = result
        try:
            result, decision['f1'] = _fire_discipline(agent, snapshot, result)
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['f1'] = dict(applied=False, nn_target=int(before['target']), track_index=None, exempt=None, inflight=None,
                                  reason='invalid: '+str(error))
    return result
