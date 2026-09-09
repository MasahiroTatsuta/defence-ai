#!/usr/bin/env python
"""validate.py をまとめて回してベースラインを測る。

今年から初期配置がランダム化されたため、`--num-validation 3` の既定値では
勝率の差を判定できない。数十戦を Red/Blue 両陣営で回して集計する。

Kaggle の CPU セッションは 4 コア(評価環境の vCPU 4 と一致)なので、
`--jobs 4` で並列に回すのが既定。GPUクォータは消費しない。

使い方(リポジトリのルートから実行すること。module path は CWD からの相対パス):

    python kaggle_nb/run_matches.py --myagent-module-path tutorial/SimpleAgent --num 20

    # 自作エージェント同士を戦わせる
    python kaggle_nb/run_matches.py \\
        --myagent-module-path Agents/RuleBasedV1 \\
        --opponent-module-path Agents/BenchMark \\
        --num 40 --jobs 4
"""
import argparse
import json
import os
import shutil
import statistics
import subprocess
import time
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--myagent-module-path', default='Agents/MyAgent')
    p.add_argument('--opponent-module-path', default='Agents/BenchMark')
    p.add_argument('--num', type=int, default=20,
                   help='陣営ごとの対戦回数(既定20 → Red20戦 + Blue20戦 = 計40戦)')
    p.add_argument('--jobs', type=int, default=4,
                   help='並列実行数。Kaggle CPU セッションは 4 コア')
    p.add_argument('--colors', default='Red,Blue',
                   help='戦う陣営。既定は両方。片方だけなら "Red" など')
    p.add_argument('--youth', type=int, default=0, help='オープン部門は 0')
    p.add_argument('--work-dir', default='./results/_batch',
                   help='各ジョブの出力先。実行のたびに作り直す')
    p.add_argument('--keep', action='store_true',
                   help='実行後に work-dir を消さない(個別の結果を見たいとき)')
    p.add_argument('--make-log', type=int, default=0,
                   help='1 にすると各ステップの observation/action をログに残す。'
                        '大量に回すとサイズが膨れるので既定は 0')
    p.add_argument('--json-out', default=None,
                   help='集計結果を書き出す json のパス(任意)')
    return p.parse_args()


def run_one(job):
    """validate.py を1プロセス起動し、結果 json を読んで返す。

    無人で数時間回すため、1試合の失敗が batch 全体を落とさないよう
    例外は握りつぶして 'crashed' として返す。
    """
    try:
        return _run_one(job)
    except Exception:
        import traceback
        return {'color': job[0], 'crashed': True,
                'stderr': traceback.format_exc()[-2000:], 'stdout': ''}


def _run_one(job):
    color, idx, args = job
    agent_id = f'{color}_{idx}'
    result_dir = os.path.join(args.work_dir, agent_id)
    cmd = [
        sys.executable, 'validate.py',
        '--myagent-module-path', args.myagent_module_path,
        '--opponent-module-path', args.opponent_module_path,
        '--myagent-id', '0',
        '--color', color,
        '--youth', str(args.youth),
        '--num-validation', '1',
        '--make-log', str(args.make_log),
        '--result-dir', result_dir,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    path = os.path.join(result_dir, '0', 'validation_results.json')
    if not os.path.exists(path):
        return {'color': color, 'crashed': True,
                'stderr': proc.stderr[-2000:], 'stdout': proc.stdout[-2000:]}
    with open(path, encoding='utf-8') as f:
        r = json.load(f)
    # details は 1 試合分しか入っていない(--num-validation 1 のため)
    detail = next(iter(r['details'].values()))

    # 勝敗は validator の win/loss/draw に頼らず scores から自前で判定する。
    # 配布版 validator.py は引き分けを数え損ねていた('Draw' を '' と比較していた。
    # ローカルで修正済みだが、配布版の挙動に依存しない形にしておく)。
    scores = detail.get('scores') or {}
    opp = 'Blue' if color == 'Red' else 'Red'
    outcome = 'unknown'
    if detail.get('error'):
        outcome = 'error'
    elif color in scores and opp in scores:
        if scores[color] > scores[opp]:
            outcome = 'win'
        elif scores[color] < scores[opp]:
            outcome = 'loss'
        else:
            outcome = 'draw'

    return {
        'outcome': outcome,
        'color': color,
        'crashed': False,
        'status': r.get('status'),
        'message': r.get('message'),
        'win': r.get('win', 0), 'loss': r.get('loss', 0), 'draw': r.get('draw', 0),
        'endReason': detail.get('endReason'),
        'scores': detail.get('scores'),
        'numAlives': detail.get('numAlives'),
        'hit_rate': detail.get('hit_rate'),
        'time_bonus': detail.get('time_bonus'),
        'step_count': detail.get('step_count'),
        # src/fight.py のローカルパッチで追加した診断用の項目。
        # hit_rate は勝者の分しか出ないため、自陣営の命中率はこちらを見る。
        'my_hit_rate': (detail.get('hit_rates') or {}).get(color),
        'my_hit_rate_all': (detail.get('hit_rates_all') or {}).get(color),
        'my_hits': (detail.get('hitCounts') or {}).get(color),
        'my_launched_all': (detail.get('launchedMissilesAll') or {}).get(color),
        'spentTime': detail.get('spentTime'),
        'launched': (detail.get('launchedMissiles') or {}).get(color),
        'wasted': (detail.get('wastedMissiles') or {}).get(color),
        'error': detail.get('error'),
        'red_error_message': detail.get('red_error_message'),
        'blue_error_message': detail.get('blue_error_message'),
    }


def summarize(results, color=None):
    rows = [r for r in results if color is None or r['color'] == color]
    if not rows:
        return None
    ok = [r for r in rows if not r['crashed']]
    n = len(rows)
    wins = sum(1 for r in ok if r.get('outcome') == 'win')
    losses = sum(1 for r in ok if r.get('outcome') == 'loss')
    draws = sum(1 for r in ok if r.get('outcome') == 'draw')
    errors = sum(1 for r in ok if r.get('error')) + sum(1 for r in rows if r['crashed'])

    def mean(key, rows_):
        vals = [r[key] for r in rows_ if isinstance(r.get(key), (int, float))]
        return statistics.mean(vals) if vals else float('nan')

    # 自分の陣営のスコア。'color' が自分の陣営を表す。
    my_scores = [r['scores'][r['color']] for r in ok
                 if isinstance(r.get('scores'), dict) and r['color'] in r['scores']]
    # 900秒以内の決着で時間点が付く。決着した試合のうち何割が間に合ったかを見る。
    decided = [r for r in ok if isinstance(r.get('spentTime'), (int, float))
               and r.get('endReason') in ('ELIMINATION', 'PENALTY')]
    fast = [r for r in decided if r['spentTime'] < 900.0]

    return {
        'n': n,
        'win': wins, 'loss': losses, 'draw': draws,
        'win_rate': wins / n if n else float('nan'),
        'error': errors,
        'mean_score': statistics.mean(my_scores) if my_scores else float('nan'),
        'mean_hit_rate': mean('my_hit_rate_all', ok),  # 自陣営・撃墜機の残弾を除外した実態値
        'mean_hit_rate_official': mean('my_hit_rate', ok),  # 公式式(撃墜機の残弾も分母に入る)
        'mean_hit_rate_winner': mean('hit_rate', ok),  # 公式の得点計算に使われる値
        'mean_time_bonus': mean('time_bonus', ok),
        'mean_step_count': mean('step_count', ok),
        'mean_spent_time': mean('spentTime', ok),
        'sub900': f'{len(fast)}/{len(decided)}' if decided else '-',
        'endReason': dict(Counter(r['endReason'] for r in ok)),
    }


def dump(args, colors, results):
    """途中結果を含めて json に書き出す。長時間実行の保険。"""
    summary = {c: summarize(results, c) for c in colors}
    summary['total'] = summarize(results)
    tmp = args.json_out + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'args': vars(args), 'summary': summary, 'matches': results},
                  f, ensure_ascii=False, indent=2, default=str)
    os.replace(tmp, args.json_out)   # 書き込み途中のファイルを残さない


