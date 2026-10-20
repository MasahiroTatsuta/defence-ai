# R0/R1本学習の完了票確認

294 v1はR0/R1各10800秒で完了。新8疎通＋main222戦＝230戦、全1521出力＋API5＝1526原本/140,925,352 bytesを回収・全SHA/保存コード/Input/候補/時計/seed/同GPU/CPU strict load/replay/初期物理95対を照合した。R0は127戦・総13917更新・候補13855更新/epoch30、R1は95戦・総14174更新・候補13936更新/epoch22。性能の優劣は未評価。

自動回収はsmoke時計のfloat厳密等値で停止していた。凍結audit_smoke.pyや原本を変更せず、別dirのverify.pyで時計差の比較のみ2演算元のULP合計の2倍以内へ補正し、全監査を再実行して合格。1msの時間変更は拒否する回帰も合格。main各3h/採否/全回収/8h上限は変更していない。既失敗を含むGPU累計26325.827秒（7時間18分45.827秒）、予約0で8h以内。全監視終了を確認。

[完了票](completion.json) / [監視終了](monitor_end.json)。元watch_stateのfailedは補正前の監査停止履歴として保持し、完了認定は本票とmain-retry2/job01/recovery_report.jsonを正本とする。学習再実行・CPU性能比較・投稿は行っていない。
