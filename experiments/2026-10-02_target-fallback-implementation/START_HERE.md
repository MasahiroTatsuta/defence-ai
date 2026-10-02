# TF1のCPU実装診断

**TF1診断16試合の回収・検査完了（2026-10-02）**: defence-ai14保存版1、実4セル/CPU/Private/Internet Off/Input2点をAPI照合。408出力＋API原本4件を回収、全SHA・固定計画・全16試合/8対を再検査成功。エラー0、39分51.7秒。
自機観測ミサイルtarget照合成功、通常Aの選択4条件の機会は2/0/1/30（計33）。TF1は7/8試合で計15判断のtargetのみ変更、同じゲートを通るFire指令を確認。全8対の初変更前一致、C02変更0は全試合一致。最大行動合計0.328077秒/最大RSS0.892315 GiB。
新seed対H4で赤loss→win、青win→loss。診断は性能標本追加0、固定L50/提出ZIP/正式no_candidate_selected維持。次は設計済み未使用20 seed/160試合比較Notebookの準備（未作成・未開始）。今回16試合の再実行不要。
[回収・検査・対別診断](recovery_result.md)。以下は回収前を含む履歴。

**開始済み**: defence-ai14保存版1、2026-10-02 15:35:40 JSTにAPI開始、15:36:09時点running。追加Import/Save & Run All/POST再送は不要。次は成功/失敗の原票回収と固定manifest検査。[開始記録](launch_result.md)。

固定L50の重みを使い、選択標的の距離条件が不成立のときだけ、元と同じ条件を通る別の観測標的へ変更します。自機の生存・発射済み弾が向かう標的は除外します。標的以外の行動、NN/LSTM、射撃間隔、回避、承認待ち設定を維持します。

新規Notebookへ `cpu_target_fallback_diagnostic.ipynb` をImport。CPU・Private・Internet Off、Inputは **defence-ai4保存版2 Outputとdefence-ai11保存版1 Outputの2点**。新DatasetやGPUは不要です。APIから開始する場合も同じ設定・入力と保存セルを読み戻して照合します。

通常A/TF1の対をC01〜C04で8試合、新seed26100200の赤青・H4/BenchMarkで8試合、計16試合。先頭Aの1試合が疎通を兼ね、完走・原票照合後にTF1、残りへ順に進みます。全体3時間・各試合600秒上限、目安1〜2時間（TF1は未実測）。行動3秒・RSS7.5GiBは緩めません。

NNの出力とeffective_deploy_actionを別欄で記録し、変更がtargetだけかを検査。観測の自機ミサイルtargetを側録して真値ログと照合します。真値や機体名は候補入力へ渡しません。候補計算時間を同じstepの初回モデルロード込みPolicy時間へ足し、合計3秒未満を要求します。公式提出ZIPのオフライン検査とは別の診断です。

通常Aの選択4条件は過去原票に完全照合。TF1は最初の変更前の物理・観測・NN・乱数がAと一致することを要求し、変更後は標的と実制御の整合を検査します。変更0なら全試合の物理・NN・勝敗一致を要求します。必要データ欠損・非有限値・不一致・エラーでは保存して停止します。

Outputは `cpu_tf1_diagnostic_...`。成功/失敗とも回収し、ローカル固定manifestと全ファイルSHA・ログを再検査します。16試合は性能標本へ加算せず、勝敗や発射数だけで採用しません。診断合格後に未使用20 seed/160試合の比較Notebookを準備します。本Notebookから性能比較やGPU学習へ自動続行しません。固定提出ZIPは保持します。

`fallback_decisions.csv` と `fallback_targets.csv`、JSONLの全標的ゲート/自機観測弾、3秒サンプルの承認待ちキュー、実発射・残弾・護衛生存の物理traceを出力します。キュー内部の指令IDや承認瞬間、命中原因は取得しません。