def fmt(label, s):
    if s is None:
        return f'{label:<8} (試合なし)'
    return (f'{label:<8} {s["win"]:>3}勝 {s["loss"]:>3}敗 {s["draw"]:>3}分  '
            f'勝率 {s["win_rate"]*100:5.1f}%  '
            f'平均スコア {s["mean_score"]:.3f}  '
            f'エラー {s["error"]}\n'
            f'{"":<8} 命中率 {s["mean_hit_rate"]:.3f}(公式式 {s["mean_hit_rate_official"]:.3f})  '
            f'時間点 {s["mean_time_bonus"]:.3f}  '
            f'平均決着時間 {s["mean_spent_time"]:.0f}s  '
            f'900秒以内 {s["sub900"]}\n'
            f'{"":<8} 終了理由 {s["endReason"]}')


def main():
    args = parse_args()
    if not os.path.exists('validate.py'):
        sys.exit('ERROR: リポジトリのルートで実行してください'
                 '(module path は CWD からの相対パスで解決されます)')

    if os.path.exists(args.work_dir):
        shutil.rmtree(args.work_dir)
    os.makedirs(args.work_dir, exist_ok=True)

    colors = [c.strip() for c in args.colors.split(',') if c.strip()]
    jobs = [(c, i, args) for c in colors for i in range(args.num)]
    print(f'{args.myagent_module_path} vs {args.opponent_module_path}: '
          f'{len(jobs)}戦 ({"/".join(colors)} 各{args.num}戦), 並列{args.jobs}')

    results = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        for i, r in enumerate(ex.map(run_one, jobs), 1):
            results.append(r)
            el = time.time() - t0
            eta = el / i * (len(jobs) - i)
            print(f'  [{i}/{len(jobs)}] {r["color"]:<4} '
                  f'{"CRASH" if r["crashed"] else r.get("endReason", "?"):<12} '
                  f'経過{el/60:.0f}分 残り{eta/60:.0f}分', flush=True)
            # 途中で落ちても結果が残るよう、毎試合ごとに書き出しておく
            if args.json_out:
                dump(args, colors, results)

    print('\n' + '=' * 78)
    for c in colors:
        print(fmt(c, summarize(results, c)))
    print('-' * 78)
    print(fmt('合計', summarize(results)))
    print('=' * 78)

    # エラーは黙って埋もれさせない。投稿前チェックの本体はここ。
    bad = [r for r in results if r['crashed'] or r.get('error')
           or r.get('red_error_message') or r.get('blue_error_message')]
    if bad:
        print(f'\n!! エラーのあった試合が {len(bad)} 件あります(投稿前に必ず解消すること)')
        for r in bad[:5]:
            if r['crashed']:
                print(f'  - {r["color"]}: validate.py が結果を出力せず終了\n'
                      f'    {r.get("stderr", "")[-500:]}')
            else:
                for k in ('red_error_message', 'blue_error_message'):
                    if r.get(k):
                        print(f'  - {r["color"]} {k}: {r[k][:500]}')

    if args.json_out:
        dump(args, colors, results)
        print(f'\n集計を {args.json_out} に書き出しました')

    if not args.keep:
        shutil.rmtree(args.work_dir, ignore_errors=True)


if __name__ == '__main__':
    main()
