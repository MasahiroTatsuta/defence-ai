"""HG（速攻型の相手を見たら、守り役を早めに高く置く）の引き金の純粋な判定。mathのみ。設計: experiments/2026-12-08_hg-design/design.md 1章。
引き金は試合ごとに一度だけ立つ（立ったら試合の終わりまで働く）。次の2つが、試合の経過時刻 DEADLINE_S（300秒）以下のうちにそろった行から働く。
 (a) 高い速い航跡：相手護衛と識別されない航跡（s1_reference.is_escort_track でない）で、高度（自チーム座標の −z）が HIGH_ALTITUDE_M 以上、
     速さ（速度の3成分の大きさ）が HIGH_SPEED_MPS 以上のものが1つ以上ある行が、これまでにあった。
 (b) 低い航跡：相手護衛と識別されない航跡で、高度が LOW_ALTITUDE_M 未満のものが、同じ行に LOW_COUNT 以上ある行が、これまでにあった。
(a)・(b) は別の行でもよい（それぞれ最初の時刻を覚える）。両方がそろった行の時刻が DEADLINE_S 以下なら、その行から働く。
DEADLINE_S を過ぎてからそろっても働かない。値が有限でない航跡は数えない。
入力は行ごとの試合の経過時刻と、合法の航跡（自チーム座標の位置・速度、Agent の lastTrackInfo と同じ）だけ。IRSTの元の順序・内部オブジェクトは使わない。
働いている間、adapter は L1 の守り（l1_reference）を L2 の切り替え時刻（630秒）を待たずに評価し、守り役の pitch を g2_reference の高度保持にする。"""
import math

HIGH_ALTITUDE_M = 10500.0   # 高い航跡の高度の下限（ちょうどを含む）
HIGH_SPEED_MPS = 400.0      # 速い航跡の速さの下限（ちょうどを含む）
LOW_ALTITUDE_M = 6000.0     # 低い航跡の高度の上限（ちょうどは含まない）
LOW_COUNT = 2               # 同じ行の低い航跡の数の下限
DEADLINE_S = 300.0          # この時刻（ちょうどを含む）までにそろったときだけ働く
FIELDS = ('active', 'trigger_time', 'high_time', 'low_time', 'high', 'low')


def _finite(values):
    return all(math.isfinite(float(x)) for x in values)


def counts(enemies, is_escort):
    """(高い速い航跡の数, 低い航跡の数)。enemies：[(p, v), ...]（自チーム座標）。is_escort(p, v)：相手護衛と識別されるか。"""
    high = low = 0
    for p, v in enemies:
        if len(p) != 3 or len(v) != 3:
            raise ValueError('non-3D track')
        if not _finite(p) or not _finite(v):
            continue
        if is_escort(p, v):
            continue
        altitude = -float(p[2])
        speed = math.sqrt(sum(float(x) * float(x) for x in v))
        if altitude >= HIGH_ALTITUDE_M and speed >= HIGH_SPEED_MPS:
            high += 1
        elif altitude < LOW_ALTITUDE_M:
            low += 1
    return high, low


def initial():
    """試合の始めの状態。"""
    return dict(high_time=None, low_time=None, trigger_time=None, last_t=None)


def step(state, t, enemies, is_escort):
    """1行ぶん進める。戻り値 (新しい状態, この行の記録 dict(active, trigger_time, high_time, low_time, high, low))。
    state は変えない。t は試合の経過時刻（秒、前の行より小さくてはならない）。"""
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) or t < 0:
        raise ValueError('invalid elapsed time')
    t = float(t)
    if state['last_t'] is not None and t < state['last_t']:
        raise ValueError('elapsed time went backwards')
    high, low = counts(enemies, is_escort)
    new = dict(state, last_t=t)
    if new['trigger_time'] is None:
        if new['high_time'] is None and high >= 1:
            new['high_time'] = t
        if new['low_time'] is None and low >= LOW_COUNT:
            new['low_time'] = t
        if new['high_time'] is not None and new['low_time'] is not None and t <= DEADLINE_S:
            new['trigger_time'] = t
    record = dict(active=new['trigger_time'] is not None, trigger_time=new['trigger_time'], high_time=new['high_time'],
                  low_time=new['low_time'], high=high, low=low)
    return new, record
