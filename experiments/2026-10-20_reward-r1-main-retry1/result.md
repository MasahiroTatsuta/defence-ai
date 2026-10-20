# R0/R1本学習の参照修正と再実行（失敗・全回収済み）

293 v1は今回疎通R0の4完走/32更新後、replay ObjectRefの所有者workerが先に解放されOwnerDiedErrorとなり、終了replay reportもtimeoutした。R1疎通・本学習は未開始、疎通合格0。全282出力＋API5＝287原本/34,312,236 bytesを全回収、全SHA/内側280/準備107ソース/保存実コード・metadataを独立照合した（[監査票](failure_audit.json)）。旧原本/POST lockを保持し、全監視/SSE/無応答検出/caffeinateは終了。

notifyWorkerShutdownが最後のactor handleをworkersからpopし、async replay受信前にownerが消える順序を確認した。最終reportのmutex/件数待ちだけでは所有者寿命を守れない。新retry2でworker handleをLearnerの終了まで保持する修正を準備する。feedの非同期性/学習数式/seed/各3h/固定相手/採否を変えない。

失敗・疎通を含むGPU実累計3172.483秒、累計8h内の新Notebook上限25627秒。両main/ready/drain/CPU検査の23700秒と最後60秒を維持し、新8疎通には残余の範囲で最大1800秒の上限を適用する。準備後に1800秒を必ず丸ごと確保する旧保守ゲートを、既存のmin(残時間−PAIR_MINIMUM,1800秒)による厳しい実timeoutへ合わせる。疎通の8完走/各32更新/実GPU検査/CPU検査はすべて必要で、部分成功を流用しない。条件や8hを緩めて続行しない。

以下は参照修正の履歴。

# R0/R1本学習の参照修正と再実行

2026-10-20。旧292 v1はセル1のprior_input参照で失敗し、[全118原本の独立監査](../2026-10-20_reward-r1-main/failure_audit.json)を完了した。セル1のsys.pathへOUTを追加し、旧失敗の隔離再現検査を追加した。元mainソースを複製し、学習実装・比較条件は保持している。新defence-ai293 v1（kernel139732713）を03:34 UTCに一度だけPOST。保存実4セル/Private/T4/Internet/image/Input一致を確認し、30秒GET/SSE/300秒無応答検出/caffeinateで終了・全回収まで監視中。実処理開始・疎通/本学習成功はまだ未確定。ソース9358d238/実行固定abec0bbf。

親の[固定条件](../2026-10-20_reward-r1-main/result.md)を維持し、各10800秒/同T4/fresh C0/固定相手・seed/最低1000保存更新・epoch3/累計8h、fresh8疎通とCPU検査を通過後に本学習へ進む。GPU予算には今回失敗の24秒も含める。CPU性能評価・投稿は範囲外。
