**追記：残6戦も完了し、全8戦・4対を検証済み。[最新の全体結果](../2026-10-19_reward-probe-remaining/result.md)。以下は最初2戦完了時点の記録。**

# D0 最初2戦の実測・全回収完了

[結果と検査範囲](result.md) / [全体完了票](overall_completion.json) / [項目別報酬CSV](term_summary/terms.csv)

- defence-ai285保存版1、C0対H4赤・seed26110100、通常/詳細2戦を完走し独立監査合格。
- 成功155原票9,201,231 bytesを全回収。前2回の初期化失敗も保持し、全3回451原票23,931,767 bytes。
- 元重み/R0/seed/3秒・7.5GiB/CPU4/offline/cold開始を維持。共通・NN・hidden・公開RNG・行動・物理・返却報酬・終局厳密一致。
- 全監視/SSE/caffeinate終了。実行中・回収待ち0。残6戦/性能比較/学習/提出は未開始、性能追加0。

Kaggle接続はlaunch.py、30秒の状態監視と全回収はwatch.py、API保存版と原票の独立監査はrecover.py。build_manifest/verification/実行specをコミット封印し、POST lockを再利用しない。
