#!/usr/bin/env python
"""1試合の observation/action ログから「なぜ負けたか」を切り分ける。

`validate.py --make-log 1` が `validation_results.json` の `details.{n}.logs` に
各ステップの observation と action を残すので、それを読んで自軍機の挙動を追う。

    python validate.py --myagent-module-path Agents/RuleBasedV1 \\
        --num-validation 1 --make-log 1
    python kaggle_nb/diagnose_match.py

主に見たいのは以下。

    1. 各機が消えた(＝撃墜または墜落した)時刻と、その直前の高度
       → 高度が地面付近まで下がってから消えていれば「墜落」、
         高度を保ったまま消えていれば「被撃墜」
    2. 射撃した回数 (action の target > 0 の回数)
    3. 敵護衛対象機を推定できていた割合と、最接近距離
    4. 被弾警報が出ていた時間の割合

ログの保存先 (src/validator.py:81-93):
    `validation_results.json` には**入らない**。自陣営ぶんだけが別ファイル
    `results/{myagent-id}/log_{試合番号}.json` に切り出され、元の `logs` は削除される。

ログの構造 (src/fight.py の get_data / update_logs より):
    {'observations': [{'ptime': t, 'data': {1: obs, 2: obs, ...}}, ...],
     'actions':      [{'ptime': t, 'data': {1: act, 2: act, ...}}, ...],
     'infos':        [...]}
`data` のキーはその時点で生存している機体だけに振り直されるため、
**キーの番号は機体の固有IDではない**。ここでは「生存機数」としてのみ使う。
"""
import argparse
import json
import os
import sys


def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--result', default='./results/0/validation_results.json')
    p.add_argument('--log', default=None,
                   help='ログファイル。既定は result と同じディレクトリの log_{試合番号}.json')
    p.add_argument('--match', default=None, help='見る試合番号。既定は最初の1試合')
    p.add_argument('--every', type=int, default=20, help='時系列を何ステップおきに表示するか')
    return p.parse_args()


def main():
    args = parse_args()
    if not os.path.exists(args.result):
        sys.exit(f'ERROR: {args.result} がありません。'
                 ' validate.py を --make-log 1 で実行してください。')
    with open(args.result, encoding='utf-8') as f:
        r = json.load(f)

    own_team = r['own']
    key = args.match or next(iter(r['details']))
    d = r['details'][key]

    # ログは validation_results.json には残らない。自陣営ぶんだけが
    # log_{試合番号}.json に切り出されている(src/validator.py:81-93)。
    log_path = args.log or os.path.join(os.path.dirname(args.result), f'log_{key}.json')
    if os.path.exists(log_path):
        with open(log_path, encoding='utf-8') as f:
            logs = json.load(f)
    else:
        # 古い形式(detail に埋め込まれている場合)へのフォールバック
        logs = (d.get('logs') or {}).get(own_team) or {}
    if not logs.get('observations'):
        sys.exit(f'ERROR: ログが見つかりません ({log_path})。'
                 ' validate.py を --make-log 1 で実行し直してください。'
                 ' ログが大きすぎると保存がスキップされるので --max-size も確認すること。')

    obs_seq = logs['observations']
    act_seq = logs.get('actions') or []

    # このスクリプトは RuleBasedV1 の Observation 形式(own/escorted/enemy/threat)専用。
    # BenchMark など別のエージェントのログには使えない。
    sample = next(iter(obs_seq[0]['data'].values()), None)
    if not isinstance(sample, dict) or 'own' not in sample:
        sys.exit('ERROR: RuleBasedV1 の Observation 形式ではありません。'
                 ' --myagent-module-path Agents/RuleBasedV1 で実行したログを渡してください。')

    print(f'=== 試合 {key} / 自陣営 {own_team} ===')
    print(f'終了理由 {d.get("endReason")}  スコア {d.get("scores")}  '
          f'生存 {d.get("numAlives")}  経過 {d.get("spentTime", "?")}s')
    print(f'記録ステップ数 {len(obs_seq)}')
    print()

    # ---- 生存機数と高度の推移 ----
    print('--- 生存機数と高度の推移 ---')
    print(f'{"時刻[s]":>8}{"生存":>5}  {"高度[km] (機体ごと)":<40}{"被弾警報":>9}{"護衛推定":>9}')
    prev_n = None
    drops = []          # (時刻, 消える直前の高度リスト)
    last_alt = {}
    for i, snap in enumerate(obs_seq):
        data = snap['data']
        n = len(data)
        alts = [round(o['own'][2], 2) for o in data.values()]
        threats = sum(1 for o in data.values() if o['threat'][0] > 0.5)
        detected = sum(1 for o in data.values() if o['escorted'][0] > 0.5)
        if prev_n is not None and n < prev_n:
            drops.append((snap['ptime'], prev_n, n, list(last_alt.values())))
        prev_n = n
        last_alt = {k: round(o['own'][2], 2) for k, o in data.items()}
        if i % args.every == 0 or n != prev_n:
            print(f'{snap["ptime"]:>8.0f}{n:>5}  {str(alts):<40}{threats:>9}{detected:>9}')

    # ---- 撃墜/墜落の切り分け ----
    print()
    print('--- 機数が減った時点と、その直前の高度 ---')
    if not drops:
        print('  (減っていない)')
    for t, before, after, alts in drops:
        low = [a for a in alts if a < 1.0]
        verdict = '★地表付近 → 墜落の疑い' if low else '高度を保ったまま → 被撃墜の可能性'
        print(f'  t={t:>6.0f}s  {before}機 → {after}機   直前の高度{alts}   {verdict}')

    # ---- 射撃と接近 ----
    print()
    print('--- 射撃と接近 ---')
    fires = 0
    steps = 0
    for snap in act_seq:
        for a in snap['data'].values():
            steps += 1
            if int(a.get('target', 0)) > 0:
                fires += 1
    print(f'  射撃要求を出したステップ数: {fires} / {steps}')

    detected_steps = 0
    total_steps = 0
    min_dist = float('inf')
    threat_steps = 0
    for snap in obs_seq:
        for o in snap['data'].values():
            total_steps += 1
            if o['threat'][0] > 0.5:
                threat_steps += 1
            if o['escorted'][0] > 0.5:
                detected_steps += 1
                min_dist = min(min_dist, o['escorted'][2])
    if total_steps:
        print(f'  敵護衛対象機を推定できていた割合: {detected_steps/total_steps*100:.1f}%')
        print(f'  推定した護衛対象機への最接近距離: '
              f'{min_dist:.1f} km' if min_dist < float('inf') else '  (一度も推定できず)')
        print(f'  被弾警報が出ていた割合: {threat_steps/total_steps*100:.1f}%')

    # ---- 高度の下限 ----
    all_alts = [o['own'][2] for snap in obs_seq for o in snap['data'].values()]
    if all_alts:
        print()
        print(f'--- 高度の範囲: 最低 {min(all_alts):.2f} km / 最高 {max(all_alts):.2f} km ---')
        if min(all_alts) < 1.0:
            print('  ★ 地表付近まで降りている。control() の高度制御を疑うこと。')


if __name__ == '__main__':
    main()
