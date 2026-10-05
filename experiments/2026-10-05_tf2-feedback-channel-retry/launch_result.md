# 修正後TF2Fの開始結果（2026-10-05）

実装・軽量12群を54a7ed8へ保存後、監視PID51631/caffeinate51632を開始。最初のTF2S/TF2F 2診断を [defence-ai95](https://www.kaggle.com/code/masahirotatsuta/defence-ai95) 保存版1 / kernel137116903へPOST一度で開始した。最新GETでrunning、保存4セルSHA・実旧image・CPU/Private/Internet Off/TPU Off・Input4 v2＋11/64/65/66 v1・両PID稼働を確認した。

診断検証0/12・比較0/160、2試合実行中・残り170は段階ゲート待ち。最初1対の全原票・旧アンカー・元/介入NN状態が完全一致したら残り10診断を最大2系統、全12合格後だけ新規160比較を最大2系統で自動開始・回収・原票検査・集計する。失敗で全新規開始停止、実行中別系統を回収。手動Save/POST追加不要。

trace参照修正はtraceなし実行時行で全原票検査合格。hidden出力検査の同入力中立性は確認したが旧70の状態差の原因は未確定で、旧完走1件を再利用しない。CPU環境を追加保存し、状態完全一致を維持して新しい対で再検証する。新しい対の実NN/完走/改善は未回収。

Agent/L50/ZIP・元30 helper・射撃履歴候補・評価制限・統計と正式no_candidate_selectedを保持。通常idle sleepは監視中だけ抑制。Macの電源/通信・蓋を開けた状態を維持する。

[最新GETと監視稼働](launch_observation.json) / [仮説・修正・段階条件](README.md) / [事前固定仕様](design.json)。
