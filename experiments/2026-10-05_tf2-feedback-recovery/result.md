# TF2射撃入力診断の回収（2026-10-05）

**診断12試合/6対は回収・独立再検査合格、対戦エラー0。保存NN状態9個もSHA照合済み。再推論は最初の1件の検査で停止し、成功0/9件。**
元TF2と行動を変えない側録付きTF2の原行動/NN/物理/射撃/キュー/RNG/共有観測/結果が全6対で一致し、保存済みTF2原票とも全12試合一致した。標的変更のない対照4機も保存できた。
診断を強さの性能標本へ追加しない。TF2不採用/no_candidate_selected、固定Agent/L50/提出ZIPを維持する。

## 回収と検査

| 保存版 | API状態 | 対戦検証 | 回収・全SHA照合した成果物 | bytes |
|---|---|---:|---:|---:|
| defence-ai64 v1 | complete | 2試合 | 141 | 35,924,274 |
| defence-ai65 v1 | complete | 4試合 | 194 | 42,974,175 |
| defence-ai66 v1 | complete | 6試合 | 250 | 33,394,177 |
| defence-ai67 v1 | error | 対戦なし、再推論失敗 | 91 | 23,201,427 |
| 合計 | | 12試合 | 676 | 135,494,053 |

2026-10-05のGETで保存版/4セルSHA/実旧image/CPU/Private/Internet Off/TPU Off/実Inputを再照合した。
各OutputとAPI6原本のinventoryを全再検査。元30 helper/共有TF2 4 helper/追加計測/Agent/固定重み/ZIP/環境/実版を照合し、元検査器による全12原票・6対の再検査と保存TF2アンカー再現に成功した。
失敗Notebookも全91原本/環境/Agent/重み/ZIP/コードを照合した。失敗を成功へ書き換えず、元failure/summary/error/POST lockを保持する。

行動の保守的合計最大**0.740550秒**、最大RSS **0.891716 GiB**、試合の外側時間最大**612.484891秒**。元の3秒/7.5GiB/1800秒制限を維持した。
9個のスナップショット計447,610 bytesは元manifestとSHAで照合し、失敗再推論へコピーされた最初の状態も元とbyte単位で一致した。Macではpickleのロード・torch/Ray/ASRC起動・NN実行をしていない。

[全検証記録](verification.json)、[12試合CSV](matches.csv)、[9状態CSV](snapshots.csv)、[最新API照合](api_observation.json)。
回収スクリプトは`.venv/bin/python experiments/2026-10-05_tf2-feedback-recovery/recover.py`。独立照合用の各jobのinventory/成功報告/失敗報告も本ディレクトリへ固定した。

## 再推論の停止原因

defence-ai67の`case00_00`、26100410/Blue/BenchMark、174秒のBlueF3の**元入力の再推論**で、`finite(logits) and finite(hidden)`のassertが失敗した。入力差し替えや陰性対照の結果はまだ作られていない。

凍結したモデルは禁止標的のlogitsを`-torch.inf`にする。実設定はtargetの`apply_mask=true`で、保存済みの174秒観測では敵の5枠がすべて無効、射撃標的の行動マスクは`[1,0,0,0,0,0]`（無射撃だけ有効）。したがって、正常なマスク処理でも5個の`-inf`がpolicy出力に含まれる。
追加した再推論検査器はこれを含む全logitsへ`isfinite(...).all()`を要求し、正規のマスク値を拒否していた。これは検査器の不備。
実際のlogits/hiddenのNaN・正の無限大の有無は別々に記録されていないため、今回のassertだけで学習モデルのNaN発生とも、全NN値の健全性確認済みとも判断しない。元行動/hidden遷移/RNG advanceの再現も、このassertの後に検査する設計だったため未検証である。

監視器は2026-10-05 **00:20:20 JST**に異常停止。開始から**1時間6分3.9秒**。PID44485/caffeinate44486は終了、実行中/待機中のNotebookは0。今回の手動POST・再実行0。

## 次の作業

12診断と9スナップショットを再利用し、[検査器と保存形式を修正して再推論のみやり直す](next_steps.md)。今回の回収ではコード修正・再実行はしていない。
射撃履歴入力がNNに与える1判断の影響はまだ未測定。現在の性能判断、独立追試なし、提出前残検査・既知依存整合性・GPU NaNの残課題を維持する。
