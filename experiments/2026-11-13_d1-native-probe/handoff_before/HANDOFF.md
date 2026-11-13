# 現在地・再開手順

更新: 2026-11-13 JST。

**D0全時系列診断を完了。半減案は不採用、提出選択は同一R0。新しい学習・対戦・Source公開・競技投稿は0。**

今回の正本: [D0結果](../experiments/2026-11-13_mission-trace-diagnostic/result.md)、[全160戦の閲覧HTML](../experiments/2026-11-13_mission-trace-diagnostic/mission_viewer.html)、[次のnative計測仕様](../experiments/2026-11-13_mission-trace-diagnostic/next_probe_spec.md)。全27万4,202入力・1,280機体系列・320視点83,332フレーム、原票1503 SHAと別decoder独立検査合格。

- 護衛位置からのMWSは全入力0。v1.2.0配布C++のsensor共有コピーがradar存在分岐内、護衛にはradarなし。native共有前後の直接計測は未実行。警報0を脅威なしと読まず、内部オブジェクトから補完しない。
- 通過指令3239のうち弾数減少3008を1〜5秒の承認遅延で一意対応。期待区間に減少なし205、末尾打切り26。NN要求・通過指令・実Shotを分ける。個別の追尾消失/武器ゲートは未記録。
- R0の29敗中27、半減35敗全てで、終盤60秒の最寄り戦闘機が護衛から100km超。勝った全96戦も同様なので、近接防衛の改善は未証明。

半減−R0はB26 −.052569±.056407SE、A25 −.061361±.052567SE。Source615/native12→資源20→探索160→R0実ZIP7は199完走error0、3206原票全回収・独立検査済み。追試360未開始。D0の再解析を新しい性能標本へ加算しない。完了済みrunnerを再起動しない。

提出用: `submissions/learnerr0_v120_20261112_ready.zip` とDesktop、4538975bytes/13flat/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。11/5・11/11と同一bytes、新版実ZIP7合格済み。[半減工程](../experiments/2026-11-12_half-performance/result.md)。D0レビューZIPは引き継ぎ用で、外側を競技投稿しない。

[公開2原票](../experiments/2026-11-12_public-ready-patches/result.md)も回収済み。11/11 ready=1609.4484096477283・掲載4勝6敗、11/5 ready=1499.5162471186434・掲載0勝10敗。全20件error0、手元は同一R0。相手/seed/サーバーZIP/環境未照合、先頭recordと明細は別集合。

**次はD1の仕様固定・予算/新seed監査・native接続。未起動。** 観測入口と射撃ゲートを計測してから、R0保持＋単一防衛役等の一仮説を選ぶ。[作戦一覧](STRATEGY_BACKLOG.md)。単一残差N1は全76h40m/追加GPU4h、旧込み88386.009秒。現22h/元期限では不可、25h変更案・保持再配分案は未発効。

GPU累計73986.009秒/79200秒、残5213.991秒。直近quota GETは11/12予約0、現在のlive枠確認の代用にしない。
元絶対期限2026-11-14 02:57:41 UTC（11:57:41 JST）は不変。
現保持予約は半減工程＋前分析32MiB＋D0 96MiB＝17166275313bytes/16GiB、余白13593871bytes。D0の元64MiB票と追加32MiB票を保持。未発効N1再配分案を現在の空きへ変換しない。

監視はscriptの新エラー/全完了通知のみ。単一モデル、Solの20%/15%自主休止は解除済み。旧494/495のみ受付不明の別監視/CPU2予約を継続。
`python3 tools/handoff_status.py --verify-local` は旧完了票・主要ZIP・D0レビュー/派生表のSHAと監視stateを読取り確認する。全原票の再検査やnative互換性試験ではない。[移行手順](AGENT_TRANSFER.md)。
