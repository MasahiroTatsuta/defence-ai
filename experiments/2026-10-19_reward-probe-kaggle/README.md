# D0 最初2戦の実測・回収

- 対象: C0対H4、C0赤、seed26110100、baseline/detail各1戦。重み・R0係数・3秒/7.5GiBを固定。
- 起動: defence-ai283 v1、実CPU/Private/offline/固定image/Input版/保存4セルをAPI照合。
- 実開始: 2026-10-19 16:01:16 JST（SSEのOUT生成時刻）。POST後の待機とは区別。
- 軽量回帰13件合格。ローカルASRC/torch/Ray実行なし。
- 同一セッションで watch.py の30秒監視と follow_logs.py のログ追跡を継続。watch_state.json と job01/live/state.json が実状態。
- 終端で全GET原票・保存Notebook・全出力を回収し、独立監査を行う。失敗原本/POST lockは保持する。
- 最初2戦の合格は強さの改善を意味しない。残6戦と性能比較・学習は本実行では開始しない。

実行中の記録。最終結果は result.md と recovery_report.json を参照。
