# R0/R1本学習の所有者寿命修正・再実行

2026-10-20。旧292/293を全回収して失敗を保持し、373d44d5後にretry2を準備した。修正はpool_hooksでactor handleを終了まで保持することと、両本学習・最終検査の予約を残したままfresh8疎通のtimeoutを最大1800秒以内で残時間に合わせること。各3h・GPU/CPUの構成・初期C0・seed・相手・8戦/各32更新・最低1000保存更新/epoch3・スコアを使わない候補選択・全回収は維持する。

GPU実累計3172.483秒を含め、Notebook上限25627秒。両3h/ready/drain/最終CPU検査用23700秒と最後60秒を確保し、準備後に残る疎通時間内ですべての疎通ゲートを通らなければ本学習を始めない。元の「常に1800秒全枠を事前確保する」保守ゲートは変更したが、既存min計算の実timeoutは厳しくなる。時間/合格条件の短縮や失敗試合の流用はしない。

旧[292失敗全118原本](../2026-10-20_reward-r1-main/failure_audit.json)・[293失敗全287原本](../2026-10-20_reward-r1-main-retry1/failure_audit.json)・元の[比較条件](../2026-10-20_reward-r1-main/result.md)を参照。CPU性能評価・投稿は範囲外。新defence-ai294 v1（kernel139735475）を03:53 UTCにPOST一度。実4セル/Private/T4/Internet/image/InputをGET照合、30秒GET/SSE/300秒無応答検出/caffeinateで終端・全回収まで監視中。実開始・疎通/本学習成功は未確定。

軽量26件合格。実release/元notifyWorkerShutdownのASTで旧所有者消滅と修正後保持を再現し、疎通1500秒枠でもmain/最終検査23700秒を確保することを確認した。ローカルnative/Ray/model起動0。[変更照合](retry_change_audit.json)ではruntime差分をhook・GPU消費票・出力先のみと確認し、train.py/ReplayBuffer.py・4群configの出力先以外はbyte一致。

## 本学習開始のSSE確認（04:14 UTC）

SSE OUT1195.444でfresh8疎通終了、OUT1205.462でCPU検査終了、OUT1205.974でmain_pair.log開始を確認した（[開始観測票](main_start_observation.json)）。新8疎通の実上限1423.9秒に対し、GPU pairは約741.9秒・CPU検査約10.0秒で完了し、本学習2群と最終検査用23700秒の予約を維持して進んだ。R0→R1各10800秒のdriverが実行中。群別更新数/完走数/候補重みの合格認定は全出力回収後に行う。

## ユーザー指定の最小AI使用モード

「最低限でお願い（2時間であと10%くらいしか使えない）」によりAIの定期poll/報告を終了し、既存watch/SSE/無応答検出/caffeinateによるスクリプト監視・終端の全出力回収/独立監査は継続する。補助event gateのみ終了。Codex自身の連続原因調査・修正・再POSTは稼働していない。成功/失敗の回収結果はjob01/recovery_report.jsonまたはfailure_recovery.json、監視実態はwatch_state.jsonを確認する。失敗時は原票/lockを保持し、次の対話で原因確認する。比較条件/各3h/累計8hは変更しない。状態確認は[minimal_mode.json](minimal_mode.json)。

## 全回収・監査完了（10:34 UTC）

本学習はR0 127戦/R1 95戦、各10800秒で完了。全1526原本/140,925,352 bytesを回収し独立監査合格。元smoke時計のfloat厳密等値判定だけを別checkerでULP補正し、原本・学習条件・凍結ソースは不変。GPU累計26325.827秒で8h以内、全監視終了。正本は[job01/recovery_report.json](job01/recovery_report.json)と[補正根拠・完了記録](../2026-10-20_reward-r1-main-finalcheck/result.md)。watch_state.failedは補正前の履歴を保持。性能優劣は未評価。
