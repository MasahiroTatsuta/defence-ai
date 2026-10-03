# TF1比較：旧12完走を保持して残り148件を再開

**2026-10-04全160件回収・原票検査完了**: 旧12完走を一度だけ取り込み、残り148件を2系統/19回で完走、全160試合/80対・対戦エラー0。主H4のTF1−Aは＋0.056761/SE0.048223（1.18 SE）で事前2 SE基準未達、今回は採用しない。固定L50/ZIP維持。実行中/未開始0・監視器終了。[最終回収結果・集計・検査](../2026-10-03_tf1-image-pinned-parallel/final_recovery_result.md)。元failed/原票/lockと以下の旧計画・判断は履歴として保持する。

**2026-10-03並行計画へ移行**: 18版1のPython3.10不在を回収し、旧image固定で環境復元検査に合格。ユーザー指示により、[CPU2系統の再実行・自動回収手順](../2026-10-03_tf1-image-pinned-parallel/launch_result.md)へ移行した。元manifest/Notebookコード/統計は維持、旧単一kernel開始CLIは使用しない。以下は移行前の履歴。

**2026-10-03 11:15 JST、第1回8試合を開始済み**。defence-ai18保存版1/kernel136850673、11:16:22 JST時点running。実保存セル/設定/Input2点を照合済み。追加完走未回収、本評価12件・not_evaluable。[開始記録・次の回収](launch_result.md)。

変更前 `d0c945b`。[固定実行計画](../2026-10-03_tf1-resumption-plan/README.md)を変更せず実装した。
実行plan `01e2219266eb57fa22c5e73855c17e840025161451a99114147b4ea21293ed76`。
[実行仕様](manifest.json)、[軽量検査](verification.json)、[旧12件の再検査・出所](legacy_import.json)、
[現在の集計](aggregate_through_00.json)、[第1回Notebook](../../kaggle_nb/notebooks/cpu_tf1_resume_batch01.ipynb)。

元339原本のサイズ/SHA、保存実版/コード/CPU/オフライン、固定Agent/重み/環境と
完走12試合/6対を元のmatch/pair検査器で再検査済み。旧runのfailed・エラー1・未完走原票は保持し、
完走prefixだけを元index0〜11として取り込む。診断16＋2試合・旧未完走1試行は性能標本に加算しない。

新19回は元index12〜159を18×8＋最後4で一度ずつ実行する。元30 helper・Agent/NN/LSTM・
固定L50/ZIP・射撃ゲート・ミッション・全原票・元160カード/20 seed/対/順序/統計を維持。
外側1800秒、Notebook6時間、復元45分。行動3秒/RSS7.5GiB/adapter0.25秒は変更しない。
全160原票の検査まではnot_evaluable。条件を満たしても探索候補であり、正式採用に独立追試が必要。

## 検査結果

19 Notebookの全4セルを代用148プロセスで実行し、最後4件を含む順序・元index・対の向き・制限を確認した。
旧12件の二重取り込み、カード/回/run重複、欠損/NaN/旧plan/重み変更、3秒超過、原票/helper/重み改ざんを拒否。
process/gate/pair/budget/helper/time異常を成功にせず原票とfailedを保存。実保存版・出力全inventoryの回収fixtureも合格。
20 seedの対応差SEは独立計算と一致し、元40×4形式で別に作った160カードfixtureの集計と完全一致。
相手/陣営別悪化・SE=0・2SE境界、回収前の次回開始、古い事前照会/差し替えソース、POST二重送信/応答不明後の再送を検査した。
ローカルASRC/Ray/torch起動なし。スタブの成功を実Kaggle完走・提出互換性の保証とは扱わない。

## 開始・回収の手順

リポジトリルート、認証は環境変数またはgitignore対象のKaggle設定。再POST禁止。

```bash
# 軽量検査（実対戦・POSTなし）
.venv/bin/python experiments/2026-10-03_tf1-resumption/verify_local.py
# GETのみ。実装はGitに保存済みであることが必要
.venv/bin/python experiments/2026-10-03_tf1-resumption/api.py --part 1
# 最初の8件を一度だけ開始。実行済みならlockで拒否
.venv/bin/python experiments/2026-10-03_tf1-resumption/api.py --part 1 --launch
# 同じ保存版をfetch_kernel経由でGET回収・全検査。次回開始は行わない
.venv/bin/python experiments/2026-10-03_tf1-resumption/recover.py --batch 1
# 次回の開始前に全過去原票も再検査。保存版2へ更新（前回未回収なら拒否）
.venv/bin/python experiments/2026-10-03_tf1-resumption/api.py --part 2 --launch
```

回収は版/実4セル/設定/Input/全出力原票SHA/固定環境・重み/各試合/各対を再検査し、各行へkernel/版/run/元index/原票SHAの由来を保存する。
検査報告だけで次へ進めず、既存原票も毎回再検査する。エラー保存版は原票を取得するが次回を許可しない。
Kaggle Inputはdefence-ai4版2、defence-ai11版1のみ。旧失敗NotebookをInputに追加しない。

旧12件の再生成が必要な場合も原本は変更せず、取り込み検査を再実行して同じ報告になることを確認する。
途中で順序・seed・評価終了条件を変更しない。固定計画に合わせた別設計が必要なら新revisionとして事前保存する。
