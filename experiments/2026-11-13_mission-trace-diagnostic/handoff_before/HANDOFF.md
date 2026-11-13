# 現在地・再開手順

更新: 2026-11-12T13:16:48.393357+00:00。

**半減案は不採用、正式選択はR0。原因整理・次案予算・公開パッチ2件回収・引き継ぎまで完了。** 新たな学習/対戦/Source公開/競技投稿0。

今回の正本: [原因整理](../experiments/2026-11-12_next-strategy-budget/cause_review.md)、[次案全工程票](../experiments/2026-11-12_next-strategy-budget/next_design.md)、[公開2原票](../experiments/2026-11-12_public-ready-patches/result.md)、[今後の作戦](STRATEGY_BACKLOG.md)、[移行手順](AGENT_TRANSFER.md)。

半減−R0はB26 −.052569±.056407SE、A25 −.061361±.052567SE。両相手改善gate未達、悪化の有意差も未確定。Source615/84seed/CPU94観測/native12→資源20→探索160→R0実ZIP7は199完走error0、3206原票全回収/独立検査済み。追試360未起動。
半減後も敵航跡あり43600 forwardで第3expert平均.999603。時間入力の99.42%は上流で既に10分clip。集中や正規化だけを性能低下の原因にしない。

公開11/11 ready=1609.4484096477283・掲載4勝6敗、11/5 ready=1499.5162471186434・掲載0勝10敗、全20件error0。手元の両ZIPは同一R0。先頭recordと明細は別集合、相手/seed/投稿ID/サーバーZIP/環境は未照合。公開点差をコード改善にしない。

提出用: `submissions/learnerr0_v120_20261112_ready.zip` とDesktop、4538975bytes/13flat/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。
新版実ZIP7合格済み。[半減全工程結果](../experiments/2026-11-12_half-performance/result.md)・[完了票](../experiments/2026-11-12_half-performance/completion.json)・[最終レビュー](../experiments/2026-11-12_half-performance/delivery_manifest.json)。完了済みrunnerを再起動しない。

次はD0: 保存済み軌跡の任務失敗/欠測診断（最大6h/64MiB/GPU0/新対戦0、設計だけ）。N1単一残差2h学習の全工程は76h40m/追加GPU4h、旧込み88386.009秒。現22hと元期限に入らずlaunch_ready=false。25hへの変更案や期限延長は未承認。保持再配分案も未発効。

GPU累計73986.009秒/79200秒、残5213.991秒。11/12 quota GET予約0。元絶対期限2026-11-14 02:57:41 UTC（11:57:41 JST）は不変。
現保持予約は半減工程17032057585bytes＋今回分析32MiB＝17065612017bytes/16GiB。N1提案16995357425bytesを現在の空きへ変換しない。旧原本/失敗/予約seedを保持する。

監視はscriptの新エラー/全完了通知のみ。並列モデル呼出しなし、Solの20%/15%自主休止は解除済み。旧494/495のみ受付不明の別監視/CPU2予約を継続。`python3 tools/handoff_status.py --verify-local` で小さい証拠鎖・主要ローカルSHA・監視stateを読取り確認する。
