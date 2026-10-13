# 提出ログ

| 日付 | ファイル | 中身 | 理由 | 結果 |
|---|---|---|---|---|
| 2026-09-05 | `baseline_phase0.5_sample_agent.zip` | `Agents/MyAgent`未改変（`BasicAACRuleBasedAgent01`をFixed設定で使うサンプルそのまま） | Phase 0.5: 投稿フロー（1日の投稿枠等）とリーダーボードの動きを掴むためのベースライン投稿 | **未提出**（2026-09-05時点でアップロード期間未開始。zipは準備済み、期間開始後にアップロード予定） |
| 2026-09-23 | `learner50_20260923_candidate.zip` | defence-ai3保存版2で追試したCpuCheckpoint＋Learner-50、config.json同内容追加、計12ファイル、4,536,157 bytes。SHA256 `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54` | 対H4の優位候補を確認した固定重みで、最終ZIP・オフライン検査へ進む | **Kaggleオフライン動作確認済み・未提出**（2026-09-24回収）。defence-ai5保存版2で8戦エラー0、20分33秒。行動最大2.539秒・RSS0.937 GiB。Internet Off metadata・実ZIP/Desktop hash一致。既知依存不整合2件・公式環境確認は残る。対H4の4敗は診断用。[記録](../experiments/2026-09-23_submission-offline/result.md) |
| 2026-10-13 | `h4_20261013_candidate.zip` | H4確定版5ファイルを無変更flat梱包。15,433 bytes、SHA256 `7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5`。新版評価payloadと全内部SHA一致、Desktopコピー同一 | 誤削除したH4 ZIPの再作成と投稿開始への準備 | **新版Kaggleオフライン4戦確認済み・未提出**。244/245各v1・BM/短縮L50赤青、エラー0。初回込み両軍行動最大0.425181313秒（H4自身0.001334723秒）・RSS0.863659 GiB、CPU4・3秒/7.5 GiB内。実ZIP/展開5SHA/4関数/actual Policy・全216原本SHA・実保存4セル/image/Input版/Internet Off・最新Output/ログを独立照合。性能加算0、実サーバー/受理/順位未確認。[独立検査](../experiments/2026-10-13_h4-final-zip-recovery/result.md) |
