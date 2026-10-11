#!/usr/bin/env python
"""args.json のパラメータを振って対戦させ、どの値が良いかを実測で決める。

役割配分(numAttackers)のような「当てずっぽうでは決められない値」を掃引するために使う。
エージェント本体は書き換えず、`args.json` だけを差し替えた複製を作業ディレクトリに
作って対戦させる（`args.json` は提出仕様で定められた設定ファイルなので、この経路だけで
挙動を変えられるように Policy を書いておくこと）。

    python kaggle_nb/run_sweep.py --param numAttackers --values 0,1,2,3,4 --num 50

## 比較指標は勝率ではなく平均スコア

コンペのスコアはそのまま平均スコアの合計であり、引き分けも 0.5 点として寄与する。
勝率は決着した試合しか使えないうえ、今年は4割が引き分けなので情報を捨てることになる。
平均スコアなら全試合を使えて標準誤差も小さい（実測のばらつきから、200戦で SE≈0.013、
100戦で SE≈0.018 程度）。

## 出力

各水準について平均スコア・標準誤差・勝敗・引き分け率・命中率を並べ、
最良の水準と 2位との差が標準誤差に対して十分かどうかを表示する。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--agent', default='Agents/RuleBasedV1',
                   help='掃引するエージェントのディレクトリ')
    p.add_argument('--opponent-module-path', default='Agents/BenchMark')
    p.add_argument('--param', default='numAttackers', help='args.json の中の掃引するキー')
    p.add_argument('--values', default='0,1,2,3,4', help='カンマ区切りの水準')
    p.add_argument('--num', type=int, default=50, help='陣営ごとの対戦回数(1水準あたり2N戦)')
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--work-dir', default='_sweep',
                   help='複製を置く場所。module path 解決のためリポジトリ直下に作る')
    p.add_argument('--out-dir', default='./results/sweep')
    p.add_argument('--keep', action='store_true', help='複製を消さない')
    return p.parse_args()


def sanitize(v):
    """値をモジュール名に使える文字列にする。'.' → 'p'、'-' → 'm'。"""
    return str(v).replace('.', 'p').replace('-', 'm')


def cast(v):
    """文字列の水準を int → float → str の順で解釈する。"""
    for f in (int, float):
        try:
            return f(v)
        except ValueError:
            pass
    return v


def main():
    args = parse_args()
    if not os.path.exists('validate.py'):
        sys.exit('ERROR: リポジトリのルートで実行してください')

    values = [cast(v.strip()) for v in args.values.split(',') if v.strip()]
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(args.work_dir, exist_ok=True)

    base = os.path.basename(args.agent.rstrip('/'))
    results = {}
    preflighted = False

    for v in values:
        # ディレクトリ名はそのままモジュール名になる(validate.py がパス区切りを '.' に
        # 置き換えて import するため)。小数点や負号が入ると Python が解決できない。
        #   _sweep/Agent_breakThreshold_0.05 → _sweep.Agent_breakThreshold_0.05
        #   → "No module named '_sweep.Agent_breakThreshold_0'"
        # 2026-09-11 にこれで 300戦(2.1時間)を丸ごと失った。
        name = f'{base}_{args.param}_{sanitize(v)}'
        if not all(part.isidentifier() for part in name.split('.')):
            sys.exit(f'ERROR: 生成したディレクトリ名がモジュール名として不正です: {name}')
        dst = os.path.join(args.work_dir, name)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        # __pycache__ を持ち込むとモジュール名の食い違いで事故るので除外する
        shutil.copytree(args.agent, dst,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        args_path = os.path.join(dst, 'args.json')
        with open(args_path, encoding='utf-8') as f:
            a = json.load(f)
        a[args.param] = v
        with open(args_path, 'w', encoding='utf-8') as f:
            json.dump(a, f, ensure_ascii=False, indent=4)

        json_out = os.path.join(args.out_dir, f'{name}.json')
        print('=' * 78)
        print(f'### {args.param} = {v}')
        print('=' * 78, flush=True)

        if not preflighted:
            # **本番の前に1戦だけ流して、複製が読み込めるかを確かめる。**
            # 掃引は数時間かかるので、モジュール名の不備のような即死する不具合を
            # 最初の2分で捕まえる(2026-09-11に300戦=2.1時間を丸ごと失った)。
            print('--- 事前チェック: 1戦だけ流して複製が読み込めるか確認する', flush=True)
            pf = subprocess.run([
                sys.executable, 'validate.py',
                '--myagent-module-path', dst,
                '--opponent-module-path', args.opponent_module_path,
                '--num-validation', '1', '--make-log', '0',
                '--result-dir', os.path.join(args.work_dir, '_preflight'),
            ], capture_output=True, text=True)
            if pf.returncode != 0:
                print(pf.stdout[-3000:])
                print(pf.stderr[-3000:], file=sys.stderr)
                sys.exit(f'\nERROR: 事前チェックに失敗しました({dst})。'
                         ' 掃引を中止します。上の traceback を確認すること。')
            print('--- 事前チェック: OK', flush=True)
            preflighted = True

        subprocess.run([
            sys.executable, 'kaggle_nb/run_matches.py',
            '--myagent-module-path', dst,
            '--opponent-module-path', args.opponent_module_path,
            '--num', str(args.num), '--jobs', str(args.jobs),
            '--json-out', json_out,
        ])
        if os.path.exists(json_out):
            r = json.load(open(json_out, encoding='utf-8'))
            results[v] = r
            t = r['summary']['total']
            if t['error'] >= t['n']:
                # 1水準が全滅したら残りも同じになる。時間を浪費せず止める。
                sys.exit(f'\nERROR: {args.param}={v} の全{t["n"]}戦がエラーになりました。'
                         ' 掃引を中止します。')

    # ---- 比較表 ----
    print('\n' + '=' * 78)
    print(f'掃引結果: {args.param}   (指標は平均スコア。高いほど良い)')
    print('=' * 78)
    print(f'{args.param:>14} {"平均スコア":>12} {"±SE":>8} {"勝":>4}{"敗":>4}{"分":>4} '
          f'{"引分率":>7} {"命中率":>7} {"エラー":>6}')
    rows = []
    for v, r in results.items():
        t = r['summary']['total']
        scores = [m['scores'][m['color']] for m in r['matches']
                  if not m['crashed'] and not m.get('error')
                  and m.get('outcome') in ('win', 'loss', 'draw') and isinstance(m.get('scores'), dict)]
        n = len(scores)
        mean = sum(scores) / n if n else float('nan')
        var = sum((s - mean) ** 2 for s in scores) / (n - 1) if n > 1 else 0.0
        se = (var / n) ** 0.5 if n else float('nan')
        drawRate = t['draw'] / t['n'] if t['n'] else float('nan')
        rows.append((v, mean, se, t, drawRate))
        print(f'{str(v):>14} {mean:>12.4f} {se:>8.4f} '
              f'{t["win"]:>4}{t["loss"]:>4}{t["draw"]:>4} '
              f'{drawRate*100:>6.1f}% {t["mean_hit_rate"]:>7.3f} {t["error"]:>6}')

    # 全試合がエラーだった水準は比較から外す。混ぜると nan が伝播し、
    # 「差は十分。この水準を採用してよい」という誤った結論が出る(2026-09-11に発生)。
    bad = [r for r in rows if r[3]['error'] >= r[3]['n'] or r[1] != r[1]]
    for v, mean, se, t, dr in bad:
        print(f'  !! {args.param}={v} は全{t["n"]}戦がエラー。比較から除外する')
    rows = [r for r in rows if r not in bad]
    if not rows:
        sys.exit('\nERROR: 有効な結果がありません。'
                 ' エージェントが正しく読み込めているか(セル3の疎通確認)を先に確認すること。')

    if len(rows) >= 2:
        rows.sort(key=lambda r: -r[1])
        best, second = rows[0], rows[1]
        diff = best[1] - second[1]
        sed = (best[2] ** 2 + second[2] ** 2) ** 0.5
        print('-' * 78)
        print(f'最良: {args.param}={best[0]} (平均スコア {best[1]:.4f})')
        print(f'2位との差 {diff:.4f} ± {sed:.4f}  → {diff/sed if sed else float("nan"):.1f} SE 相当')
        if sed and diff < 2 * sed:
            print('  差が小さい。この2水準は --num を増やさないと区別できない。')
        else:
            print('  差は十分。この水準を採用してよい。')

    if not args.keep:
        shutil.rmtree(args.work_dir, ignore_errors=True)


if __name__ == '__main__':
    main()
