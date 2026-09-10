#!/usr/bin/env python
"""1試合の observation ログから戦況図を描く。

`replay.py` の動画は目で見るには良いが、
    - 生成に xvfb などの準備が要る
    - 数値として読み取れない
    - コーディングエージェントが直接読めない
という難点がある。Observation には自機の位置・高度と、彼機の相対方位/距離が入っている
ので、そこから戦況を再構成して PNG にする方が扱いやすい。

    python kaggle_nb/plot_match.py --log results/0/log_0.json --out match.png

描くもの:
    左上 : 上から見た軌跡（陣営座標系。+x が敵陣方向、原点が戦域中心）
    右上 : 高度の推移
    左下 : 自機と「推定した敵護衛対象機」「最寄りの彼機」との距離の推移
    右下 : 射撃要求と被弾警報のタイミング

**機体の識別は Observation の own[8]（編隊内番号）で行う。** ログの `data` のキーは
生存機だけに毎ステップ振り直されるので、キーの番号では追跡できない。
"""
import argparse
import json
import math
import os
import sys
import warnings

import numpy as np

# matplotlib は図を描くときだけの任意依存。**何があっても数値サマリの出力を止めない。**
# 2026-09-11 にここで2回止まった:
#   1回目 ModuleNotFoundError … Kaggle 側の venv に matplotlib が無かった
#   2回目 ValueError          … Kaggle の Jupyter が MPLBACKEND を
#                               'module://matplotlib_inline.backend_inline' に設定して
#                               おり、そのモジュールが venv に無いため import 時に落ちた
# 対策として、import の前にバックエンドを Agg に固定し、例外は種類を問わず握りつぶす。
os.environ['MPLBACKEND'] = 'Agg'
try:
    import matplotlib
    matplotlib.use("Agg")
    warnings.filterwarnings('ignore', message='Glyph .* missing from font')
    import matplotlib.pyplot as plt
    HAS_MPL = True
except Exception as _e:   # noqa: BLE001  図が描けないだけで、数値サマリは出したい
    print(f'(matplotlib を使えません: {type(_e).__name__}: {_e})')
    HAS_MPL = False


IDX, X, Y, ALT = 8, 0, 1, 2
COLORS = {1: "#1f77b4", 2: "#ff7f0e", 3: "#2ca02c", 4: "#d62728"}


def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--log', default='./results/0/log_0.json')
    p.add_argument('--out', default='match.png')
    p.add_argument('--title', default=None)
    return p.parse_args()


def load(path):
    """機体番号 -> 時系列 の辞書に組み替える。"""
    with open(path, encoding='utf-8') as f:
        logs = json.load(f)
    obs_seq = logs['observations']
    act_seq = logs.get('actions') or []

    per = {}
    for snap in obs_seq:
        t = snap['ptime']
        for o in snap['data'].values():
            i = int(o['own'][IDX])
            d = per.setdefault(i, {'t': [], 'x': [], 'y': [], 'alt': [],
                                   'escD': [], 'eneD': [], 'threat': [],
                                   'escAz': [], 'eneAz': [],
                                   'rNorm': [], 'rNormE': []})
            d['t'].append(t)
            d['x'].append(o['own'][X])
            d['y'].append(o['own'][Y])
            d['alt'].append(o['own'][ALT])
            d['escD'].append(o['escorted'][2] if o['escorted'][0] > 0.5 else np.nan)
            # 正規化射程(RTail=0, RHead=1)。しきい値の較正に使う。
            d['rNorm'].append(o['enemy'][5] if len(o['enemy']) > 5 and o['enemy'][0] > 0.5
                              else np.nan)
            d['rNormE'].append(o['own'][11] if len(o['own']) > 11 and o['own'][11] < 1e2
                               else np.nan)
            d['eneD'].append(o['enemy'][2] if o['enemy'][0] > 0.5 else np.nan)
            d['escAz'].append(o['escorted'][1] if o['escorted'][0] > 0.5 else np.nan)
            d['eneAz'].append(o['enemy'][1] if o['enemy'][0] > 0.5 else np.nan)
            d['threat'].append(1.0 if o['threat'][0] > 0.5 else 0.0)

    # 射撃要求は action 側。obs と同じ順序で並んでいるので index を合わせる。
    fires = {}
    for si, snap in enumerate(act_seq):
        if si >= len(obs_seq):
            break
        obs_data = list(obs_seq[si]['data'].values())
        for ai, a in enumerate(snap['data'].values()):
            if ai >= len(obs_data):
                break
            i = int(obs_data[ai]['own'][IDX])
            if int(a.get('target', 0)) > 0:
                fires.setdefault(i, []).append(obs_seq[si]['ptime'])
    return per, fires


