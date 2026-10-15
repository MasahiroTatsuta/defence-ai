# 残り中立性検証の実行・回収

2026-10-16 08:33:59 JST、job02をdefence-ai253 v1/kernel138934982で開始。
前回252の保存版/コード/環境/全原本SHA/独立検査を再照合し、固定ゲートをrelease_job.pyで解除・07b4520へ保存。
起動固定e217892、監視実装f36eee9。runtime226 v1＋新版Dataset v1＋252 v1の実版/CPU/Private/offline/imageを開始前と実保存コードで照合。

実行中。前回合格の初回2/12、完走0/20。今回job02以降の検証結果は各jobNN/recovery_result.jsonとindependent_audit.jsonへ保存する。
残り初回10件＋完走20戦の固定job02〜08だけを順次開始し、各前段の原本回収検査が通った場合のみ後続を解除する。
失敗/不一致/制限超過では原本を保持し後続を停止。候補動作/性能実験は開始しない。Agent/重み/提出ZIP/両選択を維持。
Phase1起点2026-10-15T16:13:00.199442Zの24時間上限を延長しない。

GET監視7181/caffeinate7182が起動・回収を継続。今回の実行中はMacの電源/通信と蓋を開いた状態を維持する。
[固定手順](plan.md) / [監視状態](monitor_state.json) / [6:00 Public回収（別件）](../2026-10-16_public-batch-0600-recovery/result.md)
