"""P1: S1aの突破役のturnコピー（S1 adapterと同じ観測取得・turn変換）に加え、支援機（突破役でない機体）で、
自陣側に入り自軍の護衛対象機へ近づく相手機の航跡の担当（最寄りの支援機、50km以内）になったときだけ、自機MWSが無い間、
行動の写しの target をその航跡にし、turn をその見越し点へ向ける。
W1：さらに、S1の突破役は残り弾が2発以下のとき、相手護衛と識別できない航跡への target を 0（撃たない）にする（AMMO_RESERVE）。
hookは増やさず、返す行動の写しの中だけを変える。INCOMING_RETARGET=false かつ AMMO_RESERVE=false ならS1aのadapterと同じ行動・判断を返し、
AMMO_RESERVE=false ならP1のadapterと同じ行動・判断を返す。
D2：DUAL_ENGAGE=true なら、P1の担当の決め方を「侵入航跡ごとに最寄りの支援機1機」から「近い順に2機」に替える（d2_reference）。false ならW1と同じ。
N1：SUPPORT_ALTITUDE_HOLD=true なら、W1の後に、支援機（S1の突破役でない機体）で自機MWSが無い間、pitch だけを高度9,000m保持の指令にする（n1_reference）。
false（またはs1_armに定数が無い）ならD2と同じ行動・判断を返す。
W2：SUPPORT_AMMO_RESERVE=true なら、W1の後（N1の前）に、支援機でD2の担当でない間、残り弾2発以下なら、護衛でも侵入航跡でもない航跡への
target を 0 にする（w2_reference）。false（またはs1_armに定数が無い）ならN1のadapterと同じ行動・判断を返す。
Q1：SUPPORT_CLOSING_DISCIPLINE=true なら、W2の後（N1の前）に、支援機（D2の担当の有無によらない）で、狙う航跡が護衛でなく、
接近速度（自機と航跡の3次元の位置・速度）が300m/s未満なら target を 0 にする（q1_reference）。false（またはs1_armに定数が無い）ならW2のadapterと同じ行動・判断を返す。
L1：GUARD_STATION=true なら、Q1の後（N1の前）に、弾のある支援機のうち自軍護衛＋(40km,0)（守りの位置）に最も近い1機（守り役）が、
そこから15kmより離れていて、D2の担当でなく、自機MWSが無いとき、turn だけを守りの位置の方位へ向ける（l1_reference）。
target・pitch・射撃設定は変えない。false（またはs1_armに定数が無い）ならQ1のadapterと同じ行動・判断を返す。
L2：GUARD_AFTER_S（秒）が与えられていれば、L1の守りを試合の経過時刻が GUARD_AFTER_S 以上の行だけで評価する（l2_reference）。それより前は
l1の記録に reason='before the switch time' を残して何も変えない。decision['l2']=dict(switch_time, active) を記録する。
None（またはs1_armに定数が無い）ならL1のadapterと同じ行動・判断を返す。
E1：ESCORT_RANGE_HOLD=true なら、Q1の後（L1/L2の前）に、target が相手護衛と識別できる航跡を指し、その3次元距離が40kmを越えるなら target を 0 にする
（e1_reference、突破役・支援機の両方）。turn ほかは変えない。false（またはs1_armに定数が無い）ならL2のadapterと同じ行動・判断を返す。
Q2：STRIKER_CLOSING_DISCIPLINE=true なら、E1の後（L1/L2の前）に、突破役で target が相手護衛と識別できない航跡を指し、その接近速度が300m/s未満なら target を 0 にする
（q2_reference、Q1の規則を突破役に当てる）。turn ほかは変えない。false（またはs1_armに定数が無い）ならE1のadapterと同じ行動・判断を返す。
S3：ESCORT_RANGE_BY_ALTITUDE=true なら、E1の上限を自機の高度で決める（10,000m以上なら60km、未満は40km、s3_reference.escort_range_limit）。decision['e1'] に altitude・limit を足す。
STRIKER_HOLD_ALTITUDE_M（m）が与えられていれば、L1/L2の後に、S1の突破役でS1が介入している行（mode が STRIKE か SEARCH）だけ、pitch を高度保持の指令にする
（s3_reference.decide_hold、値は s3_reference.HOLD_ALTITUDE_M と一致しなければならない）。decision['s3']=dict(applied, nn_pitch, applied_pitch, altitude, command_deg, reason)。
どちらも false/None（またはs1_armに定数が無い）ならQ2のadapterと同じ行動・判断を返す。
G2H：GUARD_HOLD_ALTITUDE_M（m）が与えられていれば、S3(a)の後（N1の前）に、L1の規則の守り役（decision['l1'] の guard、L2の切り替え前は守り役なし）で
自機MWSが無い行だけ、pitch を高度保持の指令にする（g2_reference.decide_hold、値は g2_reference.HOLD_ALTITUDE_M と一致しなければならない。GUARD_STATION が要る）。
D2の担当中も保つ（turn・target は変えない）。decision['g2']=dict(applied, nn_pitch, applied_pitch, guard, altitude, command_deg, reason)。
None（またはs1_armに定数が無い）ならS3のadapterと同じ行動・判断を返す。
T1：STRIKER_THREAT_DESCENT=true なら、S3(a)の後（G2Hの前）に、S3(a)が当たった行（decision['s3'] の applied、S1の突破役でS1が介入中）だけ、
相手護衛と識別できない航跡で3次元距離80km以内・高度6,000m以上のものが見えていれば、pitch を高度6,000m保持の指令（大きく下るときは−30°）にする
（t1_reference.decide。STRIKER_HOLD_ALTITUDE_M が要る）。turn・target・射撃設定は変えない。
decision['t1']=dict(applied, s3_pitch, applied_pitch, threats, nearest_range, nearest_altitude, altitude, command_deg, reason)。
false（またはs1_armに定数が無い）ならG2Hのadapterと同じ行動・判断を返す。
EV1：EVASION_TOWARD_NOSE=true なら、最後（N1の後）に、自機MWSが作動している行（deploy が誘導弾を背にする方位＋evasion_turnTable へ向ける行）だけ、
背にする方位（自機MWSの航跡の方向の和の逆向き、機首からの相対）の大きさが135°以上（誘導弾が機首の±45°以内から来た）なら、
turn を evasion_turnTable の −sign(背にする方位)×45° の番号にする（ev1_reference.decide。機首の方位は自機の MotionState の getAZ）。
pitch・target・射撃設定は変えない。ほかの規則は自機MWSの行の turn を変えない。
decision['ev1']=dict(applied, nn_turn, applied_turn, away, tracks, reason)。nn_turn は EV1 の前の turn。applied なら decision['applied_turn'] も更新する。
false（またはs1_armに定数が無い）ならT1のadapter（旗の値ごと）と同じ行動・判断を返す。
E2：ESCORT_RANGE_M（m）が与えられ、ESCORT_RANGE_BY_ALTITUDE が false なら、E1の上限を自機の高度によらずその値にする（s3_reference.decide_escort）。
decision['e1'] に limit を足す。値は s3_reference.decide_escort が受け付ける正の有限値でなければならない（そうでなければ E1 の評価が invalid になり target は土台のまま）。
None（またはs1_armに定数が無い）ならEV1のadapter（旗の値ごと）と同じ行動・判断を返す。
EVF：EVASION_FAST=true なら、apply_turn（deploy）は行動・判断を変えずに、その機体の control が使う値（deploy の時刻、自機MWSの有無、
NN の turn・pitch、回避した行ならその turn・pitch）を agent._evf_memory に残す。control_evasion（Agent の control の観測の更新の直後に1回呼ぶ）は、
自機MWSが作動している機体だけ、回避の向き（actionInfo.dstDir）を最新の自機MWSの航跡で deploy と同じ式で計算し直す（evf_reference.evasion_direction）。
deploy と同じ時刻の control では変えない。turn は直前の deploy が回避していればその turn、していなければ自機MWSが作動した最初の control の行で
NN の turn に EV1（EVASION_TOWARD_NOSE のとき）を当てて決め、次の deploy まで保つ。agent._evf_records にその control の記録を残す。
false（またはs1_armに定数が無い）なら control_evasion は何もせず、apply_turn は E2 の adapter（旗の値ごと）と同じ行動・判断を返す。
PD：POST_LAUNCH_DRAG=true なら、L1/L2の後（S3(a)の前）に、支援機（S1の突破役でない機体）で、自機の撃った誘導弾のうち生きていて飛翔時間が15秒以下のものがあり、
この行の turn をほかの規則（S1・P1/D2・L1/L2）が変えておらず（どれかの記録が invalid なら不明として変えない）、自機MWSが無いなら、
turn を、いちばん新しい弾の推定目標から真後ろへ離れる方位へ向ける（pd_reference.decide。機体基準への変換と turn 表の選択はP1・L1と同じ）。
自機の弾の値は、R0のAgentがNNの入力 friend_missile に使うのと同じ計算（manager の時刻−launchedT、Track3D(target) を local CRS へ移して現在時刻へ外挿し、
自チーム座標へ）で、自機の observables の /weapon/missiles から取る（そのため PD が on のときだけ ASRCAISim1.core の Time・Track3D を読み込む）。
target・pitch・射撃設定は変えない。decision['pd']=dict(applied, nn_turn, applied_turn, flight_time, target_p, bearing, reason, missiles, launched, total
[, body_relative_bearing])。missiles は生きている発射済みの自機の弾の [飛翔時間, 推定目標の位置] の並び、launched は発射済みの数、total は搭載の数。
applied なら decision['applied_turn'] も更新する。false（またはs1_armに定数が無い）なら EVF の adapter（旗の値ごと）と同じ行動・判断を返す。
RC：SHOT_RANGE_CAP=true なら、最後（ほかのすべての規則の後、EVFの記録の前）に、全機（突破役・支援機・守り役）で、ほかの規則の後の target が
相手護衛と識別できない航跡を指し、その航跡の高度が8,000m未満で、選んだ射撃閾値（RNorm の上限）が .3 より大きいなら、射撃閾値を .3 の番号にする
（rc_reference.decide。R0の deploy は「標的の RNorm ≤ 射撃閾値」のときだけ撃つので、低い相手戦闘機へは RNorm .3 以下まで撃たなくなる）。
target・turn・pitch・射撃間隔は変えない。decision['rc']=dict(applied, nn_threshold, applied_threshold, target, altitude, escort_track, reason)。
false（またはs1_armに定数が無い）なら PD の adapter（旗の値ごと）と同じ行動・判断を返す。
HG：RAID_GUARD=true なら、Q1・E1・Q2 の後（L1/L2 の前）に、この機体（Agent）の引き金の状態を行ごとに合法の航跡で進める（hg_reference.step：
相手護衛と識別されない高度10,500m以上・速さ400m/s以上の航跡と、同じ行の高度6,000m未満の航跡2つ以上が、どちらも試合の300秒までにそろったら、
その行から試合の終わりまで働く。状態は reset_agent で初期化し、評価に失敗した行は状態を進めない）。
decision['hg']=dict(active, trigger_time, high_time, low_time, high, low, reason)。働いている行では、L2 の切り替え時刻（GUARD_AFTER_S）より前でも
L1 を評価し、L1/L2 の後で、L1 の守り役で自機MWSが無い行だけ pitch を高度12,000m保持の指令にする（g2_reference.decide_hold。decision['g2'] は G2H と同じ形）。
GUARD_STATION が要り、GUARD_HOLD_ALTITUDE_M とは併用しない。decision['l2'] は L2 と同じ（switch_time と t≥switch_time）。働いていない行は L2 の旗のときと同じ。
false（またはs1_armに定数が無い）なら RC の adapter（旗の値ごと）と同じ行動・判断を返す。
HR：RAID_STRIKER=true（RAID_GUARD が要る）なら、HG の引き金を Q1 の後・E1 の前で進め（引き金は合法の航跡と時刻だけで決まり、その間の段はどちらも変えないので、
HG の記録・行動は HG の位置で進めたときと同じ）、この機体の gate を決める（hr_reference.gate：引き金が働いていて、その時刻が RAID_STRIKER_DEADLINE_S〈240秒〉以下）。
decision['hr']=dict(gated, trigger_time, deadline, reason)。gate の行では、(b) E1（E2）の上限を、自機の高度が10,000m以上なら60km、未満なら ESCORT_RANGE_M にする
（hr_reference.escort_limit。e1 の記録に自機の altitude を足す。gate でない行も altitude を記録し、上限は ESCORT_RANGE_M）。(a) HG の高度保持と PD の後で、
S1 が介入している突破役（STRIKE・SEARCH）の pitch を S3(a) と同じ高度12,000m保持の指令にする（s3_reference.decide_hold。
decision['hr_hold']=dict(applied, nn_pitch, applied_pitch, altitude, command_deg, reason)。gate でない行は reason 'not gated'）。
LCD：RAID_STRIKER_CLIMB_DELAY_S（秒、RAID_STRIKER が要る）が与えられていれば、HR(a) が当たるはずの行（gate で S1 が介入している突破役）のうち、
経過時刻がこの機体の引き金の時刻＋その秒数より前の行（hr_reference.climb_ready が False）は pitch を変えず、decision['hr_hold'] を
dict(applied=False, nn_pitch, applied_pitch=nn_pitch, altitude, command_deg=None, reason='climb delay') にする。ほかの行は LCR と同じ。
STRIKER_HOLD_ALTITUDE_M・ESCORT_RANGE_BY_ALTITUDE とは併用しない。false（またはs1_armに定数が無い）なら HG の adapter（旗の値ごと）と同じ行動・判断を返す。
SPR：SPRINT=true（RAID_GUARD・RAID_STRIKER が要る）なら、HR(a) の後（S3(a) の前、RC の前）に、2つ目の S1（StrikerSwitch(spr_reference.STRIKERS)、
毎行この機体の合法の観測で進める）の突破役（順位の上から2機）で、S1 が介入している行（STRIKE・SEARCH）のうち、働く行（spr_reference.active_phase：
HR の gate の行か、gate でなく経過時刻200秒未満の行）だけ、turn を S1 の会合点の方位＋避ける角度（spr_reference.choose_offset：高度10,500m以上・
速さ400m/s以上・100km以内の相手護衛でない航跡との90秒以内の最接近の水平距離を30km以上にする最小の角度。目標点まで70km以内なら避けない）へ、
pitch を高度12,000m保持（s3_reference.decide_hold）にする。HR の上昇の遅れの間（gate で climb_ready が False）は、高度10,000m未満の機体の pitch は変えない。
2機目（S1 の1つ目の突破役でない機体）は、L1 の守り役の行と、ほかの規則（P1/D2・L1/L2・PD）が turn を変えた行では変えない。機体基準への変換と turn 表の選択は S1 と同じ。
decision['spr']=dict(applied, phase, strikers, mode, intervenes, role, target, bearing, target_distance, offset_deg, threats, min_cpa, cpa_by_offset,
avoid_reason, body_relative_bearing, in_turn, applied_turn, in_pitch, applied_pitch, altitude, delay, command_deg, reason)。in_turn・in_pitch は SPR の前の値。
turn を変えたら decision['applied_turn'] も更新する。false（またはs1_armに定数が無い）なら LCD の adapter（旗の値ごと）と同じ行動・判断を返す。"""
import math
from .s1_reference import Aircraft, StrikerSwitch, is_escort_track
from . import p1_reference as p1
from . import w1_reference as w1
from . import d2_reference as d2
from . import n1_reference as n1
from . import w2_reference as w2
from . import q1_reference as q1
from . import l1_reference as l1
from . import l2_reference as l2
from . import e1_reference as e1
from . import q2_reference as q2
from . import s3_reference as s3
from . import g2_reference as g2
from . import t1_reference as t1
from . import ev1_reference as ev1
from . import evf_reference as evf
from . import pd_reference as pd
from . import rc_reference as rc
from . import hg_reference as hg
from . import hr_reference as hr
from . import spr_reference as spr
from .s1_arm import STRIKERS, INCOMING_RETARGET, AMMO_RESERVE
from . import s1_arm as _arm
DUAL_ENGAGE = getattr(_arm, 'DUAL_ENGAGE', False)
SUPPORT_ALTITUDE_HOLD = getattr(_arm, 'SUPPORT_ALTITUDE_HOLD', False)
SUPPORT_AMMO_RESERVE = getattr(_arm, 'SUPPORT_AMMO_RESERVE', False)
SUPPORT_CLOSING_DISCIPLINE = getattr(_arm, 'SUPPORT_CLOSING_DISCIPLINE', False)
GUARD_STATION = getattr(_arm, 'GUARD_STATION', False)
GUARD_AFTER_S = getattr(_arm, 'GUARD_AFTER_S', None)
ESCORT_RANGE_HOLD = getattr(_arm, 'ESCORT_RANGE_HOLD', False)
STRIKER_CLOSING_DISCIPLINE = getattr(_arm, 'STRIKER_CLOSING_DISCIPLINE', False)
ESCORT_RANGE_BY_ALTITUDE = getattr(_arm, 'ESCORT_RANGE_BY_ALTITUDE', False)
STRIKER_HOLD_ALTITUDE_M = getattr(_arm, 'STRIKER_HOLD_ALTITUDE_M', None)
GUARD_HOLD_ALTITUDE_M = getattr(_arm, 'GUARD_HOLD_ALTITUDE_M', None)
STRIKER_THREAT_DESCENT = getattr(_arm, 'STRIKER_THREAT_DESCENT', False)
EVASION_TOWARD_NOSE = getattr(_arm, 'EVASION_TOWARD_NOSE', False)
ESCORT_RANGE_M = getattr(_arm, 'ESCORT_RANGE_M', None)
EVASION_FAST = getattr(_arm, 'EVASION_FAST', False)
POST_LAUNCH_DRAG = getattr(_arm, 'POST_LAUNCH_DRAG', False)
SHOT_RANGE_CAP = getattr(_arm, 'SHOT_RANGE_CAP', False)
RAID_GUARD = getattr(_arm, 'RAID_GUARD', False)
RAID_STRIKER = getattr(_arm, 'RAID_STRIKER', False)
RAID_STRIKER_DEADLINE_S = getattr(_arm, 'RAID_STRIKER_DEADLINE_S', None)
RAID_STRIKER_CLIMB_DELAY_S = getattr(_arm, 'RAID_STRIKER_CLIMB_DELAY_S', None)
SPRINT = getattr(_arm, 'SPRINT', False)