def enemy_xy(d, key_az, key_d):
    """自機位置＋相対方位/距離から彼機の推定位置を復元する。"""
    xs, ys = [], []
    for x, y, az, dist in zip(d['x'], d['y'], d[key_az], d[key_d]):
        if math.isnan(az) or math.isnan(dist):
            continue
        xs.append(x + dist * math.cos(math.radians(az)))
        ys.append(y + dist * math.sin(math.radians(az)))
    return xs, ys


def main():
    args = parse_args()
    if not os.path.exists(args.log):
        sys.exit(f'ERROR: {args.log} がありません')
    per, fires = load(args.log)
    if not per:
        sys.exit('ERROR: ログが空です')

    summarize(per, fires)

    if not HAS_MPL:
        print('\n(matplotlib が無いため図は描きません。数値サマリのみ)')
        return

    fig, axes = plt.subplots(2, 2, figsize=(15, 11))
    fig.suptitle(args.title or os.path.basename(args.log), fontsize=13)

    # ---- 上から見た軌跡 ----
    ax = axes[0][0]
    for i in sorted(per):
        d = per[i]
        c = COLORS.get(i, "gray")
        ax.plot(d['x'], d['y'], color=c, lw=1.4, label=f'#{i}')
        ax.plot(d['x'][0], d['y'][0], 'o', color=c, ms=7)          # 開始
        ax.plot(d['x'][-1], d['y'][-1], 'x', color=c, ms=11, mew=3)  # 消滅(撃墜)
        ex, ey = enemy_xy(d, 'escAz', 'escD')
        ax.scatter(ex, ey, s=5, color=c, alpha=0.25, marker='^')
    ax.axvline(0, color='k', lw=0.6, ls=':')
    ax.axhline(0, color='k', lw=0.6, ls=':')
    for v in (-150, 150):
        ax.axvline(v, color='r', lw=1.0, ls='--')
        ax.axhline(v, color='r', lw=1.0, ls='--')
    ax.set_title('Top view: trajectories  (o=start  x=destroyed  ^=estimated enemy Escorted)\n'
                 '+x = toward enemy.  red dashed = out-of-bounds (+/-150km)')
    ax.set_xlabel('toward enemy [km]')
    ax.set_ylabel('lateral [km]')
    ax.set_aspect('equal')
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    # ---- 高度 ----
    ax = axes[0][1]
    for i in sorted(per):
        ax.plot(per[i]['t'], per[i]['alt'], color=COLORS.get(i, "gray"), lw=1.3,
                label=f'#{i}')
    ax.set_title('Altitude')
    ax.set_xlabel('time [s]')
    ax.set_ylabel('altitude [km]')
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    # ---- 距離 ----
    ax = axes[1][0]
    for i in sorted(per):
        c = COLORS.get(i, "gray")
        ax.plot(per[i]['t'], per[i]['escD'], color=c, lw=1.3, label=f'#{i} -> Escorted')
        ax.plot(per[i]['t'], per[i]['eneD'], color=c, lw=0.9, ls=':', alpha=0.7)
    ax.axhline(80, color='g', lw=1.0, ls='--')
    ax.text(0, 82, 'fire threshold 80km', color='g', fontsize=8)
    ax.set_title('Range  (solid = estimated enemy Escorted,  dotted = nearest enemy)')
    ax.set_xlabel('time [s]')
    ax.set_ylabel('horizontal range [km]')
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)

    # ---- 射撃と被弾警報 ----
    ax = axes[1][1]
    for i in sorted(per):
        c = COLORS.get(i, "gray")
        d = per[i]
        thr = [t for t, v in zip(d['t'], d['threat']) if v > 0.5]
        ax.scatter(thr, [i - 0.15] * len(thr), s=14, color=c, marker='v',
                   label='missile warning' if i == 1 else None)
        f = fires.get(i, [])
        ax.scatter(f, [i + 0.15] * len(f), s=14, color=c, marker='^',
                   label='fire request' if i == 1 else None)
        ax.text(0, i + 0.32, f'#{i}: fire {len(f)} / warn {len(thr)}',
                fontsize=8, color=c)
    ax.set_title('Fire requests (^, upper)  and  Missile warnings (v, lower)')
    ax.set_xlabel('time [s]')
    ax.set_yticks(sorted(per))
    ax.set_ylabel('aircraft #')
    ax.grid(alpha=0.3, axis='x')

    plt.tight_layout()
    plt.savefig(args.out, dpi=110)
    print(f'\n[saved] {args.out}')


