# 数値診断と異常停止処理の準備結果（2026-09-29）

**保存版2回収追記**: NaN非再現・正常時間終了、19,159更新で診断目標未達。[回収結果と次の方針](diagnostic_result.md)。以下は実行前の準備記録。

H4混合BのNaNを調べる[診断Notebook](../../kaggle_nb/notebooks/gpu_h4_diagnostics.ipynb)と
[貼付4セル](../../kaggle_nb/notebooks/gpu_h4_diagnostics_cells.md)を作成した。
**ローカルの軽量検証は成功。実CUDAの故障注入テストと長時間診断はKaggle未実行。NaN自体の原因修正はまだ。**
変更前の回収結果をコミット`6c03b90`へ保存した。実行条件は[plan.md](plan.md)。

## 変更した処理

元のLearner-50からBだけを診断する。Aの成功結果は保持し、報酬・モデル・学習率・対戦カードの条件は変更していない。
診断の到達目標は20,000更新、内部時間上限4時間、外側4時間20分、Notebook全体5時間30分。
数値検査による負荷と非同期の順序変化があるため、同時間性能比較には数えない。

配布原本のSHAを確認した後、Outputの一時コピーのTrainerへ次を追加する。配布wheelとローカルのsimulator原本は変更しない。

- batch/隠れ状態、主要層と方策出力、loss、勾配、勾配norm、更新後のパラメータ/optimizerの検査。
- 部分的な行動マスクの−∞と、異常なNaN/正の∞/カテゴリ内の有効選択肢なしを区別。
- 異常時だけforward前の重み・optimizer・乱数、失敗batch、loss・勾配・異常時の重みをCPU形式へ保存。
- スレッド異常を更新待ちと親側の稼働確認に伝播。診断ファイルの保存に失敗しても親への通知を失わない。
- Notebookホストが完成した異常記録を監視し停止。Rayのactorログを30秒ごとと停止前後に保存。

失敗bundleの保存は正常batchでは行わない。ただし直前の状態を保持するためGPU内のコピーと同期を伴い、速度とメモリの負荷は増える。
診断時にNaNを0へ置き換えたり、学習率を変えたり、失敗batchを飛ばして再開したりはしない。

## 確認した範囲

`verify_local.py`を実行し、次を確認した。

- NumPyで代用したTensorに対し、NaN/正の∞を検出、正常な部分的−∞を許容、全行動無効を検出。
- 修正した実Trainer.update/runとLearner.isRunningの関数を抽出して実スレッドで実行。元例外が更新待ち/親へ伝わり、待ち続けない。
- bundle保存の失敗でも通知が残り、正常な更新queueの返却とカウントも維持。
- 実子プロセスで異常ファイルによる停止と外側タイムアウトを検査し、SIGTERM前後にactorログが残る。
- 全4セルfixtureでInput別名/ソースSHA/初期重み/一時パッチを照合。実比較B設定との差は保存先・時間上限・診断更新目標のみ。
- CUDA selftest→両陣営接続試験→Bだけ1回の学習→CPU重み検査の順序。学習失敗・残り時間不足・不正Inputを成功にしない。
- Notebookと貼付セルの一致を確認。実torch/Ray/ASRCはローカル未起動。

再検証コマンド（PyYAMLとpsutilは/tmpの軽量検証先を使用）:

```bash
PYTHONPATH=/tmp/defence-ai-diagnostic-deps:/tmp/defence-ai-h4-verify-deps .venv/bin/python experiments/2026-09-29_h4-numeric-diagnostics/verify_local.py
```

`selftest_gpu.py`はKaggleで先に実行する10条件のテスト。
小さな実CUDAモデルの診断あり/なし1更新の重み・optimizer一致と、入力/出力/全行動無効/loss/勾配/勾配norm/重み/optimizer/通常例外の検出を確認する。
このテストに失敗すれば長時間学習へ進まない。ローカルではこの実CUDA試験を実行していない。

## 実行と回収

既存defence-ai7へ診断Notebookをインポート、GPU T4・Internet On、Inputはsimulator Datasetとdefence-ai6保存版4 Output。
2026-09-29にAPIでDataset保存版1・defence-ai6保存版4を再確認した。GPU残枠は実行時に画面で確認する。
目安3〜5時間、上限5時間30分。古い準備NotebookやAの学習は不要。

Outputは`gpu_h4_diag_<実行ID>`。失敗なら`B_h4/numeric_diagnostics/failure.json`と`failure_bundle.pt`、actorログを回収する。
成功表示に限らず、停止したら回収する。20,000更新で非再現でも原因解消を意味せず、時間内未達は`diagnostic_budget_exhausted`とする。
診断の結果を確認してから修正案とA/B比較の条件を決める。
固定Learner-50・提出ZIPは変更していない。強さとCPU提出制限の追加検証は未実施。
