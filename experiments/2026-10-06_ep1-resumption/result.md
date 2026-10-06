# 空出力回収修正と不足2診断の再開版

変更前120a414。旧129を再POSTせず、新規151..171の21 Notebookを固定。確認済み14診断を元の独立検査器で全再検査し、全原本のSHA・保存版・コード・Input版・重み・環境を継承manifestへ保存した。旧129のerror・API6原本・lock・旧controller_failureも固定し、成功計数から除外した。

空出力error/completeでAPI6原本を保存、既存原本の変更拒否、取得中断のGET再開、完了ファイル改ざん拒否を検査成功。controllerは空出力、archive整合失敗、通信中断、source不一致、completeなのに空出力の5条件で別系統を回収して新規POSTを抑止した。通信中断後は同保存版のGETのみ再試行した。

軽量8群と全21 NotebookのAST・176総カード（継承14＋新2＋新160）の段階/最大2系統/POST一度、主H4の20 seed対応SE・欠損診断/未完了/ゼロSE/悪化フラグの検査合格。EP1/NN/runtime/helper/run_batch/Agent/L50/ZIPのSHAは元版と同じ。NN・統計の許容誤差追加なし。

開始前GETでは151不存在（完全所有一覧）とInput4 v2/11 v1/102 v1 completeを確認。旧129を再GETしてもerror・出力0・ログ[]で、原因未確認。実開始・回収数は [開始記録](launch_result.md)。性能改善・正式採否は未確認、no_candidate_selectedを維持する。
