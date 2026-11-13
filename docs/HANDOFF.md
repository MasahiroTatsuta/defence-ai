# 現在地・再開手順

更新: 2026-11-13 JST。

**D1 native8戦・全回収/独立検査/成果物出力まで完了。D0も完了、半減案は不採用、提出選択は同一R0。**

**G1任務切替の設計・予算化が完了。Agent/Sourceへの接続と実対戦は未実行。** [設計正本](../experiments/2026-11-13_mission-switch-design/design.md)。1機を初期から護衛周囲へ残し、合法3D航跡の接近予測でGUARD/INTERCEPT/RETURNを切替。自機MWS時はR0優先、他3機と射撃/上下/NNはR0を維持する設計。既試行LI1のCPA/1機迎撃と共有する部分を明示し、新しい差は初期配置の維持とした。

純粋参照式をR0全80戦/68600入力へ照合し、20772チーム時刻で担当不一致0/複数同時介入0。元軌跡のままなのでRETURN18400、INTERCEPT0。実飛行・迎撃・性能改善の証拠ではない。候補のnative/資源診断で実迎撃が確認できるまで探索を解放しない。参照式はbody方位/turnへのnative変換まで未実装。

[全工程票](../experiments/2026-11-13_mission-switch-design/full_pipeline_budget.json): GPU追加0、559戦/77job（retry込み567/79）、67h。D1と半減nativeの未使用予約492MiBの精算案＋新1466MiBで17152643825bytes/16GiB、余白27225359bytes。ただし未発効、Source/新85seed枠の値と監査・実資源gateは未了。元期限11/14 11:57 JSTには入らない。
[前半票](../experiments/2026-11-13_mission-switch-design/pilot_budget.json): native12＋資源20まで32戦/10job、最大18h/320MiBで元期限内に収まる設計だが未解放。前半成功だけで性能探索/採用へ進めない。旧採否・独立追試条件を短縮しない。

今回の正本: [D1 native結果](../experiments/2026-11-13_d1-native-probe/interpretation.md)。Source649/650〜653 v1、8戦error0・219原票全SHA再検査、16厳密replay合格。護衛共有6921観測すべてでMWSキー自体が欠測。R0の通過33→実Shot31、未発射2は承認待ちの発射機被弾・死亡。両側77→70は全Shotを一意に対応し、相手側の未発射5件は内訳未解明。最大行動.660492秒/生成初回.679442秒/RSS1101819904bytes。新GPU/学習/競技投稿0。

G1の設計は上記で完了。次は実装・Source固定・完全seed監査と前半native接続。護衛MWS依存の切替は候補から外す。単一防衛役の効果は未証明なので、CPU比較の新Source/seed/全予算を固定してから試す。R0射程ゲートやNNの射撃なしを変更する根拠にはしない。

今回の正本: [D0結果](../experiments/2026-11-13_mission-trace-diagnostic/result.md)、[全160戦の閲覧HTML](../experiments/2026-11-13_mission-trace-diagnostic/mission_viewer.html)、[次のnative計測仕様](../experiments/2026-11-13_mission-trace-diagnostic/next_probe_spec.md)。全27万4,202入力・1,280機体系列・320視点83,332フレーム、原票1503 SHAと別decoder独立検査合格。

- D0では護衛位置からのMWSは全入力0。配布C++のsensor共有コピーはradar存在分岐内、護衛にはradarなし。続くD1で合法共有入口のキー欠測をnative確認した。護衛内部センサは未計測。警報0を脅威なしと読まず、内部オブジェクトから補完しない。
- 通過指令3239のうち弾数減少3008を1〜5秒の承認遅延で一意対応。期待区間に減少なし205、末尾打切り26。NN要求・通過指令・実Shotを分ける。個別の追尾消失/武器ゲートは未記録。
- R0の29敗中27、半減35敗全てで、終盤60秒の最寄り戦闘機が護衛から100km超。勝った全96戦も同様なので、近接防衛の改善は未証明。

半減−R0はB26 −.052569±.056407SE、A25 −.061361±.052567SE。Source615/native12→資源20→探索160→R0実ZIP7は199完走error0、3206原票全回収・独立検査済み。追試360未開始。D0の再解析を新しい性能標本へ加算しない。完了済みrunnerを再起動しない。

提出用: `submissions/learnerr0_v120_20261112_ready.zip` とDesktop、4538975bytes/13flat/SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13。11/5・11/11と同一bytes、新版実ZIP7合格済み。[半減工程](../experiments/2026-11-12_half-performance/result.md)。D0レビューZIPは引き継ぎ用で、外側を競技投稿しない。

[公開2原票](../experiments/2026-11-12_public-ready-patches/result.md)も回収済み。11/11 ready=1609.4484096477283・掲載4勝6敗、11/5 ready=1499.5162471186434・掲載0勝10敗。全20件error0、手元は同一R0。相手/seed/サーバーZIP/環境未照合、先頭recordと明細は別集合。

**D1は完了。** 観測入口と射撃ゲートを計測してから、R0保持＋単一防衛役等の一仮説を選ぶ。[作戦一覧](STRATEGY_BACKLOG.md)。単一残差N1は全76h40m/追加GPU4h、旧込み88386.009秒。現22h/元期限では不可、25h変更案・保持再配分案は未発効。

GPU累計73986.009秒/79200秒、残5213.991秒。直近quota GETは11/12予約0、現在のlive枠確認の代用にしない。
元絶対期限2026-11-14 02:57:41 UTC（11:57:41 JST）は不変。
現保持予約はD1後16097776369bytes＋今回の設計32MiB＝16131330801bytes/16GiB。G1全工程/前半の予算と精算案は未発効。半減完了の4354原本を再SHA検査し、既存1787MiB予約を256MiBへ別台帳で精算。原本・旧予算票・旧seedは保持。D0の96MiBは不変。D1段階期限は11/13 18:06:27 UTC、元全体期限を変更しない。未発効N1再配分案を流用していない。

監視はscriptの新エラー/全完了通知のみ。単一モデル、Solの20%/15%自主休止は解除済み。D1のcontrol/SSE/caffeinateは終了。旧494/495も受付不明の別監視/CPU2予約を継続。
`python3 tools/handoff_status.py --verify-local` は旧完了票・主要ZIP・D0レビュー/派生表のSHAと監視stateを読取り確認する。全原票の再検査やnative互換性試験ではない。[移行手順](AGENT_TRANSFER.md)。