def reset_agent(agent):
    agent._s1_switch = StrikerSwitch(STRIKERS)
    agent._s1_last_decision = None
    if EVASION_FAST:
        agent._evf_memory = {}
        agent._evf_records = []
    if RAID_GUARD:
        agent._hg_state = hg.initial()
    if SPRINT:
        agent._spr_switch = StrikerSwitch(spr.STRIKERS)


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


def _engage(agent, snapshot, decision, action, my_motion):
    """P1：自陣側で自軍護衛対象機へ近づく相手機の航跡の担当（最寄りの支援機、50km以内）なら、自機MWSが無い間、
    target をその航跡にし、turn をその見越し点の方位へ向ける（S1の突破役と同じ機体基準への変換）。"""
    record = dict(applied=False, nn_target=int(action['target']), applied_target=int(action['target']), track_index=None, bearing=None,
                  reason=None, nn_turn=int(action['turn']), applied_turn=int(action['turn']))
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    strikers = decision.get('strikers')
    got = (d2 if DUAL_ENGAGE else p1).decide(own_name, record['nn_target'], [(f.name, f.p) for f in friends], escort.p, enemies,
                    None if strikers is None else list(strikers), int(agent.maxEnemyNum), own_mws)
    record.update(got)
    if not got['applied']:
        return action, record
    if not agent.dstAz_relative:
        raise ValueError('P1 requires the frozen R0 body-relative action contract')
    bearing = got['bearing']
    parent_direction = agent.teamOrigin.relBtoP([math.cos(bearing), math.sin(bearing), 0.])
    body_direction = my_motion.dirPtoH(parent_direction, [0., 0., 0.], 'FSD', False)
    if not all(math.isfinite(float(x)) for x in body_direction) or math.hypot(float(body_direction[0]), float(body_direction[1])) <= 1e-9:
        raise ValueError('invalid native body direction')
    relative = math.atan2(float(body_direction[1]), float(body_direction[0]))
    selected = nearest_turn(agent.turnTable, relative, int(action['turn']))
    record.update(body_relative_bearing=relative, applied_turn=selected)
    copied = dict(action)
    copied['target'] = got['applied_target']
    copied['turn'] = selected
    return copied, record


