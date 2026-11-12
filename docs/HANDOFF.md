# 現在地・再開手順

## 半減候補の現在地（2026-11-12）

Source615 v1・84seed予約・CPU契約94観測・native12戦を全回収/独立検査。287原票12,446,437bytes、最大行動0.877765秒、生成＋初回0.905749秒、RSS1,039,204,352bytes。重み339テンソルのSHA不変、補正上限0.5→0.25だけ変更。正式選択R0、性能改善未確認。

[検証結果](../experiments/2026-11-12_residual-half/result.md) / [検証成果ZIP票](../experiments/2026-11-12_residual-half/final_artifact.json)。完了済み親runnerを再起動しない。

外出中の継続指示により、後続を[half-performance](../experiments/2026-11-12_half-performance/README.md)へ接続。`prepare_run.py` PID56501、`main.py`子processが資源20→探索160→通過時追試360→実ZIP7→独立監査/exportをscript処理。先頭622 v1は05:30:47 UTC受付。モデルの定期確認なし、新エラー/全工程完了だけイベント通知。

通常73CPUjob/547戦、後続retry最大1job/8戦、最大lease16200秒（元21000秒から厳格化）。新資源1.5倍予測が探索9h/追試18h/各job/case3MiB/全期限へ収まるまで性能へ進めない。統計・公式制限は維持。全保持17,032,057,585bytes/16GiB、GPU追加0/累計73,986.009秒、元期限11/14 11:57:41 JST。

実状態は同rootの`live/comparison_state.json`、`live/*error*.json`、`comparison_runs/*/recovery_done.json`。全完了は`completion.json`/`final_artifact.json`まで未認定。途中でrunnerを重複起動しない。旧494/495別監視・CPU2予約は維持。

以下は今回開始前の記録。

更新: 2026-11-12T05:32:55.526865+00:00。

状況依存残差研究の最終選択: **R0**。実ZIP7戦合格、競技投稿なし。

正本: [結果](../experiments/2026-11-11_context-compact/result.md)、[最終ZIP](../experiments/2026-11-11_context-compact/final_artifact.json)、[全原票監査](../experiments/2026-11-11_context-compact/final_raw_audit.json)。

実装/予算/使用枠指示の履歴は[RESUME](../experiments/2026-11-11_context-compact/RESUME.md)。Solでは使用枠の自主休止指定は解除済み。正常監視はscriptで行う。

GPU保守累計73986.009秒/79200秒、保持予約16GiB内、元の絶対期限2026-11-14 02:57:41 UTCを維持。
旧494/495は受付不明として別監視/CPU2予約を維持する。完了済みrunnerを再実行しない。

以前の引き継ぎは[退避原本](../experiments/2026-11-11_context-compact/handoff_before_completion.md)に保持。

## 最終成果と次の課題

探索160戦/エラー0。B26差+0.077622±0.042188 SE、A25差−0.058050±0.062159 SE。両相手改善gate未達でR0維持、追試360は未起動。
[状況切り替えの診断・次の課題](../experiments/2026-11-11_context-compact/interpretation.md)、[原得点からの独立Decimal検査](../experiments/2026-11-11_context-compact/independent_raw_statistics.json)、[最終成果ZIP票](../experiments/2026-11-11_context-compact/final_delivery_manifest.json)。
成果ZIPには提出用R0と不採用の学習候補・コード・検証票を含む。学習候補を提出用と取り違えない。
敵航跡ありでは第3expert平均重み0.999462。後続の原因診断を下記へ追加した。性能差の因果は未確認。
GPU残5,213.991秒を2時間学習＋全検査へ足りると扱わない。

## expert集中の原因診断・次案予算（11/12）

[診断結果](../experiments/2026-11-12_expert-cause/result.md) / [次案予算](../experiments/2026-11-12_expert-cause/next_design.md) / [再開先](../experiments/2026-11-12_expert-cause/RESUME.md)。
CPU614 v1で保存8軌跡の通常/計測replayと元action/NN/hidden/RNGが一致、256点を診断。50原票664,662bytesを全回収・独立検査。
敵航跡ありの第3expert重みは初期0.406630→学習後0.999634。最終バイアスだけ戻しても0.999603、中間層＋出力重みの学習で集中。
他expertへの微分が小さくなる仕組みは確認したが、実学習中の開始時点/更新量・A25低下の因果は未確認。R0を維持。

次はA（固定epoch19の補正幅0.5→0.25、追加GPU0）を優先する設計。B（単一expert再学習、GPU予約5100秒）は代替案。
全工程A55h40m/B57h10m、元期限内の最遅着手11/12 04:17:41/02:47:41 JST。再開時刻・新資源予測で再判定する。
通常80CPUjob/559戦＋最大retry2job/16戦、保持A16,972,288,753/B17,020,786,415bytesで16GiB以内。予算再配分は未発効。
新Source/完全seed監査・予約/live枠/Input照合未了で両案launch_ready=false。今回の新学習/新性能/GPU0、完了済み診断runnerは再起動しない。
