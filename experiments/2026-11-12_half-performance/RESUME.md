# 半減候補の後続実行・再開先

親 `../2026-11-12_residual-half/` はSource615・84seed監査/予約・CPU94観測/native12の全回収/独立検査を完了し、review ZIPを生成済み。
このrootは残期限・全保持・10回帰/73Notebook構文を通過し、資源先頭622 v1を2026-11-12 05:30:47 UTCに受付。

実行者: prepare_run.py PID56501とmain.py子process。正常時はscriptが資源20→探索160→通過時追試360→実ZIP7→全原票/Decimal検査→submissions/Desktop/成果reviewまで進める。
新GPU/学習/競技投稿0。候補は元339テンソル不変、補正上限0.25だけ変更。Source/seed/採否/3秒7.5GiB/CPU4/offlineを維持。
新CPU最大3＋旧494/495の2予約。後続retry最大1job/8戦、全job最大16200秒。GPU累計73986.009秒/22h、全保持上界17032057585bytes/16GiB。
元絶対期限2026-11-14 02:57:41 UTC、最初のPOST最遅11/12 06:17:41 UTCを継承。期限をリセットしない。

実状態はlive/comparison_state.json。新エラーはlive/*error*.json、comparison_runs/*/recovery_done.json、300秒以上回収不能のrecovery_error。
正常監視は30秒controller/SSEとwait_event.pyのfile eventだけ。モデルの定期起床なし。同じturnが生きている間はイベント後にモデルが対応する。
モデルセッションが閉じた場合も独立processは継続するが、未知エラーのコード修正・モデルの自動再開を保証しない。再開時はPID/実状態と原票を確認する。

completion.jsonが全完了の正本。最終成果はfinal_artifact.json/result.md/independent_check.json。
既存POST lockを無視してmain.py/prepare_run.pyを再起動しない。進行中は既存processを採用し、終了済みなら回収/検査から再開。
公式投稿は行わない。不採用ならR0、両段階の固定gateを通った場合だけ半減候補を採用する。

2026-11-12T12:28:29.951605+00:00 完了追記: 資源20/探索160/R0実ZIP7を全回収・独立検査して完了。候補は両相手改善gate未達で不採用、追試未起動。全新規process終了、完了済みrunnerを再起動しない。結果/最終ZIP/補足監査はresult.md/delivery_manifest.json。