def _reserve(agent, snapshot, decision, action):
    """W1：突破役で残り弾2発以下なら、護衛と識別できない航跡への target を 0 にする。turn ほかは変えない。"""
    record = dict(applied=False, nn_target=int(action['target']), applied_target=int(action['target']), ammo=None, escort_track=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    strikers = decision.get('strikers')
    got = w1.decide(own_name, record['nn_target'], None if strikers is None else list(strikers), mine[0].ammo, enemies,
                    int(agent.maxEnemyNum), is_escort_track)
    record.update(got)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['target'] = got['applied_target']
    return copied, record


def _hold(agent, snapshot, decision, action):
    """N1：支援機で自機MWSが無い間、pitch を高度保持の指令にする。turn・target・射撃設定は変えない。"""
    record = dict(applied=False, nn_pitch=int(action['pitch']), applied_pitch=int(action['pitch']), altitude=None, command_deg=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return action, dict(record, reason='pitch action is not a pitch angle')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    altitude = -float(mine[0].p[2])
    strikers = decision.get('strikers')
    got = n1.decide(own_name, record['nn_pitch'], None if strikers is None else list(strikers), own_mws, altitude,
                    [float(x) for x in agent.pitchTable])
    record.update(got, altitude=altitude)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['pitch'] = got['applied_pitch']
    return copied, record


def _support_reserve(agent, snapshot, decision, action):
    """W2：支援機でD2の担当でない間、残り弾2発以下なら、護衛でも侵入航跡でもない航跡への target を 0 にする。turn ほかは変えない。"""
    record = dict(applied=False, nn_target=int(action['target']), applied_target=int(action['target']), ammo=None, escort_track=None,
                  incoming_track=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    p1_record = decision.get('p1')
    if p1_record is None or str(p1_record.get('reason')).startswith('invalid'):
        assigned = None
    else:
        assigned = bool(p1_record['applied'])
    strikers = decision.get('strikers')
    got = w2.decide(own_name, record['nn_target'], None if strikers is None else list(strikers), assigned, mine[0].ammo, enemies,
                    int(agent.maxEnemyNum), escort.p, is_escort_track, d2.incoming)
    record.update(got)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['target'] = got['applied_target']
    return copied, record


def _support_closing(agent, snapshot, decision, action):
    """Q1：支援機で、狙う航跡が護衛でなく接近速度が300m/s未満なら target を 0 にする。turn ほかは変えない。"""
    record = dict(applied=False, nn_target=int(action['target']), applied_target=int(action['target']), closing=None, escort_track=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    strikers = decision.get('strikers')
    got = q1.decide(own_name, record['nn_target'], None if strikers is None else list(strikers), mine[0].p, mine[0].v, enemies,
                    int(agent.maxEnemyNum), is_escort_track)
    record.update(got)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['target'] = got['applied_target']
    return copied, record


def _striker_closing(agent, snapshot, decision, action):
    """Q2：突破役で、狙う航跡が護衛でなく接近速度が300m/s未満なら target を 0 にする。turn ほかは変えない。"""
    record = dict(applied=False, nn_target=int(action['target']), applied_target=int(action['target']), closing=None, escort_track=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    strikers = decision.get('strikers')
    got = q2.decide(own_name, record['nn_target'], None if strikers is None else list(strikers), mine[0].p, mine[0].v, enemies,
                    int(agent.maxEnemyNum), is_escort_track)
    record.update(got)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['target'] = got['applied_target']
    return copied, record


def _escort_range(agent, snapshot, decision, action):
    """E1：target が相手護衛と識別できる航跡を指し、その3次元距離が40kmを越えるなら target を 0 にする。turn ほかは変えない。"""
    record = dict(applied=False, nn_target=int(action['target']), applied_target=int(action['target']), range=None, escort_track=None, reason=None)
    if ESCORT_RANGE_BY_ALTITUDE:
        record.update(altitude=None, limit=None)
    elif ESCORT_RANGE_M is not None:
        record.update(limit=None)
        if RAID_STRIKER:
            record.update(altitude=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    strikers = decision.get('strikers')
    if ESCORT_RANGE_BY_ALTITUDE:
        # S3(b)：上限を自機の高度で決める（10,000m以上なら60km、未満はE1と同じ40km）
        altitude = -float(mine[0].p[2])
        limit = s3.escort_range_limit(altitude)
        got = s3.decide_escort(record['nn_target'], None if strikers is None else list(strikers), mine[0].p, enemies, int(agent.maxEnemyNum),
                               is_escort_track, limit)
        record.update(altitude=altitude, limit=limit)
    elif ESCORT_RANGE_M is not None:
        # E2：上限を自機の高度によらず ESCORT_RANGE_M にする（判定は S3(b) と同じ s3_reference.decide_escort）
        limit = ESCORT_RANGE_M
        if RAID_STRIKER:
            # HR(b)：gate の行だけ、上限を自機の高度で決める（10,000m以上なら60km、未満は ESCORT_RANGE_M）。gate でない行も高度を記録する
            altitude = -float(mine[0].p[2])
            limit = hr.escort_limit(_gated(decision), altitude, ESCORT_RANGE_M)
            record.update(altitude=altitude)
        got = s3.decide_escort(record['nn_target'], None if strikers is None else list(strikers), mine[0].p, enemies, int(agent.maxEnemyNum),
                               is_escort_track, limit)
        record.update(limit=limit)
    else:
        got = e1.decide(record['nn_target'], None if strikers is None else list(strikers), mine[0].p, enemies, int(agent.maxEnemyNum), is_escort_track)
    record.update(got)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['target'] = got['applied_target']
    return copied, record


def _striker_hold(agent, snapshot, decision, action):
    """S3(a)：S1の突破役でS1が介入している行（STRIKE・SEARCH）だけ、pitch を高度保持の指令にする。turn・target・射撃設定は変えない。"""
    record = dict(applied=False, nn_pitch=int(action['pitch']), applied_pitch=int(action['pitch']), altitude=None, command_deg=None, reason=None)
    if float(STRIKER_HOLD_ALTITUDE_M) != s3.HOLD_ALTITUDE_M:
        raise ValueError('arm hold altitude differs from s3_reference')
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return action, dict(record, reason='pitch action is not a pitch angle')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    altitude = -float(mine[0].p[2])
    strikers = decision.get('strikers')
    got = s3.decide_hold(own_name, record['nn_pitch'], None if strikers is None else list(strikers), decision.get('mode'), decision.get('intervenes'),
                         altitude, [float(x) for x in agent.pitchTable])
    record.update(got, altitude=altitude)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['pitch'] = got['applied_pitch']
    return copied, record


def _threat_descent(agent, snapshot, decision, action):
    """T1：S3(a)が当たった行（介入中の突破役）だけ、相手護衛と識別できない高い航跡が近ければ pitch を降下の指令にする。turn・target・射撃設定は変えない。"""
    record = dict(applied=False, s3_pitch=int(action['pitch']), applied_pitch=int(action['pitch']), threats=None, nearest_range=None,
                  nearest_altitude=None, altitude=None, command_deg=None, reason=None)
    if STRIKER_HOLD_ALTITUDE_M is None:
        raise ValueError('T1 requires the S3(a) striker altitude hold')
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return action, dict(record, reason='pitch action is not a pitch angle')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    s3_record = decision.get('s3')
    s3_applied = s3_record is not None and s3_record.get('applied') is True
    got = t1.decide(s3_applied, record['s3_pitch'], mine[0].p, enemies, is_escort_track, [float(x) for x in agent.pitchTable])
    record.update(got, s3_pitch=record['s3_pitch'])
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['pitch'] = got['applied_pitch']
    return copied, record


def _guard_hold(agent, snapshot, decision, action):
    """G2H：L1の守り役（decision['l1'] の guard）で自機MWSが無い行だけ、pitch を高度保持の指令にする。turn・target・射撃設定は変えない。"""
    record = dict(applied=False, nn_pitch=int(action['pitch']), applied_pitch=int(action['pitch']), guard=None, altitude=None, command_deg=None, reason=None)
    if float(GUARD_HOLD_ALTITUDE_M) != g2.HOLD_ALTITUDE_M:
        raise ValueError('arm guard hold altitude differs from g2_reference')
    if not GUARD_STATION:
        raise ValueError('the guard hold requires the L1 guard station')
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return action, dict(record, reason='pitch action is not a pitch angle')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    altitude = -float(mine[0].p[2])
    l1_record = decision.get('l1')
    if l1_record is None or str(l1_record.get('reason')).startswith('invalid'):
        guard = None
    else:
        guard = l1_record.get('guard')
    got = g2.decide_hold(own_name, record['nn_pitch'], guard, own_mws, altitude, [float(x) for x in agent.pitchTable])
    record.update(got, guard=guard, altitude=altitude)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['pitch'] = got['applied_pitch']
    return copied, record


def _guard_station(agent, snapshot, decision, action, my_motion):
    """L1：守り役が守りの位置から15kmより離れていて、D2の担当でなく自機MWSが無いなら、turn を守りの位置の方位へ向ける。
    target ほかは変えない。機体基準への変換と turn 表の選択はP1（_engage）と同じ。"""
    record = dict(applied=False, guard=None, station=None, distance=None, armed_supports=None, bearing=None, reason=None,
                  nn_turn=int(action['turn']), applied_turn=int(action['turn']))
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    p1_record = decision.get('p1')
    if p1_record is None or str(p1_record.get('reason')).startswith('invalid'):
        assigned = None
    else:
        assigned = bool(p1_record['applied'])
    strikers = decision.get('strikers')
    args = (own_name, [(f.name, f.p, f.ammo) for f in friends], escort.p, None if strikers is None else list(strikers), assigned, own_mws)
    raid = RAID_GUARD and bool((decision.get('hg') or {}).get('active'))   # HG：引き金が働いている行は切り替え時刻より前でも評価する
    got = l2.keep() if GUARD_AFTER_S is not None and l2.before_switch(t, GUARD_AFTER_S) and not raid else l1.decide(*args)
    record.update(got)
    if not got['applied']:
        return action, record
    if not agent.dstAz_relative:
        raise ValueError('L1 requires the frozen R0 body-relative action contract')
    bearing = got['bearing']
    parent_direction = agent.teamOrigin.relBtoP([math.cos(bearing), math.sin(bearing), 0.])
    body_direction = my_motion.dirPtoH(parent_direction, [0., 0., 0.], 'FSD', False)
    if not all(math.isfinite(float(x)) for x in body_direction) or math.hypot(float(body_direction[0]), float(body_direction[1])) <= 1e-9:
        raise ValueError('invalid native body direction')
    relative = math.atan2(float(body_direction[1]), float(body_direction[0]))
    selected = nearest_turn(agent.turnTable, relative, int(action['turn']))
    record.update(body_relative_bearing=relative, applied_turn=selected)
    copied = dict(action)
    copied['turn'] = selected
    return copied, record


def _raid_trigger(agent, snapshot):
    """HG：この機体（Agent）の引き金の状態を、この行の合法の航跡で進める（hg_reference.step）。失敗したら状態を進めず invalid を記録する。"""
    state = getattr(agent, '_hg_state', None)
    if state is None:
        state = agent._hg_state = hg.initial()
    try:
        if snapshot is None:
            raise ValueError('no legal snapshot')
        t, own_name, friends, escort, enemies, own_mws = snapshot
        new, record = hg.step(state, t, enemies, is_escort_track)
    except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
        return dict(active=state['trigger_time'] is not None, trigger_time=state['trigger_time'], high_time=state['high_time'],
                    low_time=state['low_time'], high=None, low=None, reason='invalid: '+str(error))
    agent._hg_state = new
    return dict(record, reason='evaluated')


def _raid_hold(agent, snapshot, decision, action):
    """HG：引き金が働いている行で、L1の守り役（decision['l1'] の guard）で自機MWSが無い行だけ、pitch を高度保持の指令にする（G2H と同じ規則）。
    turn・target・射撃設定は変えない。"""
    record = dict(applied=False, nn_pitch=int(action['pitch']), applied_pitch=int(action['pitch']), guard=None, altitude=None, command_deg=None, reason=None)
    if GUARD_HOLD_ALTITUDE_M is not None:
        raise ValueError('the raid hold is not combined with GUARD_HOLD_ALTITUDE_M')
    if not GUARD_STATION:
        raise ValueError('the raid hold requires the L1 guard station')
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return action, dict(record, reason='pitch action is not a pitch angle')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    altitude = -float(mine[0].p[2])
    l1_record = decision.get('l1')
    if l1_record is None or str(l1_record.get('reason')).startswith('invalid'):
        guard = None
    else:
        guard = l1_record.get('guard')
    got = g2.decide_hold(own_name, record['nn_pitch'], guard, own_mws, altitude, [float(x) for x in agent.pitchTable])
    record.update(got, guard=guard, altitude=altitude)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['pitch'] = got['applied_pitch']
    return copied, record


def _own_missiles(agent, my_obs):
    """PD：自機の誘導弾。R0のAgentが friend_missile に使う値と同じ計算で、生きている発射済みの弾の (飛翔時間, 推定目標の位置〈自チーム座標〉)、
    発射済みの数、搭載の数を返す。"""
    from ASRCAISim1.core import Time, Track3D   # the same native classes the R0 Agent uses for friend_missile (imported only when PD is on)
    if not my_obs.contains_p('/weapon/missiles'):
        raise ValueError('own missiles missing')
    now = agent.manager.getTime()
    crs = agent.getLocalCRS()
    missiles = []
    launched = 0
    total = 0
    for m in my_obs.at_p('/weapon/missiles'):
        total += 1
        if not bool(m.at('isAlive')()):
            # PD2: a missile whose flight has ended is killed, and Asset::kill leaves only fullName, isAlive (false) and spec in its observables
            # (no hasLaunched, launchedT or target). Read isAlive first, as the R0 Agent does for friend_missile, and count it as launched.
            launched += 1
            continue
        if not bool(m.at('hasLaunched')()):
            continue
        launched += 1
        flight_time = float(now - Time(m.at('launchedT')))
        track = Track3D(m.at('target')).transformTo(crs).extrapolateTo(now)
        p = tuple(float(x) for x in agent.teamOrigin.relPtoB(track.pos()))
        if not math.isfinite(flight_time) or len(p) != 3 or not all(math.isfinite(x) for x in p):
            raise ValueError('non-finite own missile')
        missiles.append((flight_time, p))
    return missiles, launched, total


def _turn_changed(decision):
    """PD：この行の turn をほかの規則（S1・P1/D2・L1/L2）が変えたか。どれかが変えていれば True、どれかの記録が invalid なら None（不明）。"""
    if decision.get('intervenes'):
        return True
    unknown = False
    for key in ('p1', 'l1'):
        record = decision.get(key)
        if record is None:
            continue
        if str(record.get('reason')).startswith('invalid'):
            unknown = True
        elif record.get('applied'):
            return True
    return None if unknown else False


def _drag(agent, snapshot, decision, action, my_motion, my_obs):
    """PD：支援機が自機の弾を撃ってから15秒以下のあいだ、ほかの規則が turn を変えておらず自機MWSが無いなら、turn を、いちばん新しい
    自機の弾の推定目標から真後ろへ離れる方位へ向ける。target ほかは変えない。機体基準への変換と turn 表の選択はP1・L1と同じ。"""
    record = dict(applied=False, nn_turn=int(action['turn']), applied_turn=int(action['turn']), flight_time=None, target_p=None, bearing=None,
                  reason=None, missiles=None, launched=None, total=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    me = [f for f in friends if f.name == own_name]
    if len(me) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    missiles, launched, total = _own_missiles(agent, my_obs)
    record.update(missiles=[[ft, list(p)] for ft, p in missiles], launched=launched, total=total)
    strikers = decision.get('strikers')
    got = pd.decide(own_name, me[0].p, missiles, None if strikers is None else list(strikers), _turn_changed(decision), own_mws)
    record.update(got)
    if not got['applied']:
        return action, record
    if not agent.dstAz_relative:
        raise ValueError('PD requires the frozen R0 body-relative action contract')
    bearing = got['bearing']
    parent_direction = agent.teamOrigin.relBtoP([math.cos(bearing), math.sin(bearing), 0.])
    body_direction = my_motion.dirPtoH(parent_direction, [0., 0., 0.], 'FSD', False)
    if not all(math.isfinite(float(x)) for x in body_direction) or math.hypot(float(body_direction[0]), float(body_direction[1])) <= 1e-9:
        raise ValueError('invalid native body direction')
    relative = math.atan2(float(body_direction[1]), float(body_direction[0]))
    selected = nearest_turn(agent.turnTable, relative, int(action['turn']))
    record.update(body_relative_bearing=relative, applied_turn=selected)
    copied = dict(action)
    copied['turn'] = selected
    return copied, record


def _range_cap(agent, snapshot, action):
    """RC：ほかの規則の後の target が相手護衛と識別できない航跡で、その高度が8,000m未満なら、射撃閾値を .3 以下にする（rc_reference.decide）。
    target・turn・pitch・射撃間隔は変えない。"""
    record = dict(applied=False, nn_threshold=int(action['shotThreshold']), applied_threshold=int(action['shotThreshold']), target=int(action['target']),
                  altitude=None, escort_track=None, reason=None)
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if not agent.use_Rmax_fire:
        return action, dict(record, reason='shot threshold not used')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    if len(agent.lastTrackInfo) != len(enemies):
        raise ValueError('track cache mismatch')
    got = rc.decide(record['target'], record['nn_threshold'], enemies, int(agent.maxEnemyNum), [float(x) for x in agent.shotThresholdTable], is_escort_track)
    record.update(got)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['shotThreshold'] = got['applied_threshold']
    return copied, record


def _evasion_nose(agent, action, my_motion, my_mws):
    """EV1：自機MWSが作動している行で、誘導弾が機首の±45°以内から来たなら、回避のずらしを機首側へ45°寄せた番号にする。turn だけを変える。"""
    before = int(action['turn'])
    record = dict(applied=False, nn_turn=before, applied_turn=before, away=None, tracks=None, reason=None)
    if not my_mws:
        return action, dict(record, tracks=0, reason='no own MWS')
    if not agent.use_override_evasion:
        raise ValueError('EV1 requires the frozen R0 evasion override')
    directions = []
    for track in my_mws:
        d = track.dir()
        directions.append([float(d[0]), float(d[1]), float(d[2])])
    got = ev1.decide(directions, float(my_motion.getAZ()), before, [float(x) for x in agent.evasion_turnTable])
    record.update(applied=got['applied'], applied_turn=got['applied_turn'], away=got['away'], tracks=got['tracks'], reason=got['reason'])
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['turn'] = got['applied_turn']
    return copied, record


def _gated(decision):
    """HR：この行の gate（decision['hr'] の gated が True のときだけ）。"""
    record = decision.get('hr')
    return record is not None and record.get('gated') is True


def _raid_gate(hg_record):
    """HR：この行の gate（hr_reference.gate）。失敗したら gate でない扱いにして invalid を記録する。"""
    try:
        if not RAID_GUARD:
            raise ValueError('the raid striker rule requires the raid trigger')
        return hr.gate(hg_record, RAID_STRIKER_DEADLINE_S)
    except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
        return dict(gated=False, trigger_time=None, deadline=RAID_STRIKER_DEADLINE_S, reason='invalid: '+str(error))


def _raid_striker_hold(agent, snapshot, decision, action):
    """HR(a)：gate の行だけ、S1 が介入している突破役（STRIKE・SEARCH）の pitch を高度12,000m保持の指令にする（S3(a) と同じ s3_reference.decide_hold）。
    turn・target・射撃設定は変えない。"""
    record = dict(applied=False, nn_pitch=int(action['pitch']), applied_pitch=int(action['pitch']), altitude=None, command_deg=None, reason=None)
    if STRIKER_HOLD_ALTITUDE_M is not None or ESCORT_RANGE_BY_ALTITUDE:
        raise ValueError('the raid striker rule is not combined with S3')
    if not _gated(decision):
        return action, dict(record, reason='not gated')
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        return action, dict(record, reason='pitch action is not a pitch angle')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    altitude = -float(mine[0].p[2])
    strikers = decision.get('strikers')
    got = s3.decide_hold(own_name, record['nn_pitch'], None if strikers is None else list(strikers), decision.get('mode'), decision.get('intervenes'),
                         altitude, [float(x) for x in agent.pitchTable])
    if got['applied'] and RAID_STRIKER_CLIMB_DELAY_S is not None and not hr.climb_ready(decision.get('hr'), t, RAID_STRIKER_CLIMB_DELAY_S):
        # LCD: before the trigger time + the climb delay, the striker does not climb yet (the pitch is kept).
        record.update(altitude=altitude, reason='climb delay')
        return action, record
    record.update(got, altitude=altitude)
    if not got['applied']:
        return action, record
    copied = dict(action)
    copied['pitch'] = got['applied_pitch']
    return copied, record


def _sprint(agent, snapshot, decision, action, my_motion):
    """SPR：HR(a) の後。2つ目の S1 の突破役（順位の上から spr.STRIKERS 機）で S1 が介入している働く行だけ、turn を会合点の方位＋避ける角度へ、pitch を高度12,000m保持に。"""
    in_turn, in_pitch = int(action['turn']), int(action['pitch'])
    record = dict(applied=False, phase=None, strikers=None, mode=None, intervenes=None, role=None, target=None, bearing=None, target_distance=None,
                  offset_deg=None, threats=None, min_cpa=None, cpa_by_offset=None, avoid_reason=None, body_relative_bearing=None,
                  in_turn=in_turn, applied_turn=in_turn, in_pitch=in_pitch, applied_pitch=in_pitch, altitude=None, delay=None, command_deg=None, reason=None)
    if not (RAID_GUARD and RAID_STRIKER):
        raise ValueError('the sprint rule requires the raid trigger and the raid striker rule')
    if STRIKER_HOLD_ALTITUDE_M is not None or ESCORT_RANGE_BY_ALTITUDE:
        raise ValueError('the sprint rule is not combined with S3')
    if snapshot is None:
        return action, dict(record, reason='no legal snapshot')
    t, own_name, friends, escort, enemies, own_mws = snapshot
    # The second S1 switch is advanced on every row of this fighter (its escort memory sees every legal row, like the first one).
    second = agent._spr_switch.step(*snapshot)
    record.update(strikers=None if second['strikers'] is None else list(second['strikers']), mode=second['mode'], intervenes=second['intervenes'])
    phase = spr.active_phase(float(t), _gated(decision))
    record['phase'] = phase
    if phase is None:
        return action, dict(record, reason='inactive')
    if second['strikers'] is None or own_name not in second['strikers']:
        return action, dict(record, reason='not a sprint striker')
    first = decision.get('strikers')
    role = 'primary' if first is not None and own_name in first else 'second'
    record['role'] = role
    if second['intervenes'] is not True or second['mode'] not in s3.INTERVENING_MODES:
        return action, dict(record, reason='S1 not intervening')
    if role == 'second':
        if (decision.get('l1') or {}).get('guard') == own_name:
            return action, dict(record, reason='guard')
        for key in ('p1', 'l1', 'pd'):
            if (decision.get(key) or {}).get('applied'):
                return action, dict(record, reason='another turn rule: ' + key)
    if getattr(agent, 'no_vertical_maneuver', False) or getattr(agent, 'use_altitude_command', False):
        raise ValueError('pitch action is not a pitch angle')
    if not agent.dstAz_relative:
        raise ValueError('SPR requires the frozen R0 body-relative action contract')
    mine = [f for f in friends if f.name == own_name]
    if len(mine) != 1:
        raise ValueError('own fighter not unique in the friendly list')
    own = mine[0]
    altitude = -float(own.p[2])
    target = tuple(float(x) for x in second['target'])
    distance = math.hypot(target[0] - own.p[0], target[1] - own.p[1])
    threats = spr.threat_tracks(own.p, enemies, is_escort_track)
    avoid = spr.choose_offset(own.p, own.v, float(second['bearing']), distance, threats)
    bearing = float(second['bearing']) + math.radians(avoid['offset_deg'])
    parent_direction = agent.teamOrigin.relBtoP([math.cos(bearing), math.sin(bearing), 0.])
    body_direction = my_motion.dirPtoH(parent_direction, [0., 0., 0.], 'FSD', False)
    if not all(math.isfinite(float(x)) for x in body_direction) or math.hypot(float(body_direction[0]), float(body_direction[1])) <= 1e-9:
        raise ValueError('invalid native body direction')
    relative = math.atan2(float(body_direction[1]), float(body_direction[0]))
    selected = nearest_turn(agent.turnTable, relative, in_turn)
    delay = phase == 'race' and RAID_STRIKER_CLIMB_DELAY_S is not None and not hr.climb_ready(decision.get('hr'), float(t), RAID_STRIKER_CLIMB_DELAY_S)
    hold = s3.decide_hold(own_name, in_pitch, list(second['strikers']), second['mode'], second['intervenes'], altitude, [float(x) for x in agent.pitchTable])
    pitch = in_pitch
    if hold['applied'] and not (delay and altitude < spr.HIGH_M):
        pitch = int(hold['applied_pitch'])
    record.update(target=list(target), bearing=float(second['bearing']), target_distance=distance, offset_deg=avoid['offset_deg'], threats=len(threats),
                  min_cpa=avoid['min_cpa'], cpa_by_offset=avoid['cpa_by_offset'], avoid_reason=avoid['reason'], body_relative_bearing=relative,
                  applied_turn=selected, applied_pitch=pitch, altitude=altitude, delay=delay, command_deg=hold['command_deg'],
                  applied=selected != in_turn or pitch != in_pitch, reason='sprint')
    if not record['applied']:
        return action, record
    copied = dict(action)
    copied['turn'] = selected
    copied['pitch'] = pitch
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
    if INCOMING_RETARGET and 'target' in action:
        # P1: after S1, for support fighters. Any failure leaves the S1a action unchanged.
        before = result
        try:
            result, record = _engage(agent, snapshot, decision, result, my_motion)
            decision['p1'] = record
            if record['applied']:
                decision['applied_turn'] = record['applied_turn']
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['p1'] = dict(applied=False, nn_target=int(before['target']), applied_target=int(before['target']), track_index=None,
                                  bearing=None, reason='invalid: '+str(error), nn_turn=int(before['turn']), applied_turn=int(before['turn']))
    if AMMO_RESERVE and 'target' in action:
        # W1: after S1 and P1, for strikers only. Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _reserve(agent, snapshot, decision, result)
            decision['w1'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['w1'] = dict(applied=False, nn_target=int(before['target']), applied_target=int(before['target']), ammo=None,
                                  escort_track=None, reason='invalid: '+str(error))
    if SUPPORT_AMMO_RESERVE and 'target' in action:
        # W2: after S1, P1/D2 and W1, for support fighters only. Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _support_reserve(agent, snapshot, decision, result)
            decision['w2'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['w2'] = dict(applied=False, nn_target=int(before['target']), applied_target=int(before['target']), ammo=None,
                                  escort_track=None, incoming_track=None, reason='invalid: '+str(error))
    if SUPPORT_CLOSING_DISCIPLINE and 'target' in action:
        # Q1: after S1, P1/D2, W1 and W2, for support fighters only. Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _support_closing(agent, snapshot, decision, result)
            decision['q1'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['q1'] = dict(applied=False, nn_target=int(before['target']), applied_target=int(before['target']), closing=None,
                                  escort_track=None, reason='invalid: '+str(error))
    if RAID_GUARD and RAID_STRIKER:
        # HR: the raid trigger is advanced here (after S1, P1/D2, W1, W2 and Q1, before E1), because the HR gate of E1 needs it. The trigger depends only on
        # the legal tracks and the elapsed time, which no step in between changes, so the HG records and actions are the same as at the HG position below.
        decision['hg'] = _raid_trigger(agent, snapshot)
        decision['hr'] = _raid_gate(decision['hg'])
    if ESCORT_RANGE_HOLD and 'target' in action:
        # E1: after S1, P1/D2, W1, W2 and Q1, for every fighter (target only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _escort_range(agent, snapshot, decision, result)
            decision['e1'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['e1'] = dict(applied=False, nn_target=int(before['target']), applied_target=int(before['target']), range=None,
                                  escort_track=None, reason='invalid: '+str(error))
            if ESCORT_RANGE_BY_ALTITUDE:
                decision['e1'].update(altitude=None, limit=None)
            elif ESCORT_RANGE_M is not None:
                decision['e1'].update(limit=None)
                if RAID_STRIKER:
                    decision['e1'].update(altitude=None)
    if STRIKER_CLOSING_DISCIPLINE and 'target' in action:
        # Q2: after S1, P1/D2, W1, W2, Q1 and E1, for strikers only (target only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _striker_closing(agent, snapshot, decision, result)
            decision['q2'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['q2'] = dict(applied=False, nn_target=int(before['target']), applied_target=int(before['target']), closing=None,
                                  escort_track=None, reason='invalid: '+str(error))
    if RAID_GUARD and not RAID_STRIKER:
        # HG: after S1, P1/D2, W1, W2, Q1, E1 and Q2 (before L1/L2), the raid trigger of this fighter is advanced on every row (the action is unchanged here).
        decision['hg'] = _raid_trigger(agent, snapshot)
    if GUARD_STATION and 'turn' in action:
        # L1: after S1, P1/D2, W1, W2 and Q1, for the guard only (turn only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _guard_station(agent, snapshot, decision, result, my_motion)
            decision['l1'] = record
            if record['applied']:
                decision['applied_turn'] = record['applied_turn']
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['l1'] = dict(applied=False, guard=None, station=None, distance=None, armed_supports=None, bearing=None, reason='invalid: '+str(error),
                                  nn_turn=int(before['turn']), applied_turn=int(before['turn']))
        if GUARD_AFTER_S is not None:
            # L2: whether the guard rule was evaluated at this time (the legal elapsed time of the snapshot).
            decision['l2'] = dict(switch_time=float(GUARD_AFTER_S), active=snapshot is not None and float(snapshot[0]) >= float(GUARD_AFTER_S))
    if RAID_GUARD and 'pitch' in action and bool(decision['hg']['active']):
        # HG hold: after L1/L2, only on rows where the raid trigger is active, for the L1 guard only (pitch only, the G2H rule). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _raid_hold(agent, snapshot, decision, result)
            decision['g2'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['g2'] = dict(applied=False, nn_pitch=int(before['pitch']), applied_pitch=int(before['pitch']), guard=None, altitude=None,
                                  command_deg=None, reason='invalid: '+str(error))
    if POST_LAUNCH_DRAG and 'turn' in action:
        # PD: after S1, P1/D2, W1, W2, Q1, E1, Q2 and L1/L2, for support fighters only (turn only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _drag(agent, snapshot, decision, result, my_motion, my_obs)
            decision['pd'] = record
            if record['applied']:
                decision['applied_turn'] = record['applied_turn']
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError, ImportError) as error:
            result = before
            decision['pd'] = dict(applied=False, nn_turn=int(before['turn']), applied_turn=int(before['turn']), flight_time=None, target_p=None,
                                  bearing=None, reason='invalid: '+str(error), missiles=None, launched=None, total=None)
    if RAID_STRIKER and 'pitch' in action:
        # HR(a): after S1, P1/D2, W1, W2, Q1, E1, Q2, L1/L2, the HG hold and PD, on gated rows only, for the intervening striker only (pitch only, the S3(a) rule).
        # Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _raid_striker_hold(agent, snapshot, decision, result)
            decision['hr_hold'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['hr_hold'] = dict(applied=False, nn_pitch=int(before['pitch']), applied_pitch=int(before['pitch']), altitude=None,
                                       command_deg=None, reason='invalid: '+str(error))
    if SPRINT and 'turn' in action and 'pitch' in action:
        # SPR: after HR(a) (before S3(a) and RC), for the sprint strikers only (turn and pitch). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _sprint(agent, snapshot, decision, result, my_motion)
            decision['spr'] = record
            if record['applied']:
                decision['applied_turn'] = record['applied_turn']
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['spr'] = dict(applied=False, phase=None, strikers=None, mode=None, intervenes=None, role=None, target=None, bearing=None,
                                   target_distance=None, offset_deg=None, threats=None, min_cpa=None, cpa_by_offset=None, avoid_reason=None,
                                   body_relative_bearing=None, in_turn=int(before['turn']), applied_turn=int(before['turn']), in_pitch=int(before['pitch']),
                                   applied_pitch=int(before['pitch']), altitude=None, delay=None, command_deg=None, reason='invalid: '+str(error))
    if STRIKER_HOLD_ALTITUDE_M is not None and 'pitch' in action:
        # S3(a): after S1, P1/D2, W1, W2, Q1, E1, Q2 and L1/L2, for the intervening striker only (pitch only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _striker_hold(agent, snapshot, decision, result)
            decision['s3'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['s3'] = dict(applied=False, nn_pitch=int(before['pitch']), applied_pitch=int(before['pitch']), altitude=None,
                                  command_deg=None, reason='invalid: '+str(error))
    if STRIKER_THREAT_DESCENT and 'pitch' in action:
        # T1: after S3(a) (before G2H), only on rows where S3(a) applied (pitch only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _threat_descent(agent, snapshot, decision, result)
            decision['t1'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['t1'] = dict(applied=False, s3_pitch=int(before['pitch']), applied_pitch=int(before['pitch']), threats=None, nearest_range=None,
                                  nearest_altitude=None, altitude=None, command_deg=None, reason='invalid: '+str(error))
    if GUARD_HOLD_ALTITUDE_M is not None and 'pitch' in action:
        # G2H: after S1, P1/D2, W1, W2, Q1, E1, Q2, L1/L2 and S3(a), for the L1 guard only (pitch only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _guard_hold(agent, snapshot, decision, result)
            decision['g2'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['g2'] = dict(applied=False, nn_pitch=int(before['pitch']), applied_pitch=int(before['pitch']), guard=None, altitude=None,
                                  command_deg=None, reason='invalid: '+str(error))
    if SUPPORT_ALTITUDE_HOLD and 'pitch' in action:
        # N1: after S1, P1/D2 and W1, for support fighters only. Any failure leaves the D2 action unchanged.
        before = result
        try:
            result, record = _hold(agent, snapshot, decision, result)
            decision['n1'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['n1'] = dict(applied=False, nn_pitch=int(before['pitch']), applied_pitch=int(before['pitch']), altitude=None,
                                  command_deg=None, reason='invalid: '+str(error))
    if EVASION_TOWARD_NOSE and 'turn' in action:
        # EV1: last, only on rows where the own MWS is active (turn only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _evasion_nose(agent, result, my_motion, my_mws)
            decision['ev1'] = record
            if record['applied']:
                decision['applied_turn'] = record['applied_turn']
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['ev1'] = dict(applied=False, nn_turn=int(before['turn']), applied_turn=int(before['turn']), away=None, tracks=None,
                                   reason='invalid: '+str(error))
    if SHOT_RANGE_CAP and 'shotThreshold' in action and 'target' in action:
        # RC: last, on the final target after every target rule (shot threshold only). Any failure leaves the previous action unchanged.
        before = result
        try:
            result, record = _range_cap(agent, snapshot, result)
            decision['rc'] = record
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
            result = before
            decision['rc'] = dict(applied=False, nn_threshold=int(before['shotThreshold']), applied_threshold=int(before['shotThreshold']),
                                  target=int(before['target']), altitude=None, escort_track=None, reason='invalid: '+str(error))
    if EVASION_FAST:
        # EVF: remember what the control-time evasion needs (the action and decision are unchanged)
        _evf_remember(agent, own_name, action, result, my_mws)
    return result


def _evf_remember(agent, own_name, action, result, my_mws):
    """EVF：deploy の行ごとに、その機体の control が使う値を残す（行動・判断は変えない）。失敗したらその機体の値を消す（control は変えない）。
    回避した行（自機MWSあり）は deploy が使った turn・pitch、回避していない行は NN の pitch だけ（turn は自機MWSが作動した最初の control の行で決める）。"""
    memory = getattr(agent, '_evf_memory', None)
    if memory is None:
        memory = agent._evf_memory = {}
    try:
        had = bool(my_mws)
        memory[own_name] = dict(t=float(agent.manager.getElapsedTime()), mws=had, nn_turn=int(action['turn']), nn_pitch=int(action['pitch']),
                                turn=int(result['turn']) if had else None, pitch=int(result['pitch']) if had else int(action['pitch']), early_t=None)
    except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError):
        memory.pop(own_name, None)


def _evf_one(agent, p_idx, name, mws, memory):
    """EVF：1機の control の行。戻り値は記録（applied なら actionInfo.dstDir を置き換え済み）。"""
    now = float(agent.manager.getElapsedTime())
    directions = []
    for track in mws:
        d = track.dir()
        directions.append([float(d[0]), float(d[1]), float(d[2])])
    yaw = float(agent.ourMotion[p_idx].getAZ())
    out = dict(t=now, tracks=len(directions), directions=directions, body_yaw=yaw, memory=None if memory is None else dict(memory),
               turn=None, pitch=None, ev1=None, dst_dir=None, before_dir=None, away_azimuth=None)
    if memory is None:
        return dict(out, kind='no_deploy', reason='no deploy memory')
    if not agent.use_override_evasion or agent.use_altitude_command:
        raise ValueError('EVF requires the frozen R0 evasion override and pitch-table contract')
    table = [float(x) for x in agent.evasion_turnTable]
    pitch_table = [float(x) for x in agent.pitchTable]
    vertical = not agent.no_vertical_maneuver
    if now == memory['t']:
        # deploy と同じ時刻：deploy が同じ自機MWSで回避の向きを計算済み。記録のために同じ式で計算するだけで、変えない
        if not memory['mws']:
            return dict(out, kind='deploy_tick_mismatch', reason='deploy saw no own MWS at this time')
        got = evf.evasion_direction(directions, memory['turn'], memory['pitch'], table, pitch_table, vertical)
        return dict(out, kind='deploy_tick', turn=memory['turn'], pitch=memory['pitch'], dst_dir=None if got is None else got['dst_dir'],
                    away_azimuth=None if got is None else got['away_azimuth'], reason='deploy tick: deploy already set the evasion direction')
    if memory['mws']:
        kind, turn = 'update', memory['turn']
    elif memory['turn'] is None:
        kind, turn = 'early_first', memory['nn_turn']
        if EVASION_TOWARD_NOSE:
            got = ev1.decide(directions, yaw, turn, table)
            out['ev1'] = dict(applied=got['applied'], applied_turn=got['applied_turn'], away=got['away'], reason=got['reason'])
            turn = got['applied_turn']
    else:
        kind, turn = 'early_cont', memory['turn']
    got = evf.evasion_direction(directions, turn, memory['pitch'], table, pitch_table, vertical)
    if got is None:
        return dict(out, kind=kind, turn=turn, pitch=memory['pitch'], reason='degenerate MWS direction')
    info = agent.actionInfos[name]
    before = [float(x) for x in info.dstDir]
    new = info.dstDir.copy()
    for i in range(3):
        new[i] = got['dst_dir'][i]
    info.dstDir = new
    if kind == 'early_first':
        memory['turn'] = turn
        memory['early_t'] = now
    return dict(out, kind=kind, applied=True, turn=turn, pitch=memory['pitch'], dst_dir=got['dst_dir'], before_dir=before,
                away_azimuth=got['away_azimuth'], reason='evasion direction recomputed from the current own MWS')


def control_evasion(agent):
    """EVF：Agent の control の観測の更新（extractEnemyMissileObservables）の直後に1回呼ぶ。自機MWSが作動している機体だけ、
    回避の向き（actionInfo.dstDir）を最新の自機MWSの航跡で計算し直す。そのあとの戦域逸脱の補正・高度の補正は control がそのまま行う。
    どの失敗でも、その機体の dstDir は変えない（記録の reason に invalid）。旗 off なら何もしない。"""
    if not EVASION_FAST:
        return
    records = []
    agent._evf_records = records
    try:
        memory_all = getattr(agent, '_evf_memory', None) or {}
        parents = list(agent.parents.values())
    except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError) as error:
        records.append(dict(parent=None, t=None, kind='invalid', applied=False, reason='invalid: ' + str(error)))
        return
    for p_idx, parent in enumerate(parents):
        record = dict(parent=None, t=None, kind=None, applied=False, reason=None)
        try:
            if not parent.isAlive():
                continue
            name = parent.getFullName()
            record['parent'] = name
            mws = agent.mws[p_idx]
            if not mws:
                continue
            record.update(_evf_one(agent, p_idx, name, mws, memory_all.get(name)))
        except (KeyError, IndexError, ValueError, TypeError, OverflowError, AttributeError, RuntimeError, ZeroDivisionError) as error:
            record.update(kind='invalid', applied=False, reason='invalid: ' + str(error))
        records.append(record)
