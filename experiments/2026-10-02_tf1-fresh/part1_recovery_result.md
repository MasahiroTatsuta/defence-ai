# TF1比較・第1回の失敗原票回収（2026-10-02）

**40試合のうち12試合/6対を完走・再検査成功。13試合目は試合全体の600秒上限で停止。** 第1回は未完了、候補選定・性能集計はnot_evaluable。第2〜4回を開始せず、固定L50/提出ZIP/正式no_candidate_selectedを維持する。

## 回収と照合

defence-ai15保存版1、kernel136755213。2026-10-02 23:11:37 JSTのAPI状態はerror（failureMessage空）。実保存4セルSHA・CPU/Private/Internet Off/TPU Off・Input defence-ai4保存版2/defence-ai11保存版1が開始記録と一致。

`kaggle_nb/fetch_kernel.py`で350出力中__pycache__15件を除く335件とNotebook/metadata/ログ4原本を回収。計63,152,489 bytes。run `cpu_tf1_fresh_p1_20261002T083039Z_43c254`、plan `3c160ed93b58719c6af4893a74381833aeb0dc839b55f12f0e7f8f3353779d84`。再実行/新規POSTなし、開始lock保持。

[回収原票summary](part1_recovered/files/cpu_tf1_fresh_p1_20261002T083039Z_43c254/summary.json)、[実行ログ](part1_recovered/kernel-log.txt)、[全SHA/サイズ](part1_recovery_inventory.json)、[失敗・完走prefix検査](part1_failure_verification.json)、[API状態/出力一覧](part1_recovery_checks/)。重み/ZIP/gzip原票はローカル保持、Gitへ入れない。

固定helper30件/base/Agent/重みInput3件/保存セル/設定を照合。完走した12カードが予定の先頭12と完全一致し、全原票SHA・実勝敗/score・各ゲート/targetのみ変更/自機観測弾target/合計3秒/RSS・6対の初変更前一致と変更0の全試合一致を標準ライブラリの検査器で再検査した。ローカルASRC/Ray/torch起動なし。

完走12試合の最大初回ロード込みPolicy+候補計算0.707257秒、RSS0.880627 GiB、行動エラーなし。これは失敗した13試合目の全行動・最終メモリ確認ではない。全体4061.672717秒（1時間7分41.7秒）。完了専用verify_results.pyはfailed状態を拒否し、成功回収報告part1_recovery_report.jsonは作成していない。新検査器inspect_failed_part1.pyは失敗のまま12完走prefixを照合し、part_integrity=incomplete_failed/verified_parts=[]/next_part_allowed=falseと記録する。

## 停止した試合

13試合目 `12_26100211_Red_BenchMark_A`、seed26100211/Red/BenchMark/通常A。外側のruntime.runが600秒の試合全体上限に達し、子プロセスを終了させた。Notebook tracebackはTimeoutError: 時間制限: match.log、failure_stage=evaluating/error_matches=1。行動出力3秒制限や候補計算0.25秒上限の例外とは別だが、失敗試合のmetricsがなく全行動時間・RSSの制限順守は未検証。

物理traceはシミュレーション時刻1525秒/step1525まで保存。全1525 stepは1秒間隔。判断ログは1524秒までで、own agentsが4のstep509、0のstep1016（自軍判断は概ね3秒周期、環境stepは1秒）。最終観測では自軍F1〜F4/護衛と相手F2/護衛が生存。停止まで進行していた証拠であり、フリーズ/残り試合の勝敗を確定しない。ミッションR8ContestRuler.maxTimeは1800秒。

trace/decisions/fallback/weapon_pipelineのgzipは4本すべて終了フッターなし。中断ストリームから完全なJSON行だけをzlibで診断用に読取り、trace1526行/decision1525行/fallback2036行/pipeline1526行を確認。通常の完走gzip検査に合格したと扱わない。最終validation_results.json/metrics.jsonと3 manifestが欠損し、勝敗/score/全時間検査は未確定。[中断ログの事後診断](part1_failed_partial_analysis.json)。

**計測ラベルの補足**: weapon_pipelineのsample_interval_s=3は宣言ラベルだが、このBenchMark原票の実保存間隔は1秒だった。保存フックはenv.stepごとに呼ばれるため、文書上の「3秒サンプル」を全相手の実間隔とは扱わない。真値やこのラベルを方策入力には使用しない。今回の回収では固定helperを変更しない。

## 残りと次の作業

第1回の未完了28カードは失敗1＋未着手27。全160カードでは12完走/失敗1/未着手147、残り148カード。全160回収前は平均差/SEによる候補選定をしない。部分結果でseed追加・早期採用・候補棄却を行わない。

次はこの通常Aカードの全試合時間と記録負荷をKaggleで診断し、試合全体600秒に収まらなかった理由と完走条件を確認する。行動3秒/RSS7.5GiB・重み/候補/ミッションは維持し、試合全体の診断時間や記録の変更は新計画として事前保存・凍結する。タイムアウト原票を成功へ変換せず、完走済み12カードを重複加算しない再開方法を設計する段階。**診断/再開Notebookは未作成・未実行。** 元第1回や第2回の単純再実行は不要。最終ZIP適合/GPU NaN解明も残る。
