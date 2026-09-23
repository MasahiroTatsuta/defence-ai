# 固定Learner-50のCPU独立追試（2026-09-23）

## 回収結果

`masahirotatsuta/defence-ai3` 保存版2、run `cpu_confirmation_20260922T170812Z_17c5d3`。
Kaggle APIも `complete`。160戦エラー0、14,271.436秒（3時間57分51秒）で正常終了。
時間予算の打切りなし。BenchMark/H4×赤青各40戦を完走した。

| 相手 | 戦数 | 平均スコア ± 標本SE | 勝/敗/分 |
|---|---:|---:|---:|
| BenchMark | 80 | 0.583376 ± 0.023498 | 45/18/17 |
| H4 | 80 | 0.564218 ± 0.028762 | 43/35/2 |

主判定の対H4平均と0.5との差は **+0.064218（2.2327 SE）**。
追試単独で事前の2 SE基準を超え、`h4_advantage_candidate`（対H4優位候補）と確認した。
初回探索とは合算していない。陣営差はBenchMark -0.183 SE、H4 -0.727 SEで診断フラグなし。
対H4のRed平均0.543232、Blue平均0.585204。両陣営各40戦の標本での結果であり、
未知の相手全般への優位や別seedで再学習した際の性能を保証するものではない。
過去のH4対BenchMark平均との単純比較による総合順位づけはしない。

行動最大1.754540秒（初回モデル構築込み）、初回除外最大0.114539秒。
プロセス最大RSS716,410,880 bytes（約0.667 GiB）、CPU affinityは4以下。
全戦で3秒/7.5 GiBの検査を通過。今回の所要時間は見込み約6〜7時間より短かった。

原本525ファイルとNotebook/metadata/logの4ファイルを回収。
全34同梱ソース、Learner-50、wheel記録、依存版、Notebook AST、全160戦の結果/metrics/相手ログを照合。
原本から平均・標本SE・陣営差・主判定を別コードで再計算しNotebook集計と一致した。
BenchMark/BlueのSEに約7e-18の丸め差があったため、浮動小数集計のみ相対1e-12/絶対1e-14で照合。
戦数・勝敗・判定は完全一致。両陣営スコアの和が全160戦で1であることも確認した。

原本・[analysis.json](recovered/cpu_confirmation_20260922T170812Z_17c5d3/analysis.json)・
[recovery.json](recovered/cpu_confirmation_20260922T170812Z_17c5d3/recovery.json)は同じ回収フォルダに保存。
重み本体はGit対象外。署名付きURLのAPI一覧は/tmpのみに置き、リポジトリへ保存していない。

**次は固定Learner-50のオフライン・最終提出ZIP検査を準備する段階。**
H4は保持し、比較基準の自動置換や最終提出候補の確定は行わない。
今回の依頼は回収のため、新しい実行セル・追加学習・外部実行は行っていない。

## 実行前の準備・検証記録

固定Learner-50のCPU独立追試を準備済み。**新規実対戦は未実行**。
変更前は `4f17457`、作業ツリーclean。既存コミットに変更前の全追跡状態が保存されていた。

- 実行用: `kaggle_nb/notebooks/cpu_confirmation.ipynb`（368,336 bytes、1MB未満）。
- 貼付用: 同ディレクトリ `cpu_confirmation_cells.md`（コード4セル）。
- 対象: 保存版4のLearner-50、SHA256 `0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d`。
- 出典: defence-ai3保存版1の80戦完走payload。33ソースをmanifest・ツリーハッシュで照合。
- 方策・H4・評価器・依存指定は同一bytes。新規同梱は追試の集計helperだけ。
- BenchMark/H4×赤青各40、計160戦。主判定はH4直接対戦平均と0.5との差。
- 初回探索との合算・途中の有意差による打切り・H4自動置換は行わない。
- 全体8時間、1戦10分、毎戦保存。実測から対戦約6時間41分＋準備の見込み。

ローカル検証は通過。実回収Learner-50だけのInput、リンク別名/循環、重み欠落・破損拒否、
4セル連結、CPU版torch指定、単一Agent環境確認、160戦の条件別戦数と平均/標本SE、
優位候補/劣位/未確定/陣営差フラグ/SE=0、未完了・重複行・エラー時の判定保留を検査した。
時間予算不足（0戦・1戦終了後）、途中例外、既完走結果保存、セル4再実行拒否、
TimeOut・非有限スコア・相手陣営エラー・metrics欠落の拒否も確認。
Notebookと貼付4セルの内容一致、全Pythonソースの構文を検査済み。
既存の `tests/test_rulebased_v1_policy.py` も全通過。変更文書のリンク・差分整合性を確認した。

160戦fixtureは過去の40戦の複製であり、新しい性能測定ではない。
ローカルでtorch・Ray・シミュレータは起動していない。
実対戦の強さ・完走・時間/メモリはKaggleで確認する。オフライン最終ZIP検査も残る。
H4は比較基準として維持する。

再生成・検査:

```bash
.venv/bin/python experiments/2026-09-23_cpu-confirmation/build_notebook.py
PYTHONPATH=/tmp/defence_cpu_duration_testdeps_20260922 .venv/bin/python experiments/2026-09-23_cpu-confirmation/verify_local.py
```

前回の検証用psutil 7.0.0（/tmp）を再利用。プロジェクト・Kaggle依存は変更していない。
再生成には前回CPU回収payload・Notebook・manifestが必要。生成済みNotebookの実行時には不要。
実行手順・判定条件の正本は `plan.md`。回収時は `--slug defence-ai3` を使い保存版/run IDを確認する。
