"""S2（突破役の高度保持・相手護衛への射撃）の純粋な判断参照。stdlibのみ。
入力は自機の高度、行動表の数値、自機の航跡の位置・速度、S1の予測位置、時刻だけ。
相手護衛の真値・航跡ID・IRST元順序・内部オブジェクトは使わない。設計: experiments/2026-11-16_s2-design/design.md"""
import math

PARAMS=dict(
    # 高度保持：選べる目標高度（腕ごとに1つ）と、偏差の区切り、指令ピッチ角（度、上昇が正）
    hold_altitudes_m=(9000.,12000.),band_small_m=250.,band_large_m=1500.,pitch_small_deg=5.,pitch_large_deg=10.,
    # 相手護衛への射撃：NNが選べる上限と同じ射程条件、差し替えの最小間隔
    forced_shot_rnorm_max=.5,forced_shot_min_gap_s=20.,
    table_tolerance=1e-9)


def pitch_command_deg(altitude_m,hold_altitude_m):
    """目標ピッチ角（度）。e=目標高度−高度。高度が非有限、または目標高度が設計の値でなければNone。"""
    P=PARAMS
    if not math.isfinite(altitude_m) or hold_altitude_m not in P['hold_altitudes_m']:return None
    e=hold_altitude_m-altitude_m
    if e>P['band_large_m']:return P['pitch_large_deg']
    if e>P['band_small_m']:return P['pitch_small_deg']
    if e>=-P['band_small_m']:return 0.
    if e>=-P['band_large_m']:return -P['pitch_small_deg']
    return -P['pitch_large_deg']


def pitch_index(pitch_table_rad,altitude_m,hold_altitude_m):
    """pitchTable（ラジアン）の中で指令値と一致する番号。一意に無ければNone（pitchを変えない）。"""
    command=pitch_command_deg(altitude_m,hold_altitude_m)
    if command is None:return None
    want=math.radians(command)
    hits=[i for i,value in enumerate(pitch_table_rad) if math.isfinite(value) and abs(value-want)<=PARAMS['table_tolerance']]
    return hits[0] if len(hits)==1 else None


def escort_track_index(tracks,predicted_xy,is_escort_track):
    """tracks=[(位置3D,速度3D)]（自チーム系）。護衛判定を通る航跡の番号。複数なら予測位置に最も近いもの。
    並び順には依存しない（距離・位置・速度の値だけで選ぶ）。無ければNone。"""
    best=None
    for i,(p,v) in enumerate(tracks):
        if not all(math.isfinite(x) for x in (*p,*v)) or not is_escort_track(p,v):continue
        key=(math.hypot(p[0]-predicted_xy[0],p[1]-predicted_xy[1]),tuple(p),tuple(v))
        if best is None or key<best[0]:best=(key,i)
    return None if best is None else best[1]


def gap_allows(t,last_forced_t):
    """(d) 前回の差し替えから最小間隔以上たっているか。初回は無条件。"""
    return last_forced_t is None or t-last_forced_t>=PARAMS['forced_shot_min_gap_s']


def shot_indices(interval_table,threshold_table):
    """(shotIntervalの最小の番号, shotThresholdの最大の番号)。表の最大が0.5でなければNone（差し替えない）。"""
    if len(interval_table)==0 or len(threshold_table)==0:return None
    if not all(math.isfinite(x) for x in (*interval_table,*threshold_table)):return None
    top=max(threshold_table)
    if abs(top-PARAMS['forced_shot_rnorm_max'])>PARAMS['table_tolerance']:return None
    return min(range(len(interval_table)),key=lambda i:(interval_table[i],i)),max(range(len(threshold_table)),key=lambda i:(threshold_table[i],-i))


def rnorm_allows(rnorm):
    return math.isfinite(rnorm) and rnorm<=PARAMS['forced_shot_rnorm_max']
