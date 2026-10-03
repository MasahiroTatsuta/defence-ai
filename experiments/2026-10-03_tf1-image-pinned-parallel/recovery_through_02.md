# 第1・2回を回収・再検査：16完走、累計28/160

2026-10-03 20:11:24 JSTにAPI実版・状態を照会、20:12:46 JSTまでに再検査を記録。
監視器がfetch_kernel.py経由で取得した第1・2回の原票を、同じ固定検査器で独立に再検査した。
今回の手動回収作業によるPOST・再実行は0。監視器PID24467はそのまま継続している。

| 回 | 実行先・保存版 | 元index | 完走 / 対 | 対戦エラー | Notebook時間 | 行動合計最大 秒 | 最大RSS GiB |
|---|---|---|---|---:|---|---:|---:|
| 1 | [defence-ai18](https://www.kaggle.com/code/masahirotatsuta/defence-ai18) 版2 / kernel136850673 | 12〜19 | 8 / 4 | 0 | 44分31.3秒 | 0.662051 | 0.888077 |
| 2 | [defence-ai20](https://www.kaggle.com/code/masahirotatsuta/defence-ai20) 版1 / kernel136892103 | 20〜27 | 8 / 4 | 0 | 45分52.3秒 | 0.463304 | 0.884884 |

行動時間は初回ロードを含むPolicyとadapterの保守的合計。行動3秒・RSS7.5GiBを満たす。
外側の試合時間最大は第1回556.434秒、第2回547.449秒で、設定上限1800秒以内。
実測したのは2回だけで、残りの所要時間・提出全条件の検査完了を保証しない。

各回240出力＋API6原本、合計492成果物/113,243,225 bytesを全SHA・サイズで再照合。
実保存版・旧dockerImage・実4セル・CPU/Private/Internet Off・元Input2点、固定計画、
指定環境・元helper30・Agent・ZIP・全入力重みを照合し、16試合の全記録と結果を検査成功。
8対の初期物理状態・観測/NN/RNG・TF1初変更前一致（変更0なら全試合一致）も元検査器で確認。
自機観測弾target照合成功、キュー欠損0。ローカルのASRC/Ray/torch起動なし。
検査ソースの保存状態とSHAも確認した。

[検査報告](recovery_verification_through_02.json)、[集計の固定snapshot](aggregate_through_02.json)、
[API実状態・監視snapshot](recovery_through_02_remote.json)、
[第1回の出所付き報告](batch01/recovery_report.json)、[第2回の出所付き報告](batch02/recovery_report.json)。
全原票は各batchのrecovered/に保存。gzip記録・重み・ZIPはローカル保持、Gitへ追加しない。
重複したhelper/payloadも原本を変更せずローカル保持する。

旧339原本・12完走/6対も再検査して一度だけ結合し、検証済み28件/14対。
全160件まではnot_evaluable。途中の平均・勝敗で順序/seed/候補/終了条件を変えない。
旧未完走1試行・18版1の構築エラー1・診断18件・環境確認0試合を性能へ加算しない。
正式no_candidate_selected、固定L50と提出ZIPを維持し、採用には独立追試が必要。

第3回defence-ai21版1/kernel136897145を19:39:05 JST、第4回defence-ai22版1/kernel136897246を
19:40:07 JSTに監視器が各POST1回で開始。20:11:24 JSTのAPI照会で両方running、
実旧image/4セル/CPU/offline/Inputを再確認した。元index28〜43の16件実行中、116件未開始。
残りは計132件。固定した19回の割当・2系統・原票検査後の次回開始を継続する。
失敗時は全新規開始停止、既に動く別系統は終了後に回収する。

次の回収では各jobのrecovery_report.jsonと原票・API実版を確認する。
--watchの二重起動、旧直列CLIへの切替、手動再保存・追加POSTは不要。
Macと通信が稼働している間、自動回収・検査・順次開始が継続する。
