# 任務切替の設計・予算

`design.md`が結論、`reference.py`は陣営座標の希望方位までを返す純粋参照式。
Agentへの接続・native操縦・提出互換性・性能改善は未確認。

- `existing_input_replay.json`: 元R0全80戦/68600入力の参照照合。軌跡を変えておらず、勝敗の反実仮想ではない。
- `cards.json` / `jobs.json`: 最大559戦/77jobの固定設計。seedは85個の名前付き枠で、値の割当・監査・予約は未了。
- `full_pipeline_budget.json`: 追加GPU0/1466MiB/67h。保持精算案は未発効、元期限では実行不可。
- `pilot_budget.json`: 実装/Source/native12/資源20/回収まで18h/320MiBの別設計。採用や後続探索を解放しない。
- `analysis_budget.json`: 今回実際に拘束した設計32MiBのみ。旧予算・GPU消費・絶対期限は不変。
- `acceptance.json`: 事前固定の両相手/両色/独立追試の採否。結果に合わせて短縮しない。

既試行LI1と共有するCPA/1機迎撃を新発明と呼ばず、初期から1機を残すことを新しい仮説として切り分けた。
同梱のR0 ZIPは既存と同じbytesであり、設計参照式を搭載した新候補ではない。
