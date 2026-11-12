# 現在地・再開手順

更新: 2026-11-12T12:28:29.951605+00:00。

**補正幅半減案の全工程を完了。正式選択はR0。** 競技投稿なし。

正本: [結果](../experiments/2026-11-12_half-performance/result.md)、[自動完了票](../experiments/2026-11-12_half-performance/completion.json)、[補足独立監査](../experiments/2026-11-12_half-performance/supplemental_independent_check.json)、[最終レビュー票](../experiments/2026-11-12_half-performance/delivery_manifest.json)。

Source615/84seed/CPU94観測/native12を合格後、資源20→探索160→R0実ZIP7を実施。計199戦error0・全3206原票139803292bytesを全回収/検査。
半減−R0はB26 −0.052569±0.056407SE、A25 −0.061361±0.052567SEで両相手改善gate未達。追試360は未起動。悪化の有意差も断定しない。
実manager seed全199一致、対応96組の初期位置/速度一致、公式Sの独立Decimal誤差1.43e-16以下。通常/計測Policy replay一致。

提出用: `submissions/learnerr0_v120_20261112_ready.zip` とDesktop。4538975bytes/13flat/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。
既存R0と同一bytes、新版実ZIP7合格。半減候補は不採用。source/native成果は[親研究](../experiments/2026-11-12_residual-half/result.md)。

新GPU/学習/競技投稿0。GPU累計73986.009秒/79200秒、残5213.991秒。元期限2026-11-14 02:57:41 UTCは不変。
新たな学習は全工程予算・Source/seed・native/独立検査を設計してから判断する。残GPUだけを見て開始しない。
今回のrunner/監視/caffeinateは終了。**完了済みrunnerを再起動しない。** 旧494/495だけ受付不明の別監視/CPU2予約を継続。

監視はscriptによるエラー/全完了の検知のみ。Solで使用枠20%/15%の自主休止指定は解除済み、モデルは単一。
直前の全引き継ぎは[保存原本](../experiments/2026-11-12_half-performance/handoff_before_completion.md)に保持。
