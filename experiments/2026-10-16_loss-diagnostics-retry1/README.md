# 環境検査モジュール配置を修正したPhase1

250 v1は通常/記録workerの開始前に、環境検査器の`SubmissionAgent` importで停止した。
元版と全失敗原本は[250回収記録](../2026-10-16_loss-diagnostics-cold-pilot/result.md)へ保持する。
変更前チェックポイントはf6a0066。

修正は準備セルでInput内の元ZIPを`/tmp`作業用REPO/SubmissionAgentへ展開する1箇所。
このモジュールは既存環境検査器の参照用。実際の通常/記録workerは従来どおり現行ZIPを再現したFinalL50を使う。
環境検査器・Agentロジック・shadow・NN・重み・投稿ZIP・2カード・seed26101501・3秒/7.5GiBは変更しない。
環境検査器の実ASTからimport対象3モジュールを取り出し、準備後の各packageが存在することと、
元SubmissionAgent全ファイルのSHAを軽量検査へ追加した。19群合格、nativeの中立性/初回制限は未確認。

Notebook/run prefix/campaignをretry1へ分け、元の250を上書きしない。
8 Notebookのカード行列は元の固定Phase1と同一だが、今回起動するのはjob01の初回1対だけ。
起動・全原本回収は[専用launcher](../2026-10-16_loss-diagnostics-cold-retry1/launch.py)で行う。
新slug defence-ai251 v1、Input226 v1＋新版Dataset v1、固定image/Private/CPU/offlineを起動前GETで再確認した。
プログラム配置の修正再開であり、失敗試合や不都合なCPU結果を捨ててseedを引き直す処理ではない。

[原実装の手順・制限・未確認事項](../2026-10-15_loss-diagnostics/README.md)も適用する。
後続を解除する場合はこのディレクトリのrecover.py/release_job.pyとretry1 Notebookを使い、元版と混ぜない。