def summarize(per, fires):
    """数値サマリ。**判定に必要な情報はここに全部出す。**

    対話実行では出力ファイルを Kaggle API から回収できない（Save Version した版の
    出力しか返らない）ため、標準出力に出しておけばテキストとして持ち出せる。
    """
    print('\n--- 数値サマリ ---')
    xs = []
    for i in sorted(per):
        d = per[i]
        escD = [v for v in d['escD'] if not math.isnan(v)]
        xs.append(max(d['x']))
        print(f'  {i}号機: 生存 {d["t"][0]:.0f}〜{d["t"][-1]:.0f}s  '
              f'最終位置 x={d["x"][-1]:+.0f}km y={d["y"][-1]:+.0f}km alt={d["alt"][-1]:.1f}km  '
              f'到達した最前線 x={max(d["x"]):+.0f}km  '
              f'射撃{len(fires.get(i, []))}回  警報{int(sum(d["threat"]))}回  '
              f'護衛対象機まで最短{min(escD) if escD else float("nan"):.0f}km')
    # 勝ち筋は敵護衛対象機(x≈+120km)の撃破。そこまで到達できたかが最重要。
    print(f'\n  → 全機の到達最前線の最大値: x={max(xs):+.0f}km  '
          f'(中心線 x=0 / 敵護衛対象機の周回域 x≈+120km)')

    # 正規化射程の分布。しきい値(shotThreshold/breakThreshold)の較正に使う。
    allN = [v for i in per for v in per[i]['rNorm'] if not math.isnan(v)]
    allE = [v for i in per for v in per[i]['rNormE'] if not math.isnan(v)]
    def pct(v, q):
        if not v:
            return float('nan')
        v = sorted(v)
        return v[min(len(v) - 1, int(len(v) * q))]
    if allN or allE:
        print('\n--- 正規化射程 (RTail=0, RHead=1。しきい値の較正用) ---')
        if allN:
            print(f'  自分→彼機 rNorm : 最小{min(allN):+.2f} 25%点{pct(allN,.25):+.2f} '
                  f'中央{pct(allN,.5):+.2f}  (shotThreshold 以下なら撃つ)')
        if allE:
            print(f'  彼機→自分 rNormE: 最小{min(allE):+.2f} 25%点{pct(allE,.25):+.2f} '
                  f'中央{pct(allE,.5):+.2f}  (breakThreshold 以下なら離脱)')


if __name__ == '__main__':
    main()
