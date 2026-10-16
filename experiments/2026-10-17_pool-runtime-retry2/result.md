# 固定相手adapterのCPU実行管理修正（retry2）

2026-10-17。旧260のNotebook指定漏れと、CPU比較器がホスト用runtime.py経由でpsutilをimportする箇所を修正。
固定CPU環境にはpsutilがないことは旧247の原票でも確認済み。依存パッケージ追加ではなく、CPU専用のstdlib実行器へ切り替える。
Policy/NN/重み・4カード/seed・評価限界は不変。カーネル指定の検査を保持し、実子processによる正常終了/timeout/ログ保存を追加検査する。
旧260/261の保存版・出力・POST lockを保持し、前実行の全回収後にだけ新slugへPOSTする。
実行先と進捗は各jobのexecution.json/recovery_report.json、watch_state.jsonが正本。性能・GPU学習・投稿へ進まない。

08:29 JST時点、実装f968009/12群合格・未POST。条件付き監視29393が261の既知依存失敗の全原票検査とnative開始0を確認した後にのみ起動する。正本は ../2026-10-17_pool-adapter-recovery/continuation_state.json。
