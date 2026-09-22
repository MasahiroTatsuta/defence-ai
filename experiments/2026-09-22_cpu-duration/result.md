# 準備・検証状況

## 回収結果（2026-09-22）

`masahirotatsuta/defence-ai3` 保存版1、run `cpu_duration_20260922T045744Z_a27d03`。
80戦すべて完走、エラー0。全体12,740.81秒（3時間32分21秒）。

| 重み | 相手 | 戦数 | 平均スコア ± 標本SE | 勝/敗/分 |
|---|---|---:|---:|---:|
| 6時間 Learner-50 | BenchMark | 20 | 0.599188 ± 0.039496 | 12/3/5 |
| 短時間 Learner-2 | BenchMark | 20 | 0.410393 ± 0.034707 | 1/9/10 |
| 6時間 Learner-50 | H4 | 20 | 0.559567 ± 0.060024 | 11/9/0 |
| 短時間 Learner-2 | H4 | 20 | 0.343809 ± 0.034501 | 1/16/3 |

長時間−短時間の差はBenchMark相手+0.188794（3.59 SE）、H4相手+0.215758（3.12 SE）。
今回の探索では両相手で改善。ただし独立追試前に採用しない。
Learner-50対H4の平均0.559567は0.5との差が0.99 SEで、H4に優位と断定できない。
H4対BenchMarkの過去累計平均と今回20戦を単純比較してH4以上とも判断しない。
長時間側の対H4はRed平均0.632900、Blue平均0.486234。各10戦で不確実性が大きく、追試でも陣営別に確認する。

チーム行動時間の最大2.312080秒（初回モデル構築込み）、初回除外最大0.327738秒。
プロセス最大RSS715,362,304 bytes（約0.666 GiB）、CPU affinityは4以下。
3秒/7.5 GiBの検査を全戦通過。オフライン最終提出互換性は未検証。

Notebook AST、同梱ソースツリー、生成された短時間用Agent、2重み、wheel記録、
CPU版torch/依存バージョン、全80戦の原本結果・メトリクスを照合。
平均/標本SE/長短差を独立再計算し、Notebook集計と一致した。
原本は `recovered/cpu_duration_20260922T045744Z_a27d03/`、照合台帳はrecovery.json、集計はanalysis.json。
重みはGit対象外、API署名URL一覧は/tmpのみ。

次は固定Learner-50のCPU独立追試を優先する。H4は比較基準のまま。
今回の依頼は回収のため、新しい実行セルは作成していない。

## 実行前の記録

2026-09-22作成。実CPU対戦は未実行。

- Notebook: `kaggle_nb/notebooks/cpu_duration_eval.ipynb`、365,392 bytes（1MB未満）。
- 貼付版: 同ディレクトリ `cpu_duration_eval_cells.md`。4セル。
- 評価ソースは保存版2で8戦完走したpayloadのツリーハッシュを照合して再利用。
- 方策変更は重みファイル名をmodel.pthにするだけ。モデル構造、行動、H4、評価制約は維持。
- 長時間側は保存版4の最終Learner-50、短時間側は保存版30のLearner-2を固定ハッシュで選択。
- ソースを同梱してcloneやH4参照欠落を回避。Inputは2つの重みとsimulator Dataset。

ローカルfixture検証に通過。実回収重み、Input別名/循環リンク、重み欠落・破損拒否、
4セルの接続、CPU版torchのインストール指定、両モデルの環境確認呼出し、
実回収結果を使った80戦均等集計、時間予算不足、途中例外での結果保持、TimeOut拒否を検査。
80戦fixtureは過去結果の複製であり、新しいシミュレーション結果ではない。
ローカルでtorch/ASRCAISim1/Rayを起動していない。実推論と実対戦はKaggleで確認する。

再生成・検査:

```bash
.venv/bin/python experiments/2026-09-22_cpu-duration/build_notebook.py
PYTHONPATH=/tmp/defence_cpu_duration_testdeps_20260922 .venv/bin/python experiments/2026-09-22_cpu-duration/verify_local.py
```

テスト用psutil 7.0.0を上記/tmpへ--no-depsで導入。プロジェクト・Kaggle依存は変更していない。
生成には既存のCPU回収payload・NotebookとGPUのcheckpoint_check.jsonが必要。
