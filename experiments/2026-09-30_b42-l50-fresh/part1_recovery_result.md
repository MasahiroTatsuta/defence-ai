# 第1回の回収結果（2026-09-30）

defence-ai12保存版1の48戦（疎通8＋本評価40）が完走し、全原本の再検査に成功した。
エラー0、24対。全4回168戦のうち残り120戦が未実行のため、性能は `not_evaluable`。
途中成績で採用・打切り・試合数追加をせず、固定L50/提出ZIPを維持する。

## 実行と回収

- Kernel: `masahirotatsuta/defence-ai12`、保存版1、CPU、Internet Off。
- run ID: `cpu_b42_l50_p1_20260930T075955Z_3298e8`。
- plan ID: `d06b6cbdce0506f2183889f6388567dec5ea2e83d2ec85096d72961e606787c2`。
- 実行時間12,356.663秒（3時間25分57秒）。本評価seed26093010〜14、別seed26093000の疎通。
- 全801出力151,868,492 bytes＋API4原本を取得。API一覧・実ファイル・SHA台帳の全件一致を確認。
- 実Notebookの4セルはローカル第1回と完全一致。API保存版・ソースは回収前後で一致した。
- API `lastRunTime` は2026-09-27を返したため鮮度判定には使っていない。
  保存版1・実セル・run ID・計画SHA・全原本SHAを照合した。

取得は `kaggle_nb/fetch_kernel.py` の認証・API取得関数を使用。署名URLを含む一覧キャッシュは一時領域に置き、Gitへ保存しない。
ログ・設定・コード原本は `recovered/<run ID>/`、zip/重み/pycは
`checkpoints/2026-09-30_b42-l50-fresh/<run ID>/` へ分離した。各保存先とSHAは
[part1_recovery_inventory.json](part1_recovery_inventory.json)、実測値は [part1_recovery_report.json](part1_recovery_report.json)。

## 再検査した内容

今回OutputのPythonを実行せず、固定されたローカル検査器で再検査した。
計画・環境・全補助コード・評価器・H4/BenchMark・提出ZIP・入力3重みのSHA、
実行したL50/B42の各Agentファイル・重みSHA・出所を照合した。A26は入力目録に残るだけで対戦へ含めていない。

48カードの順序・seed・陣営・相手・候補・結果、全35,788フレームの行動/機体/ミサイル、
判断ログ、発射数/残弾、24対の初期設定/配置/乱数一致を確認した。
全試合の初回モデル未ロードと計測内ロードの記録、最大4コア、時間/メモリ制限も確認した。

自軍35,740行動、最大行動/初回行動0.527867秒、最大RSS947,683,328 bytes（約0.883 GiB）。
相手側を含む最大行動も0.527867秒、行動例外0。実行時間は6時間上限内。
環境は既知metadata依存警告付きの検査済み版と一致しており、最終提出適合を新たに認定するものではない。
ローカルでは標準ライブラリによる解析だけを行い、実torch/Ray/ASRC/TensorFlowを起動していない。

## 次の実行

[第2回Notebook](../../kaggle_nb/notebooks/cpu_b42_l50_part2.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/cpu_b42_l50_part2_cells.md) を既存defence-ai12へImportし、新しいSave & Run All。
CPU/Internet Off、Inputは同じ **defence-ai4保存版2 Output＋defence-ai11保存版1 Output**。
新規Datasetや第1回のOutput追加は不要。第2回はseed26093015〜19の40戦、目安2〜4時間/全体6時間上限。
第2回Notebook・貼付4セル・計画・構文の一致をローカルで確認済み。実Kaggle第2回は未実行。

第1回の再実行は不要。第2〜4回を各回回収確認後に順次実行する。
全4回/168戦/84対の原本照合後にだけ固定の20 seed対応差とSEで判定する。
旧132カード・再現戦・疎通8戦を本評価へ混ぜず、候補が出ても独立追試が必要。

回収再検査コマンドは次のとおり（保存済み原本の上書きを拒否する）。

```bash
.venv/bin/python experiments/2026-09-30_b42-l50-fresh/recover_part.py \
  /tmp/defence-ai12-recovery-20260930 --slug defence-ai12 --version 1 --part 1
```

最終4回検査の `verify_results.py` には全ファイルを揃えたrunディレクトリを渡す。
保存済み原本から再構成するときは、各回のinventoryの `stored` とSHAを使い、
`checkpoints/` 側のzip/重み/pycも一時領域の元の相対パスへ戻す。原本や固定検査器は変更しない。
