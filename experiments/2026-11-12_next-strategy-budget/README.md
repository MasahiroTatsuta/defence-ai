# 不採用原因・次案予算・引き継ぎ

2026-11-12。依頼の範囲は完了。追加指示の公開パッチ2件の回収と、Claude Code向けの今後の作戦一覧を含む。
新規学習・対戦・Source公開・競技投稿は0。新しいGPU/期限上限と予算再配分は未承認/未発効。

- [原因整理](cause_review.md)：改善未達と原因仮説を分け、160原票と候補80保存streamを再集計。
- [公開パッチ2件](../2026-11-12_public-ready-patches/result.md)：11/11 ready=1609.4484、11/5 ready=1499.5162。手元ZIPは同一R0。
- [全工程設計](next_design.md)・[機械票](next_budget.json)：現上限内D0診断6h/GPU0。次のN1全76h40m/追加GPU4hは元期限/22h上限を超える。
- [独立検査](independent_check.json)：原票・Decimal統計・保持量・時間・GPU・提案seed数を別実装で検算。新しい完全seed監査は未実施。
- [作戦リスト](../../docs/STRATEGY_BACKLOG.md)・[Claude Code引き継ぎ](../../docs/AGENT_TRANSFER.md)。

提出用R0は `submissions/learnerr0_v120_20261112_ready.zip`（SHA62b9283d…77ee13）。v1.2.0実ZIP7の既存完了を確認し、今回は再実行しない。
この研究の再開は新しい作業指示に基づく。完了済みの半減runnerを再起動したり、旧追試へ候補を差し替えたりしない。

`tools/handoff_status.py --verify-local` は読取り専用。正常監視は旧494/495の低負荷scriptだけで、定期モデル呼出しはしない。
成果ZIPとSHAは `artifact_manifest.json`、今回全体の完了状態は `completion.json`。
