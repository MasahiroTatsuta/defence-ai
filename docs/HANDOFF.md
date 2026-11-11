# 現在地・再開手順

更新: 2026-11-11T15:05:34.024476+00:00。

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
敵航跡ありでは第3expert平均重み0.999462。状況分担や性能差の因果は未確認。次は偏りの診断・単一残差対照・一般化の仮説と予算から検討する。
GPU残5,213.991秒を2時間学習＋全検査へ足りると扱わない。
