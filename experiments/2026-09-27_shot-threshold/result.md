# 射撃しきい値16戦診断の準備（2026-09-27）

**同日更新**: 保存版7は現行3戦完走・4戦目初回時間超過で停止。候補未実行。[回収と修正版の検証](error_result.md)を参照。以下は実行前の記録。

**通常回避を維持して射撃しきい値だけを変えるNotebookを準備し、ローカルの軽量検証が通過した。実Kaggle対戦は未実行。**
変更前の解析・仕様を439f3c2へ保存。固定Learner-50/提出ZIP/重みを使い、実験子プロセス内でのみ候補Dを適用する。

## 実行するもの

[Notebook](../../kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/shot_threshold_diagnostics_cells.md) /
[固定仕様・回収手順](plan.md)。
既存defence-ai5へインポートし、CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけで新規Save & Run All。
約60〜90分目安、全体3時間、1戦10分。行動3秒・RSS7.5 GiB・最大4CPUを維持する。

seed26092604/26092606×赤青×A/D×2反復の16戦。A8戦は保存版6の物理/観測ログ・開始乱数・結果との一致が必須。
その後D8戦へ進み、A/Dの初期状態・開始乱数・全設定を照合。同条件の2反復は物理/観測ログの一致を検査する。
成功状態はshot_complete_pending_recovery、出力はshot_threshold_<実行ID>/。回収先slugはdefence-ai5。

## 変更内容

threshold_core.pyは元のtargetが正の場合だけshotThresholdをindex 5（0.5）へ変更する。
target=0は維持し、元の行動を破壊しない。敵種別・真値名・将来情報では分岐しない。
通常回避、turn/pitch/target/shotInterval、観測、重み、LSTMの処理を維持。
距離条件の後に射撃間隔を含む元の射撃処理を実行するため、しきい値変更が必ず追加発射になるわけではない。

実行計測・射撃処理の記録・物理traceの6helperは保存版6と同一。
experiment_runtime.pyにDだけの行動変換を追加し、検査器は変更がshotThresholdだけであることを独立計算する。
Fire指令と実ミサイル初出を分離し、両陣営の実発射数と残弾差を照合。終端残弾は全機分と生存機分を分けて保存する。
Notebookの環境復元2セルは既存版と同一。manifest.jsonに仕様、旧4条件の照合値、全helperのSHAを保存した。

## 検証結果

`.venv/bin/python experiments/2026-09-27_shot-threshold/verify_local.py` が成功。

- 全36組のtarget/thresholdで、入力不変・変更1項目・乱数不使用を確認。不正入力を拒否。
- 実Agentのdeploy本体を使う軽量fixtureで9射撃分岐をA/Dとも検証。元処理と記録付き処理の出力・状態・API呼出数が一致。
  同じ模擬条件でthreshold 0では見送り、0.5ではFireとなるケースを確認。警報時も通常回避は有効。
- 保存版6の実A4条件を新検査器で照合し、射撃ログ・初期条件・残弾差の検査が通過。
  既存ログから作ったDの1step検査用fixtureも通過し、turn改変を拒否。これは実D対戦の代用ではない。
- 4セル・16戦の模擬実行で、A8戦の先行照合、反復8組、A/D初期条件8組、制限値と保存処理を確認。
  旧ログ不一致、反復差、初期設定差、途中対戦エラー、時間不足、helper改変の6失敗経路で途中結果を保存。
- 反復を除いた4条件だけの記述集計、欠損/エラー時の保留、有限スコア、候補変更の有無を検査。
  Notebookと貼付4セルの一致、環境復元セルの同一性を確認。

実torch/Ray/ASRCAISim1はローカル起動していない。軽量検証は実API・提出互換性の保証ではない。

## 未確認事項・次の判断

実KaggleでのA再現、Dの追加発射・弾切れ・勝敗への影響、所要時間は未確認。
この4条件は既存Blue2敗/Red2勝を選んだ診断で、SEや性能採否を出さない。過去160戦・探索・反復とは合算しない。
回収時に実行版・全ソース・原本hashを確認し、発射と残弾・護衛/戦闘機損失・元の勝ち条件への影響を比較する。
有望なら未使用seedで独立多数戦を事前固定する。航跡にない敵の再捕捉は別の未実装案として残る。
既知TensorFlow依存不整合2件、公式未提出は継続。準備環境の再実行は不要。
