# R0/R1 CPU初回3戦の接続と全回収

2026-10-20、defence-ai295 v1へ一度POSTし、保存実4セル/Private/CPU/Internet Off/固定image/Input226・270・294 v1をGET照合した。ソースd82ffdaf、実行固定661c7062。現在はwatch_state.jsonとlive/state.jsonを参照する。

対象はH4赤/seed26110101のC0→R0→R1の3戦のみ。同CPU/fresh process、3秒・7.5GiB、Policy生成＋初回応答の新事前ゲート、全初期状態/RNG/NN/hidden/物理/公式得点の監査を維持。残21疎通、性能1770、投稿は未起動で自動解放しない。

既存stdlib/AST13件と接続境界mock3件合格。ローカルML/Ray起動なし。30秒GET/SSE/300秒無応答検出/caffeinateを稼働させ、Codexも同セッションで全回収と原因修正まで対応。接続timeoutと対戦timeoutを区別する。無応答なら旧監視/原本を保持し同条件新規アップロードする。

監視開始後にDownloads新2原本を回収・比較済み。[Public結果](../2026-10-20_public-batch-recovery/result.md)。
